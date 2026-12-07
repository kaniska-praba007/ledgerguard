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


# --- per-item particulars are read from the lines ----------------------------------------------
def _line(hsn="7318", description="Bolts", cgst="90.00", rates=("9", "9", "0.00")):
    return {
        "hsn_code": hsn, "description": description,
        "cgst_amount": cgst, "sgst_amount": cgst, "igst_amount": "0.00",
        "cgst_rate": rates[0], "sgst_rate": rates[1], "igst_rate": rates[2],
    }  # fmt: skip


def _multi(*lines, **over):
    flat = {**FULL_INVOICE, "hsn_code": None, "description": None, "tax_rate": None}
    return {**flat, "line_items": list(lines), **over}


def test_rq06_missing_field_reads_hsn_description_and_rate_from_every_line():
    out = check_missing_fields(ctx(_multi(_line(), _line("3401", "Soap"))))
    assert out.status == RuleStatus.PASS


def test_rq06_missing_field_names_the_line_without_hsn_or_description():
    out = check_missing_fields(ctx(_multi(_line(), _line(hsn=None, description=" "))))
    assert out.status == RuleStatus.FAIL
    assert out.evidence_refs["missing_lines"] == {"description": [2], "hsn_code": [2]}
    assert "hsn_code (line 2)" in out.message


def test_rq06_missing_field_requires_a_rate_for_every_charged_head_on_every_line():
    half = _line(rates=("9", None, "0.00"))  # SGST charged, no SGST rate
    none = _line(rates=(None, None, None))
    out = check_missing_fields(ctx(_multi(_line(), half, none)))
    assert out.evidence_refs["missing_lines"] == {"tax_rate": [2, 3]}
    assert "tax_rate (lines 2, 3)" in out.message


def test_rq06_missing_field_one_invoice_level_rate_covers_lines_that_print_none():
    bare = _line(rates=(None, None, None))
    assert check_missing_fields(ctx(_multi(bare, bare, tax_rate="18"))).status == RuleStatus.PASS
    mixed = check_missing_fields(ctx(_multi(_line(), bare, tax_rate="18")))
    assert mixed.evidence_refs["missing_lines"] == {"tax_rate": [2]}


def test_rq06_missing_field_totals_only_line_needs_a_printed_rate():
    totals_only = _line(cgst=None, rates=(None, None, "0.00"))
    out = check_missing_fields(ctx(_multi(totals_only)))
    assert out.evidence_refs["missing_lines"] == {"tax_rate": [1]}
