from app.db.enums import RuleStatus
from app.rules.duplicate import check_duplicate, normalise_invoice_number
from tests.rule_helpers import ctx, field, gstin_with_check

SUP = gstin_with_check("27AAAAA0000A1Z")
THIS = {"supplier_gstin": SUP, "invoice_number": "INV-2026/118", "invoice_date": "2026-11-05"}


def other(doc_id, **over):
    return {"document_id": doc_id, **THIS, **over}


def test_rq06_duplicate_passes_when_nothing_matches():
    out = check_duplicate(
        ctx(THIS),
        [
            other(7, invoice_number="INV-2026/119"),
            other(8, supplier_gstin=gstin_with_check("29BBBBB1111B1Z")),
        ],
    )
    assert out.status == RuleStatus.PASS and out.actual == "none"


def test_rq06_duplicate_passes_with_no_other_documents():
    assert check_duplicate(ctx(THIS), []).status == RuleStatus.PASS


def test_rq06_duplicate_fails_on_same_supplier_number_and_date():
    out = check_duplicate(ctx(THIS), [other(7)])
    assert out.status == RuleStatus.FAIL
    assert out.evidence_refs["duplicate_document_ids"] == [7]
    assert out.actual == "duplicate of document 7"
    assert "Potential reconciliation issue" in out.message


def test_rq06_duplicate_matches_despite_case_and_spaces_in_the_number():
    out = check_duplicate(ctx(THIS), [other(9, invoice_number="inv-2026/118 ")])
    assert out.status == RuleStatus.FAIL
    assert normalise_invoice_number(" inv 2026 /118") == "INV2026/118"


def test_rq06_duplicate_hyphen_and_slash_are_significant():
    assert (
        check_duplicate(ctx(THIS), [other(9, invoice_number="INV-2026-118")]).status
        == RuleStatus.PASS
    )


def test_rq06_duplicate_date_window_comes_from_the_pack():
    inside = other(7, invoice_date="2026-11-08")  # 3 days, the pack's window
    outside = other(8, invoice_date="2026-11-09")  # 4 days
    assert check_duplicate(ctx(THIS), [inside]).status == RuleStatus.FAIL
    assert check_duplicate(ctx(THIS), [outside]).status == RuleStatus.PASS


def test_rq06_duplicate_lists_every_match():
    out = check_duplicate(ctx(THIS), [other(12), other(7)])
    assert out.evidence_refs["duplicate_document_ids"] == [7, 12]


def test_rq06_duplicate_ignores_rows_with_unreadable_dates():
    assert (
        check_duplicate(ctx(THIS), [other(7, invoice_date="not a date")]).status == RuleStatus.PASS
    )


def test_rq06_duplicate_uncertain_when_a_key_field_is_missing():
    out = check_duplicate(ctx({"supplier_gstin": SUP, "invoice_date": "2026-11-05"}), [other(7)])
    assert out.status == RuleStatus.UNCERTAIN and out.evidence_refs["fields"] == ["invoice_number"]


def test_ns13_duplicate_uncertain_when_invoice_number_is_low_confidence():
    f = {**THIS, "invoice_number": field("INV-2026/118", confidence=0.4)}
    out = check_duplicate(ctx(f), [other(7)])
    assert out.status == RuleStatus.UNCERTAIN
    assert out.evidence_refs["low_confidence_fields"] == ["invoice_number"]
