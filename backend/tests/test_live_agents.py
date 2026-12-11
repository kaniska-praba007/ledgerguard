"""Opt-in smoke test with REAL model calls: `just agents-live`. Skipped everywhere else, CI
included. It sends the prompts' own synthetic examples and checks that what comes back gets
through the same guardrails as in production."""

import os

import pytest

from app.agents.budget import AgentSettings
from app.agents.textmodel import text_model_from_env
from app.runtime.local import LocalRuntime
from tests.agent_helpers import LIBRARY, run, task_for

pytestmark = pytest.mark.live

REPLY = "Sorry, we missed it. We will add bill 0457 in the next return."


@pytest.fixture
def model():
    if os.environ.get("AGENT_LIVE_TEST") != "1":
        pytest.skip("set AGENT_LIVE_TEST=1 (just agents-live) to call a real model")
    model = text_model_from_env()
    if model is None:
        pytest.skip("no GEMINI_API_KEY + GEMINI_MODEL_TEXT, or GROQ_API_KEY + GROQ_MODEL")
    return model


def _check(model, task):
    live = AgentSettings(live_draft_langs=frozenset({"en"}))
    outcome = run(LocalRuntime(model=model), task, live)
    for call in outcome.calls:
        print(f"{call.provider} {call.model}: {call.outcome}, {call.tokens_in}+{call.tokens_out}")
    print(outcome.output)
    assert outcome.fallback_reason is None, (outcome.fallback_reason, outcome.rejections)


def test_live_chase_draft_passes_the_guardrails(model):
    _check(model, task_for("p-chase-r1-01"))


def test_live_reply_is_read_as_evidence(model):
    case = LIBRARY["p-reply-reader-01"].eval_cases[0]
    _check(model, task_for("p-reply-reader-01", case, untrusted={"supplier_reply": REPLY}))
