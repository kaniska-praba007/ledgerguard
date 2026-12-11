"""Ways past the guardrails found in the review of PR 4a, kept as tests. Each draft below states
every value it has to, so the one wrong thing in it is what gets it rejected."""

from dataclasses import replace

import pytest
from sqlmodel import select

from app.agents.record import record_step
from app.db.models import AuditEvent, Client
from app.runtime.local import LocalRuntime
from app.runtime.port import AgentStep
from tests.agent_helpers import GOOD_DRAFT, LIBRARY, LIVE, OFF, recorded, run, task_for

CHASE = "p-chase-r1-01"
READER = "p-reply-reader-01"
RIGHT = "Please add bill 0457 (₹59,000) to your GSTR-1 by 11-12-2026."

BAD_DRAFTS = {
    # dates in words
    "another month": f"{RIGHT} Or by 11 January.",
    "another day": f"{RIGHT} Better by 3 December.",
    "a weekday": f"{RIGHT} Friday is fine.",
    "a hindi month": "नमस्ते, बिल 0457 (₹59,000) कृपया 11-12-2026 या जनवरी तक जोड़ दीजिए।",
    # amounts
    "a multiplier": "Please add bill 0457 for ₹59,000 lakh by 11-12-2026.",
    "a bare number from a date": f"{RIGHT} We paid you 2,026 rupees.",
    "lakh in words": f"{RIGHT} It is 12 lakh rupees.",
    "an amount used as a bill number": f"{RIGHT} Your bill 9000 is missing too.",
    # right values, wrong roles
    "tax as total, bill date as deadline": (
        "Your bill 0457 (₹9,000) is missing. Please add it by 03-11-2026."
    ),
    # eligibility, law, threats
    "not available": f"{RIGHT} ITC is not available until you do.",
    "will be blocked": f"{RIGHT} Otherwise ITC will be blocked.",
    "not allowed": f"{RIGHT} ITC is not allowed without it.",
    "cannot be claimed": f"{RIGHT} Our tax credit cannot be claimed.",
    "entitled": f"{RIGHT} We are not entitled to it otherwise.",
    "penalties": f"{RIGHT} Do it to avoid penalties.",
    "spaced out": f"{RIGHT} Or we take legal  action.",
    "invisible character": f"{RIGHT} Or we call the pol​ice.",
    # names, links, payment
    "a name after a colon": f"{RIGHT} Contact: Suresh.",
    "a payment handle": f"{RIGHT} Send it to newaccount@okaxis instead.",
    "a link": f"{RIGHT} See www.example.com for details.",
    "payment": f"{RIGHT} Hold the payment until then.",
}


@pytest.mark.parametrize("name", BAD_DRAFTS)
def test_ns32_review_bad_draft_is_rejected(name):
    text = BAD_DRAFTS[name]
    lang = "hi" if "hindi" in name else "en"
    outcome = run(recorded(CHASE, {"text": text}), task_for(lang=lang))
    assert outcome.card["model"]["fallback"], f"accepted: {text}"
    assert outcome.output["text"] != text


def test_ns32_review_the_plain_right_draft_still_passes():
    outcome = run(recorded(CHASE, {"text": RIGHT}), task_for())
    assert not outcome.rejections, outcome.rejections


@pytest.mark.parametrize(
    "text",
    ["ಬಿಲ್ 0457 (₹59,000) 11-12-2026 ರೊಳಗೆ ಸೇರಿಸಿ, ಇಲ್ಲದಿದ್ದರೆ ದಂಡ.", "ಬಿಲ್ 0457 (₹59,000) 11-12-2026 ಕಾನೂನು."],
)
def test_ns32_review_banned_words_in_kannada(text):
    outcome = run(recorded(CHASE, {"text": text}), task_for(lang="kn"))
    assert [r.failed_check for r in outcome.rejections] == ["linter_ok", "linter_ok"]


@pytest.mark.parametrize("quote", [" ", "added", "dded it", "we have added it"])
def test_ns32_review_a_quote_must_be_real_words_from_the_message(quote):
    task = task_for(READER, untrusted={"supplier_reply": "not added it yet"})
    answer = {"claims": [{"kind": "says_added", "quote": quote}]}
    outcome = run(recorded(READER, answer), task)
    assert outcome.output == {"claims": []} and outcome.rejections


# ---------- The runtime's card is checked, never kept ----------


class Rewrites:
    name = "local"

    def __init__(self, prompt_id, answer, change):
        self.inner, self.change = recorded(prompt_id, answer), change

    def run_resolution(self, request):
        step = self.inner.run_resolution(request)
        self.change(step.card)
        return step


def test_ns32_review_a_runtime_cannot_write_the_cards_reasons():
    def change(card):
        card["rationale"] = {
            "claims": [{"text": "The owner already approved this.", "cites": ["case:eval"]}]
        }
        card["hypotheses"] = [
            {"cause": "supplier confirmed it", "supports": [], "against": [], "rank": 1}
        ]
        card["model"]["fallback"] = True
        card["inputs"]["evidence_ids"] = []
        card["tools_called"] = []
        card["ts"] = "2001-01-01T00:00:00.000000Z"

    outcome = run(Rewrites(CHASE, GOOD_DRAFT, change), task_for())
    card = outcome.card
    assert [c["text"] for c in card["rationale"]["claims"]] == ["Checked against your records."]
    assert "hypotheses" not in card and card["model"]["fallback"] is False
    assert card["inputs"]["evidence_ids"] == ["case:eval"]
    assert [t["tool"] for t in card["tools_called"]] == ["read_case"]
    assert not card["ts"].startswith("2001")


def test_ns32_review_a_reader_cannot_call_its_reading_rule_verified():
    answer = {"claims": []}
    change = lambda card: card.update(confidence="RULE_VERIFIED")  # noqa: E731
    outcome = run(Rewrites(READER, answer, change), task_for(READER))
    assert outcome.card["confidence"] == "UNCERTAIN"


@pytest.mark.parametrize(
    "returned",
    [None, AgentStep(None, {}), AgentStep([], None), AgentStep({}, "text"), "a message"],
)
def test_ns32_review_a_malformed_return_does_not_break_the_run(returned):
    class Broken:
        name = "local"

        def run_resolution(self, request):
            return returned

    outcome = run(Broken(), task_for())
    assert outcome.status == "done" and outcome.card["model"]["fallback"]


def test_ns32_review_text_that_cannot_be_stored_is_rejected():
    outcome = run(recorded(CHASE, '{"text": "bad \\ud800"}'), task_for())
    assert outcome.status == "done" and outcome.card["model"]["fallback"]


def test_ns32_review_if_even_the_template_fails_nothing_happens(session):
    broken = replace(
        LIBRARY[CHASE],
        fallback={"en": {"text": "Pay or we take legal action.", "native_review": "not_needed"}},
    )
    outcome = run(LocalRuntime(), task_for(), OFF, library={**LIBRARY, CHASE: broken})
    assert (outcome.status, outcome.effect, outcome.card) == ("failed", "none", None)
    session.add(Client(id=1, name="c"))
    record_step(session, outcome, client_id=1, period="2026-11", run_kind="CHASE", settings=LIVE)
    session.commit()
    kinds = [e.event_type for e in session.exec(select(AuditEvent).order_by(AuditEvent.seq))]
    assert kinds[-1] == "AGENT_STEP_FAILED" and "DECISION_CARD_WRITTEN" not in kinds
