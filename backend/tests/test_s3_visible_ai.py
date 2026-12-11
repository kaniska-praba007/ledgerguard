"""S3 PR 10b: live drafts and "Why?" with named slots, the month summary, and the AI-written
marker. Synthetic data, stand-in models, no network."""

from datetime import date

import pytest
from sqlmodel import select

from app.agents.budget import AgentSettings
from app.agents.labels import LANGS, _table
from app.agents.loop import run_up_to
from app.agents.prompts import load_library
from app.agents.slots import REQUIRED, RULE, SLOT
from app.agents.textmodel import RecordedText
from app.db.models import AuditEvent, Client, DecisionCard
from app.passports.sample import load_sample
from app.passports.why import decision_view
from app.runtime.local import LocalRuntime
from app.scripts import draft_live
from tests.conformance.stand_in import StandInText, local_runtime
from tests.rule_helpers import PACKS

LIVE = AgentSettings(live_draft_langs=frozenset({"en"}))
ALL_LIVE = AgentSettings(live_draft_langs=frozenset(LANGS))


@pytest.fixture
def business(session) -> Client:
    client = load_sample(session, PACKS)
    session.commit()
    return client


def month(session, business, runtime, day="2027-01-14", settings=LIVE):
    run_up_to(session, business, date.fromisoformat(day), PACKS, settings, runtime)


def steps(session, prompt_id: str) -> list[AuditEvent]:
    events = session.exec(select(AuditEvent).order_by(AuditEvent.seq))
    return [e for e in events if e.payload.get("prompt_id") == prompt_id]


def view(session, event, runtime, lang="en", settings=LIVE):
    return decision_view(
        session,
        session.get(Client, event.client_id),
        event,
        lang,
        PACKS,
        settings,
        runtime,
    )


def test_s3_slots_every_required_name_is_one_the_prompt_is_given():
    for prompt_id, names in REQUIRED.items():
        prompt = load_library()[prompt_id]
        assert set(names) <= set(prompt.input_schema["required"]), prompt_id


def test_s3_slots_every_fact_has_a_label_in_four_languages():
    for prompt in load_library().values():
        if prompt.uses_model and prompt.id in REQUIRED:
            for name in prompt.input_schema["required"]:
                assert len(_table()["facts"][name]) == len(LANGS), name


def test_s3_marker_on_every_model_text(session, business):
    runtime = local_runtime()
    month(session, business, runtime)
    written = [e for e in session.exec(select(AuditEvent)) if e.payload.get("ai_written")]
    assert written
    for event in written:
        marker, text = event.payload["ai_written"], event.payload["output"]["text"]
        assert marker["fallback"] is False and marker["model"] == "stand-in", text
        assert marker["facts"] and not SLOT.search(text)
    message = view(session, written[0], runtime).message
    assert message.ai_written.facts


def test_s3_slots_a_model_that_writes_its_own_figures_gets_the_standard_wording(session, business):
    model = RecordedText({"p-chase-r1-01": [{"text": "Please add bill 0457 by 11-12-2026."}]})
    month(session, business, LocalRuntime(model=model), "2026-12-09", ALL_LIVE)
    event = steps(session, "p-chase-r1-01")[0]
    assert event.payload["ai_written"]["fallback"] is True
    assert "0457" in event.payload["output"]["text"]  # our template
    first, second = [c for c in model.calls if c["prompt_id"] == "p-chase-r1-01"][:2]
    assert RULE in first["system"] and "{cutoff_date}" in first["system"]
    assert "was refused" not in first["user"] and "was refused" in second["user"]


def test_s3_month_summary_is_worded_by_the_model_with_labelled_figures(session, business):
    text = (
        "For {month_label}: {to_pay}, {pay_by}. "
        "So far {tax_collected}, {credit_confirmed} and {stuck}."
    )
    model = RecordedText({"p-month-summary-02": [{"text": text}]})
    month(
        session,
        business,
        LocalRuntime(model=model),
        settings=AgentSettings(live_draft_langs=frozenset({"en", "ta", "kn", "hi"})),
    )
    [event] = steps(session, "p-month-summary-02")[:1]
    out = event.payload["output"]["text"]
    if event.payload["lang"] == "en":
        assert "tax to pay ₹" in out and event.payload["ai_written"]["fallback"] is False
    else:  # the recorded answer is English, so another language keeps its template
        assert event.payload["ai_written"]["fallback"] is True


@pytest.mark.parametrize("lang", ["en", "ta", "kn", "hi"])
def test_s3_why_for_a_step_that_is_not_about_one_bill(session, business, lang):
    month(session, business, LocalRuntime())
    event = (steps(session, "p-month-summary-02") or steps(session, "p-upload-nudge-01"))[0]
    explanation = view(session, event, LocalRuntime(), lang).explanation
    assert explanation is not None and explanation.template_id == "p-why-month-01"
    assert explanation.fallback is True and "{" not in explanation.text
    card = session.get(DecisionCard, f"{event.payload['decision_id']}-why2-{lang}")
    assert card.card["autonomy_level"] == "L0"


def test_s3_draft_live_reports_a_rate_per_prompt():
    """The measuring script itself, with the stand-in model (no real call)."""
    tallies, _, stopped = draft_live.measure(StandInText(), AgentSettings(), 1)
    assert stopped is None and set(tallies) == set(draft_live.ACTIONS)
    assert all(t.asked == 1 for t in tallies.values())
    text = draft_live.report(tallies, 0, stopped, 1)
    assert all(f"| {p} |" in text for p in draft_live.ACTIONS)
