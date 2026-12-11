from datetime import UTC, date, datetime
from pathlib import Path

import pytest

from app.agents.card import hash_ok
from app.agents.config import ModelConfig
from app.agents.document import DocumentAgent, normalise
from app.agents.llm import RecordedClient
from app.agents.prompts import load_library
from app.agents.verifier import VerifyContext, verify_card
from app.db.enums import RuleStatus
from app.runtime.local import LocalRuntime
from app.runtime.port import DocumentRequest
from tests import model_fixtures as mf
from tests.rule_helpers import PACKS

FIXTURES = Path(__file__).parent / "fixtures" / "model"
CONFIG = ModelConfig(extract="gemini-3.8-flash", escalate="gemini-escalate-test")
NOW = datetime(2026, 12, 7, 10, 0, tzinfo=UTC)


def request(**over) -> DocumentRequest:
    base = dict(
        document_id=7, client_id=1, sha256="a" * 64, mime="image/jpeg", content=b"synthetic",
        packs=PACKS, evaluated_on=date(2026, 12, 7),
    )  # fmt: skip
    return DocumentRequest(**{**base, **over})


def run(steps, **over):
    client = RecordedClient(steps)
    agent = DocumentAgent(client, CONFIG, clock=lambda: NOW, new_id=lambda: "dc-fixed0001")
    return LocalRuntime(agent).run_document(request(**over)), client


def test_ns21_not_an_invoice_stops_after_classification():
    result, client = run(mf.not_an_invoice())
    assert client.calls == [("classify", "gemini-3.8-flash")]  # no extraction, no second pass
    assert result.extraction is None
    action = result.card["proposed_action"]["type"]
    assert action == "NO_ACTION" and result.card["autonomy_level"] == "L0"
    assert "not an invoice" in result.card["rationale"]["claims"][0]["text"]
    assert all(result.card["verifier"].values()) and hash_ok(result.card)


def test_ns21_recorded_menu_fixture_loads_and_is_labelled_synthetic():
    client = RecordedClient.from_file(FIXTURES / "menu_not_invoice.json")
    assert "classify" in client.steps
    assert "SYNTHETIC" in (FIXTURES / "menu_not_invoice.json").read_text("utf-8")


def test_rq05_low_confidence_classification_abstains():
    steps = {"classify": {"doc_type": "INVOICE", "confidence": 0.4, "reason": "blurry"}}
    result, client = run(steps)
    assert result.card["proposed_action"]["type"] == "ABSTAIN" and result.extraction is None
    assert [c[0] for c in client.calls] == ["classify"]


def test_rq05_unsure_or_unreadable_classification_abstains():
    for answer in ({"doc_type": "UNSURE", "confidence": 0.9, "reason": "?"}, "not json"):
        result, _ = run({"classify": answer})
        assert result.card["proposed_action"]["type"] == "ABSTAIN"


def test_rq04_unreadable_extraction_abstains_without_an_extraction():
    result, _ = run({**mf.cement_bill(), "extract": "{broken"})
    assert result.card["proposed_action"]["type"] == "ABSTAIN" and result.extraction is None


def test_rq04_extraction_keeps_per_field_confidence_and_flags_uncertain_by_pack_floor():
    steps = mf.patched(mf.cement_bill(), invoice_number=mf.e("INV-1001", 0.60))
    result, _ = run({**steps, "escalate": {"fields": []}})
    entry = result.extraction.fields["invoice_number"]
    assert entry == {"value": "INV-1001", "confidence": 0.6, "uncertain": True}
    assert result.extraction.fields["supplier_name"]["uncertain"] is False  # floor 0.80 (pack)
    assert result.extraction.doc_type == "INVOICE"
    assert result.extraction.prompt_version == "p-bill-read-01"


def test_rq04_line_items_follow_the_per_line_contract():
    result, _ = run(mf.cement_bill())
    lines = result.extraction.fields["line_items"]["value"]
    assert set(lines[0]) == {"hsn_code", "description", "quantity", "unit_price", "taxable_value",
                             "cgst_amount", "sgst_amount", "igst_amount",
                             "cgst_rate", "sgst_rate", "igst_rate"}  # fmt: skip
    assert lines[0]["hsn_code"] == {"value": "2523", "confidence": 0.96, "uncertain": False}


def test_rq04_values_are_normalised_but_never_invented():
    assert normalise("taxable_value", "₹ 10,000.50") == ("10000.50", True)
    assert normalise("taxable_value", "ten thousand") == ("ten thousand", False)
    assert normalise("invoice_date", "2025-11-10") == ("2025-11-10", True)
    assert normalise("invoice_date", "10/11/25") == ("10/11/25", False)
    assert normalise("supplier_gstin", " 27aaaaa0000a1z2 ") == ("27AAAAA0000A1Z2", True)
    assert normalise("hsn_code", "2523 10") == ("252310", True)
    assert normalise("description", "  ") == (None, True)


def test_k5_the_card_names_model_prompt_and_every_model_call():
    result, _ = run(mf.cement_bill())
    card = result.card
    assert card["model"]["name"] == "gemini-3.8-flash"
    assert card["model"]["prompt_version"] == "p-bill-read-01" and card["model"]["temperature"] == 0
    assert card["model"]["prompt_sha256"] == load_library()["p-bill-read-01"].sha256
    assert [t["tool"] for t in card["tools_called"]] == ["model:classify", "model:extract"]
    assert card["model"]["raw_output_ref"] == card["tools_called"][1]["result_ref"]
    assert card["model"]["raw_output_ref"].removeprefix("sha256:") in result.raw_outputs
    assert card["decision_id"] == "dc-fixed0001" and card["ts"] == "2026-12-07T10:00:00.000000Z"


def test_k5_cards_chain_through_prev_hash_and_verify_independently():
    first, _ = run(mf.cement_bill())
    second, _ = run(mf.cement_bill(), prev_card_hash=first.card["hash"])
    assert second.card["prev_hash"] == first.card["hash"]
    assert hash_ok(second.card, expected_prev_hash=first.card["hash"])


def test_k5_the_runtime_card_passes_the_independent_verifier():
    from app.rules.base import RuleContext
    from app.rules.service import run_rules

    result, _ = run(mf.cement_bill())
    fields = result.extraction.fields
    outcomes = run_rules(RuleContext(fields, "INVOICE", PACKS, date(2026, 12, 7)), [])
    banned = PACKS.resolve("gst.banned_phrases", date(2026, 12, 7)).value["phrases"]
    report = verify_card(result.card, VerifyContext(7, fields, outcomes, banned))
    assert report.ok, report.problems
    statuses = {o.rule_id: o.status for o in outcomes}
    assert statuses["TAX_RATE"] == RuleStatus.FAIL and statuses["TAX_TYPE"] == RuleStatus.PASS


def test_ns30_failing_hedged_rule_gives_a_review_card_that_proposes_a_passport():
    result, _ = run(mf.cement_bill())
    card = result.card
    assert card["proposed_action"] == {
        "type": "OPEN_PASSPORT",
        "params": {"rule_ids": ["TAX_RATE"]},
    }
    assert card["confidence"] == "NEEDS_PROFESSIONAL_REVIEW" and card["autonomy_level"] == "L1"
    assert card["approval"]["required"] is False
    texts = " ".join(c["text"] for c in card["rationale"]["claims"])
    assert "Potential reconciliation issue" in texts and "ITC" not in texts
    assert card["inputs"]["rule_pack_versions"]["gst.tax_rates_demo"] == 3


# --- second pass -------------------------------------------------------------------------------
def test_s1_no_second_pass_when_confidence_is_high_and_validators_pass():
    _, client = run(mf.cement_bill())
    assert [c[0] for c in client.calls] == ["classify", "extract"]


def test_s1_second_pass_uses_the_escalation_model_and_only_money_gstin_hsn_fields():
    low = {
        "taxable_value": mf.e("10000.00", 0.5),
        "invoice_number": mf.e("INV-1001", 0.5),
        "supplier_name": mf.e("Sample Traders", 0.4),
    }
    steps = mf.patched(mf.cement_bill(), **low)
    steps["escalate"] = {"fields": [{"path": "taxable_value", "value": "10000.00",
                                     "confidence": 0.95}]}  # fmt: skip
    result, client = run(steps)
    assert client.calls[-1] == ("escalate", "gemini-escalate-test")
    sent = result.card["tools_called"][-1]
    assert sent["tool"] == "model:escalate"
    assert result.classification["escalated_paths"] == ["taxable_value"]  # not invoice_number/name


def test_s1_second_pass_agreement_raises_confidence_and_clears_uncertain():
    steps = mf.patched(mf.cement_bill(), taxable_value=mf.e("10000.00", 0.5))
    steps["escalate"] = {"fields": [{"path": "taxable_value", "value": "10000.00",
                                     "confidence": 0.95}]}  # fmt: skip
    result, _ = run(steps)
    assert result.extraction.fields["taxable_value"] == {
        "value": "10000.00", "confidence": 0.95, "uncertain": False,
    }  # fmt: skip


def test_s1_failed_gstin_checksum_triggers_the_second_pass_and_the_better_reading_wins():
    wrong = mf.SUPPLIER[:-1] + ("A" if mf.SUPPLIER[-1] != "A" else "B")  # confident, bad checksum
    steps = mf.patched(mf.cement_bill(), supplier_gstin=mf.e(wrong, 0.97))
    steps["escalate"] = {"fields": [{"path": "supplier_gstin", "value": mf.SUPPLIER,
                                     "confidence": 0.9}]}  # fmt: skip
    result, client = run(steps)
    assert client.calls[-1][0] == "escalate"
    assert result.extraction.fields["supplier_gstin"]["value"] == mf.SUPPLIER


def test_s1_total_mismatch_triggers_second_pass_on_the_money_fields_only():
    steps = mf.patched(mf.cement_bill(), total_value=mf.e("12900.00", 0.97))  # does not add up
    steps["escalate"] = {"fields": [{"path": "total_value", "value": "12800.00",
                                     "confidence": 0.93}]}  # fmt: skip
    result, _ = run(steps)
    assert set(result.classification["escalated_paths"]) == {"taxable_value", "tax_amount",
                                                             "total_value"}  # fmt: skip
    assert result.extraction.fields["total_value"]["value"] == "12800.00"


def test_s1_unresolved_disagreement_keeps_the_first_value_and_marks_it_uncertain():
    steps = mf.patched(mf.cement_bill(), taxable_value=mf.e("10000.00", 0.5))
    steps["escalate"] = {"fields": [{"path": "taxable_value", "value": "10600.00",
                                     "confidence": 0.9}]}  # fmt: skip
    result, _ = run(steps)
    assert result.extraction.fields["taxable_value"] == {
        "value": "10000.00", "confidence": 0.5, "uncertain": True,
    }  # fmt: skip


def test_s1_low_confidence_line_hsn_is_escalated_by_line_path():
    steps = mf.cement_bill()
    steps["extract"]["line_items"][0]["hsn_code"] = mf.e("2523", 0.5)
    steps["escalate"] = {"fields": [{"path": "line_items[1].hsn_code", "value": "2523",
                                     "confidence": 0.95}]}  # fmt: skip
    result, _ = run(steps)
    assert result.classification["escalated_paths"] == ["line_items[1].hsn_code"]
    hsn = result.extraction.fields["line_items"]["value"][0]["hsn_code"]
    assert hsn["confidence"] == 0.95 and hsn["uncertain"] is False


def test_s1_a_missing_recorded_step_is_an_error_not_a_silent_skip():
    steps = mf.patched(mf.cement_bill(), taxable_value=mf.e("10000.00", 0.5))  # needs "escalate"
    with pytest.raises(KeyError, match="escalate"):
        run(steps)


def test_rq04_reverse_charge_is_normalised_to_y_or_n():
    for raw, want in (("Yes", "Y"), ("y", "Y"), ("NO", "N"), (" n ", "N")):
        assert normalise("reverse_charge", raw) == (want, True)
    assert normalise("reverse_charge", "not applicable") == ("not applicable", False)


def test_rq04_line_rates_are_numbers_without_the_percent_sign():
    assert normalise("cgst_rate", "2.5%") == ("2.5", True)
    assert normalise("igst_rate", "18 %") == ("18", True)
    assert normalise("sgst_rate", "nine") == ("nine", False)


def test_s1_confidently_absent_tax_heads_do_not_trigger_a_second_pass():
    steps = mf.patched(mf.cement_bill(), igst_amount=mf.e("0.00", 0.99))
    steps["extract"]["line_items"][0]["igst_amount"] = mf.e("0.00", 0.99)
    steps["extract"]["line_items"][0]["igst_rate"] = mf.e("0.00", 0.99)
    result, client = run(steps)  # no "escalate" step recorded: a second pass would raise
    assert [c[0] for c in client.calls] == ["classify", "extract"]
    assert result.classification["escalated_paths"] == []
