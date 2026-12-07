"""Builders for Decision Card tests. All values are synthetic."""

from app.agents.card import seal
from app.agents.verifier import VerifyContext
from app.db.enums import RuleStatus
from app.rules.base import RuleOutcome

TS = "2026-12-07T10:00:00.000000Z"
OUTCOME = RuleOutcome(
    "TAX_RATE",
    RuleStatus.FAIL,
    "Potential reconciliation issue: line 1 (HSN 2523) CGST+SGST differs from the pack rate.",
    expected="line 1: CGST 900.0000; SGST 900.0000",
    actual="line 1: CGST 1400.00; SGST 1400.00",
)


def make_ctx(**over) -> VerifyContext:
    base = dict(
        document_id=7,
        fields={"supplier_gstin": {"value": "27AAAAA0000A1Z2", "confidence": 0.9}},
        outcomes=[OUTCOME],
        banned_phrases=["eligible for ITC", "penalty", "legal action"],
    )
    return VerifyContext(**{**base, **over})


def make_card(**over) -> dict:
    card = {
        "decision_id": "dc-test0001",
        "passport_id": None,
        "ts": TS,
        "agent": "DOCUMENT",
        "autonomy_level": "L1",
        "inputs": {"evidence_ids": ["doc:7"], "rule_pack_versions": {"gst.tax_rates_demo": 3}},
        "proposed_action": {"type": "OPEN_PASSPORT", "params": {"rule_ids": ["TAX_RATE"]}},
        "rationale": {
            "claims": [
                {
                    "text": OUTCOME.message + " Expected line 1: CGST 900; actual CGST 1400.",
                    "cites": ["rule:TAX_RATE", "doc:7"],
                }
            ]
        },
        "confidence": "NEEDS_PROFESSIONAL_REVIEW",
        "verifier": {
            "schema_ok": False,
            "citations_valid": False,
            "action_in_allowed_set": False,
            "linter_ok": False,
            "arithmetic_recomputed": False,
        },
        "approval": {"required": False, "by": None, "at": None},
        "model": {"name": "recorded:gemini", "prompt_version": "p-extract-01", "temperature": 0},
        "prev_hash": None,
        "hash": "",
    }
    card.update(over)
    return card


def sealed(**over) -> dict:
    return seal(make_card(**over))
