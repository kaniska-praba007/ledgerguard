from app.db.enums import DocType, RuleStatus
from app.rules.missing_field import check_missing_fields
from tests.rule_helpers import ctx

FULL_INVOICE = {
    "supplier_name": "Synthetic Traders", "supplier_address": "1 Test Road, Bengaluru",
    "supplier_gstin": "27AAAAA0000A1Z2", "invoice_number": "INV-1", "invoice_date": "2026-11-05",
    "hsn_code": "7318", "description": "Bolts", "total_value": "11800.00",
    "taxable_value": "10000.00", "tax_rate": "18", "tax_amount": "1800.00", "reverse_charge": "N",
}  # fmt: skip


def test_rq06_missing_field_passes_when_always_required_fields_present():
    out = check_missing_fields(ctx(FULL_INVOICE))
    assert out.status == RuleStatus.PASS and out.actual == "none missing"
    assert "46(d)" in out.evidence_refs["not_evaluated"]  # conditional clauses are not guessed


def test_rq06_missing_field_fails_and_names_field_and_clause():
    f = {k: v for k, v in FULL_INVOICE.items() if k not in ("hsn_code", "supplier_gstin")}
    out = check_missing_fields(ctx(f))
    assert out.status == RuleStatus.FAIL
    assert out.evidence_refs["missing_fields"] == ["hsn_code", "supplier_gstin"]
    assert out.evidence_refs["missing_by_clause"]["46(g)"] == ["hsn_code"]
    assert out.evidence_refs["rule"] == "46"


def test_rq06_missing_field_blank_value_counts_as_missing():
    out = check_missing_fields(ctx({**FULL_INVOICE, "description": "   "}))
    assert out.status == RuleStatus.FAIL and out.evidence_refs["missing_fields"] == ["description"]


def test_rq06_missing_field_conditional_clause_alone_does_not_fail():
    f = {k: v for k, v in FULL_INVOICE.items()}  # no recipient fields at all
    assert check_missing_fields(ctx(f)).status == RuleStatus.PASS


def test_rq06_missing_field_uses_the_rule_for_the_document_type():
    bill = {
        k: v for k, v in FULL_INVOICE.items() if k not in ("total_value", "tax_rate", "tax_amount")
    }
    out = check_missing_fields(ctx(bill, doc_type=DocType.BILL_OF_SUPPLY.value))
    assert out.status == RuleStatus.PASS and out.evidence_refs["rule"] == "49"
    credit = check_missing_fields(ctx(FULL_INVOICE, doc_type=DocType.CREDIT_NOTE.value))
    assert credit.status == RuleStatus.FAIL
    assert "original_invoice_number" in credit.evidence_refs["missing_fields"]


def test_rq06_missing_field_not_applicable_to_not_invoice():
    assert check_missing_fields(ctx({}, doc_type=DocType.NOT_INVOICE.value)) is None


def test_ns30_missing_field_result_is_hedged_and_names_its_pack_version():
    out = check_missing_fields(ctx(FULL_INVOICE))
    assert out.hedged and [(p.pack, p.version) for p in out.packs] == [
        ("gst.invoice_required_fields", 1)
    ]
