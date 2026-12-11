"""S3 PR 8: the Lyzr adapter, the agent sync and the OpenAI-compatible model. No network."""

import json

import httpx
import pytest

from app.agents.registry import load_registry
from app.agents.textmodel import (
    GroqText,
    ModelUnavailable,
    OpenAICompatText,
    text_model_from_env,
)
from app.runtime import lyzr
from app.runtime.local import LocalRuntime
from app.runtime.lyzr import LyzrRuntime, LyzrText, estimate_tokens
from app.runtime.select import loop_runtime_from_env
from app.scripts import lyzr_models, lyzr_sync
from tests import agent_helpers

ASK = {"prompt_id": "p", "system": "S", "user": "U", "schema": {}, "max_output_tokens": 100}


def _client(handle) -> httpx.Client:
    return httpx.Client(base_url=lyzr.BASE_URL, transport=httpx.MockTransport(handle))


# ---------- The adapter ----------


def test_s3_lyzr_sends_the_documented_request():
    seen = []

    def handle(request):
        seen.append(request)
        return httpx.Response(200, json={"response": '```json\n{"text": "hi"}\n```'})

    reply = LyzrText("the-key", "agent-1", "gpt-4o-mini", _client(handle)).complete(**ASK)
    request = seen[0]
    assert str(request.url) == "https://agent-prod.studio.lyzr.ai/v3/inference/chat/"
    assert request.headers["x-api-key"] == "the-key"
    body = json.loads(request.content)
    assert set(body) == {"user_id", "agent_id", "session_id", "message"}
    assert body["agent_id"] == "agent-1" and body["message"] == "S\n\nU"
    assert reply.text == '{"text": "hi"}'  # the code fence is taken off
    assert (reply.provider, reply.model) == ("lyzr", "gpt-4o-mini")
    assert reply.tokens_in >= lyzr.OVERHEAD_TOKENS and reply.tokens_out > 0


@pytest.mark.parametrize(("reported", "counted"), [(5000, 5000), (1, None), (None, None)])
def test_s3_lyzr_budget_takes_the_larger_of_lyzrs_count_and_the_estimate(reported, counted):
    answer = {"response": "{}", "prompt_tokens": reported, "completion_tokens": reported}
    client = _client(lambda r: httpx.Response(200, json=answer))
    reply = LyzrText("k", "a", "m", client).complete(**ASK)
    estimate = estimate_tokens("S\n\nU") + lyzr.OVERHEAD_TOKENS
    assert reply.tokens_in == (counted or estimate)
    assert reply.tokens_out == (counted or estimate_tokens("{}"))


@pytest.mark.parametrize(("text", "tokens"), [("", 0), ("a", 1), ("abcd", 2), ("நன்றி", 5)])
def test_s3_lyzr_token_estimate_rounds_up(text, tokens):
    assert estimate_tokens(text) == tokens


@pytest.mark.parametrize(
    "answer",
    [
        httpx.Response(401, json={"detail": "bad key"}),
        httpx.Response(429),
        httpx.Response(200, json={"unexpected": 1}),
        httpx.Response(200, json={"response": "  "}),
        httpx.Response(200, text="<html>"),
    ],
)
def test_s3_lyzr_failure_is_model_unavailable_without_the_key(answer):
    model = LyzrText("secret-key", "a", "m", _client(lambda r: answer))
    with pytest.raises(ModelUnavailable) as raised:
        model.complete(**ASK)
    assert "secret-key" not in str(raised.value)


@pytest.mark.parametrize("env", [{}, {"LYZR_API_KEY": "k"}, {"LYZR_AGENT_ID_CHASER": "x"}])
def test_s3_lyzr_without_a_key_or_agent_id_uses_the_template(env):
    runtime = LyzrRuntime.from_env(env, elsewhere=LocalRuntime())
    outcome = agent_helpers.run(runtime, agent_helpers.task_for(), is_sample=True)
    assert outcome.status == "done" and outcome.card["model"]["fallback"] is True


def test_s3_agent_runtime_setting():
    assert loop_runtime_from_env({}).name == "local"
    assert loop_runtime_from_env({"AGENT_RUNTIME": "local"}).name == "local"
    assert loop_runtime_from_env({"AGENT_RUNTIME": "typo"}).name == "local"
    chosen = loop_runtime_from_env(
        {"AGENT_RUNTIME": "lyzr", "LYZR_API_KEY": "k", "LYZR_AGENT_ID_CHASER": "abc"}
    )
    assert chosen.name == "lyzr" and chosen.sample_only
    assert chosen.agent_ids == {"chaser": "abc"} and chosen.elsewhere.name == "local"


# ---------- Keeping Lyzr's agents in step with our registry ----------


class FakeLyzr:
    def __init__(self) -> None:
        self.agents: dict[str, dict] = {}
        self.writes: list[str] = []

    def handle(self, request: httpx.Request) -> httpx.Response:
        if request.method == "GET":
            return httpx.Response(200, json=[{"_id": i, **a} for i, a in self.agents.items()])
        self.writes.append(request.method)
        body = json.loads(request.content)
        if request.method == "POST":
            new = f"id-{len(self.agents) + 1}"
            self.agents[new] = body
            return httpx.Response(200, json={"agent_id": new})
        self.agents[request.url.path.rsplit("/", 1)[1]] = body
        return httpx.Response(200, json={"message": "Agent updated successfully."})


def test_s3_sync_creates_the_agents_that_ask_a_model_then_changes_nothing():
    fake = FakeLyzr()
    client = _client(fake.handle)
    first = lyzr_sync.plan(client, {})
    assert {c.agent_id for c in first} == {"matcher", "chaser", "explainer"}
    assert {c.action for c in first} == {"create"} and fake.writes == []  # planning writes nothing
    lyzr_sync.apply(client, first)
    assert fake.writes == ["POST"] * 3
    for agent in fake.agents.values():
        assert agent["llm_credential_id"] == "lyzr_openai" and agent["store_messages"] is False
        assert (agent["provider_id"], agent["model"]) == ("OpenAI", "gpt-4o-mini")
        assert agent["tools"] == []
    again = lyzr_sync.plan(client, {})
    assert {c.action for c in again} == {"same"} and all(c.lyzr_id for c in again)


def test_s3_sync_puts_back_what_the_registry_says():
    fake = FakeLyzr()
    client = _client(fake.handle)
    lyzr_sync.apply(client, lyzr_sync.plan(client, {}))
    drifted = lyzr_sync.plan(client, {"LYZR_MODEL": "another-model"})
    assert {c.action for c in drifted} == {"update"}
    lyzr_sync.apply(client, drifted)
    assert {a["model"] for a in fake.agents.values()} == {"another-model"}
    assert len(fake.agents) == 3  # updated in place; nothing is ever deleted


def test_s3_sync_fingerprint_covers_the_prompt_text():
    registry = load_registry()
    chaser = registry.agent("chaser")
    library = lyzr_sync.load_library()
    prompts = lyzr_sync.model_prompts(chaser, library)
    from dataclasses import replace

    edited = [replace(prompts[0], sha256="0" * 64), *prompts[1:]]
    before = lyzr_sync.payload_for(chaser, prompts, registry.version, {})["description"]
    assert lyzr_sync.payload_for(chaser, edited, registry.version, {})["description"] != before


def test_s3_listing_credentials_never_prints_a_secret():
    raw = [{"name": "mine", "provider_id": "OpenAI", "credentials": {"api_key": "sk-secret"},
            "api_key": "sk-secret", "config": {"id": "x", "token": "sk-secret"}}]  # fmt: skip
    assert "sk-secret" not in repr(lyzr_models.safe(raw))


# ---------- Any OpenAI-compatible endpoint ----------


def test_s3_openai_compatible_endpoint():
    sent = {}

    def post(url, headers, json, timeout):
        sent.update(url=url, headers=headers, body=json)
        answer = {"choices": [{"message": {"content": "{}"}}], "usage": {"prompt_tokens": 7}}
        return httpx.Response(200, json=answer, request=httpx.Request("POST", url))

    reply = OpenAICompatText("https://host.invalid/v1/", "k", "m", post).complete(**ASK)
    assert sent["url"] == "https://host.invalid/v1/chat/completions"
    assert sent["headers"] == {"Authorization": "Bearer k"}
    assert sent["body"]["max_tokens"] == 100 and sent["body"]["model"] == "m"
    assert (reply.provider, reply.tokens_in) == ("openai-compat", 7)
    GroqText("k", "m", post).complete(**ASK)
    assert sent["url"] == "https://api.groq.com/openai/v1/chat/completions"
    assert sent["body"]["max_completion_tokens"] == 100


def test_s3_openai_compatible_needs_all_three_settings():
    env = {"OPENAI_COMPAT_BASE_URL": "https://host.invalid/v1", "OPENAI_COMPAT_API_KEY": "k"}
    assert text_model_from_env(env) is None
    chain = text_model_from_env({**env, "OPENAI_COMPAT_MODEL": "m"})
    assert [m.provider for m in chain.models] == ["openai-compat"]
