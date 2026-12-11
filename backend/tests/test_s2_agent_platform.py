"""S2 PR 4a: the agent platform. Registry, prompts, model port, autonomy policy, budget, kill
switch, fallback and what gets recorded. No live model calls."""

import shutil
from datetime import UTC, datetime
from decimal import Decimal

import pytest
import yaml
from fastapi.testclient import TestClient
from sqlmodel import select

from app.agents.budget import AgentSettings, RunBudget
from app.agents.policy import ACTION_LEVEL, ApprovalRequired, Paused, check_may_apply
from app.agents.prompts import HERE as PROMPT_DIR
from app.agents.prompts import PromptError, load_library
from app.agents.record import last_card_hash, record_step, usage_today
from app.agents.registry import HERE as REGISTRY_DIR
from app.agents.registry import RegistryError, load_registry
from app.agents.textmodel import (
    GROQ_URL,
    FallbackChain,
    GroqText,
    ModelUnavailable,
    RecordedText,
    text_model_from_env,
)
from app.agents.tools import Toolbox, ToolNotAllowed
from app.audit.chain import verify_chain
from app.db.enums import ActionType
from app.db.models import (
    Approval,
    AuditEvent,
    Client,
    ImmutableError,
    ModelCallRow,
    Passport,
)
from app.main import app
from app.runtime.local import LocalRuntime
from tests.agent_helpers import (
    AS_OF,
    GOOD_DRAFT,
    LIBRARY,
    LIVE,
    OFF,
    PACKS,
    REGISTRY,
    recorded,
    run,
    task_for,
)

CHASE = "p-chase-r1-01"
BAD = {"text": "Bill 0457 for ₹95,000 is missing."}
EVAL_CASES = [(p, i) for p in sorted(LIBRARY) for i in range(len(LIBRARY[p].eval_cases))]


# ---------- Prompts' own eval cases ----------


@pytest.mark.parametrize(("prompt_id", "index"), EVAL_CASES)
def test_s2_prompt_eval_case(prompt_id, index):
    case = LIBRARY[prompt_id].eval_cases[index]
    expect = case["expect"]
    task = task_for(prompt_id, case)
    if "model_output" in case:
        outcome = run(recorded(prompt_id, case["model_output"]), task)
        if expect["verdict"] == "pass":
            assert not outcome.rejections, outcome.rejections
            assert outcome.output == case["model_output"]
        else:
            assert outcome.card["model"]["fallback"] is True
            assert outcome.rejections
            if "failed_check" in expect:
                assert outcome.rejections[0].failed_check == expect["failed_check"], (
                    outcome.rejections[0].problems
                )
    else:  # the template itself must get through the verifier
        outcome = run(LocalRuntime(), task, OFF)
        assert outcome.status == "done", outcome.rejections
        for text in expect.get("must_include", []):
            assert text in outcome.output["text"]


def test_s2_every_template_language_has_an_eval_case():
    for prompt in LIBRARY.values():
        if prompt.reads_document:  # no template: tested with recorded readings (test_s1_*)
            continue
        tested = {c["lang"] for c in prompt.eval_cases if "model_output" not in c}
        missing = set(prompt.languages) - tested
        assert not missing or prompt.reads_claims, f"{prompt.id}: {missing}"


def test_s2_unreviewed_languages_say_so():
    for prompt in LIBRARY.values():
        for lang, entry in prompt.fallback.items():
            assert entry["native_review"] == ("not_needed" if lang == "en" else "pending")


def test_s2_a_broken_prompt_file_stops_loading(tmp_path):
    raw = yaml.safe_load((PROMPT_DIR / f"{CHASE}.yaml").read_text("utf-8"))
    del raw["fallback"]["kn"]
    (tmp_path / f"{CHASE}.yaml").write_text(yaml.safe_dump(raw), "utf-8")
    with pytest.raises(PromptError, match="no fallback"):
        load_library(tmp_path)


# ---------- Registry and tools ----------


def test_s2_registry_has_the_five_agents():
    assert list(REGISTRY.agents) == ["kaaval", "reader", "matcher", "chaser", "explainer"]
    assert REGISTRY.agent("explainer").max_level == "L0"


@pytest.mark.parametrize(
    ("agent", "change", "message"),
    [
        ("explainer", {"tools": ["draft_message"]}, "above the agent's L0"),
        ("kaaval", {"actions": ["NO_ACTION", "DRAFT_SUPPLIER_QUERY"]}, "above the agent's L1"),
        ("chaser", {"tools": ["file_return"]}, "unknown tool"),
        ("chaser", {"max_level": "L3"}, "L3"),
        ("chaser", {"actions": ["NO_ACTION", "DELETE_CASE"]}, "unknown action"),
        ("chaser", {"prompts": ["p-missing-01"]}, "unknown prompt"),
    ],
)
def test_k7_registry_refuses(tmp_path, agent, change, message):
    shutil.copy(REGISTRY_DIR / "agents.v1.yaml", tmp_path)
    path = tmp_path / "agents.v1.yaml"
    raw = yaml.safe_load(path.read_text("utf-8"))
    next(a for a in raw["agents"] if a["id"] == agent).update(change)
    path.write_text(yaml.safe_dump(raw), "utf-8")
    with pytest.raises(RegistryError, match=message):
        load_registry(tmp_path)


def test_k7_an_agent_reads_only_its_own_tools_and_never_writes():
    chaser = REGISTRY.agent("chaser")
    box = Toolbox("chaser", chaser.tools, {"read_case": {"bill_no": "0457"}})
    assert box.call("read_case") == {"bill_no": "0457"}
    for forbidden in ("read_figures", "draft_message", "record_evidence"):
        with pytest.raises(ToolNotAllowed):
            box.call(forbidden)


def test_s2_get_agents():
    body = TestClient(app).get("/api/agents").json()
    chaser = next(a for a in body if a["id"] == "chaser")
    assert chaser["name"] == "Chaser" and chaser["cardAgent"] == "RESOLUTION"
    assert chaser["maxLevel"] == "L2" and chaser["registryVersion"] == 7
    assert {"id": CHASE, "version": 1, "sha256": LIBRARY[CHASE].sha256} in chaser["prompts"]
    assert chaser["toolKinds"] == {
        "read_case": "read",
        "read_reply": "read",
        "record_evidence": "internal",
        "draft_message": "external",
    }
    for agent in body:
        assert set(agent["toolKinds"]) == set(agent["tools"])
    reader = next(a for a in body if a["id"] == "reader")
    assert [p["id"] for p in reader["prompts"]] == [
        "p-bill-classify-01",
        "p-bill-read-01",
        "p-bill-reread-01",
    ]


# ---------- Autonomy ----------


def test_k7_every_action_has_a_level_and_none_is_l3():
    assert set(ACTION_LEVEL) == {a.value for a in ActionType}
    assert set(ACTION_LEVEL.values()) == {"L0", "L1", "L2"}


def _approval(**over):
    base = {
        "passport_id": 1,
        "decision_id": "dc-1",
        "action_type": "DRAFT_SUPPLIER_QUERY",
        "requested_by": "agent",
    }
    return Approval(**{**base, **over})


def _may_send(approval, *, kill_switch=False, decision_id="dc-1"):
    check_may_apply(
        "DRAFT_SUPPLIER_QUERY",
        kill_switch=kill_switch,
        approval=approval,
        decision_id=decision_id,
    )


def test_k7_l2_needs_a_recorded_ok():
    now = datetime.now(UTC)
    said_yes = {"status": "APPROVED", "approved_by": 1, "approved_at": now}
    for approval in (
        None,
        _approval(),  # pending
        _approval(status="APPROVED"),  # no who, no when
        _approval(status="APPROVED", approved_by=1),
        _approval(**{**said_yes, "status": "REJECTED"}),
        _approval(**said_yes, action_type="ASK_OWNER"),
        _approval(**said_yes, decision_id="dc-2"),  # the OK for another draft
        _approval(**said_yes, decision_id=None),
    ):
        with pytest.raises(ApprovalRequired):
            _may_send(approval)
    ok = _approval(**said_yes)
    _may_send(ok)
    with pytest.raises(ApprovalRequired):
        _may_send(ok, decision_id=None)
    with pytest.raises(Paused):
        _may_send(ok, kill_switch=True)
    with pytest.raises(KeyError):
        check_may_apply("FILE_GSTR3B", kill_switch=False, approval=ok)


# ---------- Kill switch ----------


@pytest.mark.parametrize("value", ["1", "true", "ON", "yes", "treu"])
def test_kill_switch_is_on_unless_clearly_off(value):
    assert AgentSettings.from_env({"AGENT_KILL_SWITCH": value}).kill_switch


@pytest.mark.parametrize("value", ["", "0", "false", "off", "no"])
def test_kill_switch_off(value):
    assert not AgentSettings.from_env({"AGENT_KILL_SWITCH": value}).kill_switch


@pytest.mark.parametrize("prompt_id", ["p-chase-r1-01", "p-reply-reader-01", "p-upload-nudge-01"])
def test_kill_switch_drops_to_l0(prompt_id):
    model = RecordedText({prompt_id: [GOOD_DRAFT]})
    killed = AgentSettings(kill_switch=True, live_draft_langs=LIVE.live_draft_langs)
    outcome = run(LocalRuntime(model=model), task_for(prompt_id), killed)
    assert model.calls == []
    assert outcome.status == "paused" and outcome.effect == "inform"
    assert outcome.card["autonomy_level"] == "L0"
    assert outcome.card["proposed_action"] == {"type": "NO_ACTION"}
    assert outcome.card["approval"]["required"] is False
    assert "paused" in outcome.summary


# ---------- Language setting, budget and failure ----------


def test_s2_a_language_that_is_not_live_gets_the_template():
    model = RecordedText({CHASE: [GOOD_DRAFT]})
    english_only = AgentSettings.from_env({"AGENT_LIVE_DRAFT_LANGS": " EN "})
    kannada = run(LocalRuntime(model=model), task_for(lang="kn"), english_only)
    assert model.calls == [] and "ನಮಸ್ಕಾರ" in kannada.output["text"]
    assert kannada.card["autonomy_level"] == "L2"
    english = run(LocalRuntime(model=model), task_for(), english_only)
    assert len(model.calls) == 1 and english.card["model"]["fallback"] is False


def _budget(**over) -> RunBudget:
    budget = RunBudget.from_packs(PACKS, AS_OF)
    for key, value in over.items():
        setattr(budget, key, value)
    return budget


PRICED = {"price_in": Decimal("1"), "price_out": Decimal("2")}


@pytest.mark.parametrize(
    ("budget", "settings", "reason"),
    [
        ({"steps": 12}, {}, "model steps"),
        ({"tokens": 40000}, {}, "this run has used its tokens"),
        ({"day_tokens": 200000}, {}, "today's token limit"),
        ({}, {"daily_cost_cap_usd": Decimal("1")}, "model prices are not"),
        ({"day_cost": Decimal("1")}, {"daily_cost_cap_usd": Decimal("1"), **PRICED}, "cost cap"),
        ({}, {"daily_cost_cap_usd": Decimal("0"), **PRICED}, "cost cap"),
    ],
)
def test_budget_over_a_limit_uses_the_template(budget, settings, reason):
    model = RecordedText({CHASE: [GOOD_DRAFT]})
    settings = AgentSettings(live_draft_langs=frozenset({"en"}), **settings)
    outcome = run(LocalRuntime(model=model), task_for(), settings, _budget(**budget))
    assert model.calls == []
    assert outcome.status == "done" and reason in outcome.fallback_reason


def test_budget_a_second_attempt_also_needs_budget():
    model = RecordedText({CHASE: [BAD, GOOD_DRAFT]})
    outcome = run(LocalRuntime(model=model), task_for(), LIVE, _budget(steps=11))
    assert len(model.calls) == 1 and "model steps" in outcome.fallback_reason


def test_budget_bad_values_are_refused():
    for env in ({"AGENT_DAILY_COST_CAP_USD": "a lot"}, {"AGENT_DAILY_COST_CAP_USD": "-1"}):
        with pytest.raises(ValueError):
            AgentSettings.from_env(env)


def test_fallback_after_two_rejections():
    outcome = run(recorded(CHASE, BAD, BAD, GOOD_DRAFT), task_for())
    assert [r.attempt for r in outcome.rejections] == [1, 2]
    assert [c.outcome for c in outcome.calls] == ["REJECTED", "REJECTED"]
    assert outcome.card["model"]["name"] == "template"
    assert "failed the checks" in outcome.fallback_reason


def test_fallback_not_needed_when_the_second_answer_is_good():
    outcome = run(recorded(CHASE, BAD, GOOD_DRAFT), task_for())
    assert outcome.output == GOOD_DRAFT and len(outcome.rejections) == 1
    assert [c.outcome for c in outcome.calls] == ["REJECTED", "OK"]


def test_model_down_uses_the_template_and_says_so():
    outcome = run(LocalRuntime(model=RecordedText({})), task_for())
    assert outcome.status == "done" and outcome.fallback_reason == "the model was unavailable"
    assert [c.outcome for c in outcome.calls] == ["ERROR"]
    claims = [c["text"] for c in outcome.card["rationale"]["claims"]]
    assert "Used the standard wording: the model was unavailable." in claims


# ---------- The model port ----------


class _Response:
    def __init__(self, body):
        self.body = body

    def raise_for_status(self):
        pass

    def json(self):
        return self.body


ASK = {"prompt_id": "p", "system": "s JSON", "user": "u", "schema": {}, "max_output_tokens": 5}


def test_s2_groq_request_and_reply():
    sent = {}

    def post(url, **kw):
        sent.update(url=url, **kw)
        return _Response(
            {
                "choices": [{"message": {"content": '{"text":"hi"}'}}],
                "usage": {"prompt_tokens": 7, "completion_tokens": 3},
            }
        )

    reply = GroqText("key", "some-model", post=post).complete(**ASK)
    assert (reply.text, reply.tokens_in, reply.tokens_out) == ('{"text":"hi"}', 7, 3)
    assert sent["url"] == GROQ_URL
    assert sent["headers"] == {"Authorization": "Bearer key"}
    assert sent["json"]["response_format"] == {"type": "json_object"}
    assert sent["json"]["max_completion_tokens"] == 5


def test_s2_fallback_chain_tries_the_next_provider():
    def broken(url, **kw):
        raise OSError("no network")

    down = GroqText("key", "first", post=broken)
    reply = FallbackChain([down, RecordedText({"p": [{"text": "ok"}]})]).complete(**ASK)
    assert reply.provider == "recorded" and [f.model for f in reply.failed] == ["first"]
    with pytest.raises(ModelUnavailable):
        FallbackChain([down]).complete(**ASK)


def test_s2_no_keys_means_no_model():
    assert text_model_from_env({}) is None
    assert text_model_from_env({"GROQ_API_KEY": "k"}) is None  # no model named


# ---------- What is recorded ----------


def _case(session):
    session.add(Client(id=1, name="c"))
    session.add(Passport(id=1, ref="LG-0001", client_id=1, type="MISSING_IN_2B"))
    session.commit()


def _record(session, outcome, settings=LIVE):
    approval = record_step(
        session, outcome, client_id=1, period="2026-11", run_kind="CHASE", settings=settings
    )
    session.commit()
    return approval


def test_s2_model_calls_record_prompt_hashes_tokens_and_cost(session):
    _case(session)
    settings = AgentSettings(live_draft_langs=frozenset({"en"}), **PRICED)
    _record(session, run(recorded(CHASE, BAD, GOOD_DRAFT), task_for(), settings), settings)
    rejected, ok = session.exec(select(ModelCallRow).order_by(ModelCallRow.id)).all()
    assert (ok.prompt_id, ok.prompt_version, ok.agent_id) == (CHASE, 1, "chaser")
    assert len(ok.input_sha256) == len(ok.output_sha256) == 64
    assert ok.input_sha256 == rejected.input_sha256  # same input, despite the random fence
    assert ok.output_sha256 != rejected.output_sha256
    assert (ok.tokens_in, ok.tokens_out, ok.cost_usd) == (100, 50, Decimal("0.000200"))
    assert (rejected.outcome, ok.outcome) == ("REJECTED", "OK")
    assert usage_today(session) == (300, Decimal("0.000400"))
    ok.tokens_in = 0
    with pytest.raises(ImmutableError):
        session.commit()


def test_s2_cost_is_unknown_without_prices(session):
    _case(session)
    _record(session, run(recorded(CHASE, GOOD_DRAFT), task_for()))
    assert session.exec(select(ModelCallRow)).one().cost_usd is None


def test_k7_an_l2_step_only_creates_a_pending_approval(session):
    _case(session)
    approval = _record(session, run(recorded(CHASE, GOOD_DRAFT), task_for(passport_id=1)))
    assert approval.status == "PENDING" and approval.approved_by is None
    assert session.get(Passport, 1).state == "OPEN"
    with pytest.raises(ApprovalRequired):
        check_may_apply(approval.action_type, kill_switch=False, approval=approval)


def test_k5_cards_chain_and_the_audit_chain_verifies(session):
    _case(session)
    first = run(recorded(CHASE, BAD), task_for(), decision_id="dc-a")
    _record(session, first)
    second = run(
        recorded(CHASE, GOOD_DRAFT),
        task_for(),
        decision_id="dc-b",
        prev_card_hash=last_card_hash(session, 1, "2026-11"),
    )
    _record(session, second)
    assert second.card["prev_hash"] == first.card["hash"]
    events = session.exec(select(AuditEvent).order_by(AuditEvent.seq)).all()
    assert [e.event_type for e in events] == [
        "CARD_REJECTED",
        "CARD_REJECTED",
        "DECISION_CARD_WRITTEN",
        "DECISION_CARD_WRITTEN",
    ]
    assert verify_chain(events) == []
    assert events[-1].payload["summary"] == second.summary
