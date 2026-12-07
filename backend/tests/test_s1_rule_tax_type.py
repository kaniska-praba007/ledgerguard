from app.db.enums import RuleStatus
from app.rules.tax_type import check_tax_type
from tests.rule_helpers import ctx, field, gstin_with_check

KA = gstin_with_check("29AAAAA0000A1Z")
MH = gstin_with_check("27BBBBB1111B1Z")
MH2 = gstin_with_check("27CCCCC2222C1Z")
BASE = {"invoice_date": "2025-08-15", "hsn_code": "7318"}  # rate pack v2: CGST/SGST confirmed


def _fields(supplier, recipient, **heads):
    return {**BASE, "supplier_gstin": supplier, "recipient_gstin": recipient, **heads}


def test_rq06_tax_type_passes_igst_between_states():
    out = check_tax_type(ctx(_fields(KA, MH, igst_amount="1800.00")))
    assert out.status == RuleStatus.PASS and out.expected == out.actual == "IGST"
    assert (
        out.evidence_refs["supplier_state"] == "29" and out.evidence_refs["recipient_state"] == "27"
    )


def test_rq06_tax_type_passes_cgst_sgst_within_state():
    out = check_tax_type(ctx(_fields(MH, MH2, cgst_amount="900.00", sgst_amount="900.00")))
    assert out.status == RuleStatus.PASS and out.actual == "CGST+SGST"


def test_rq06_tax_type_fails_igst_on_intrastate():
    out = check_tax_type(ctx(_fields(MH, MH2, igst_amount="1800.00")))
    assert out.status == RuleStatus.FAIL
    assert (out.expected, out.actual) == ("CGST+SGST", "IGST")
    assert "Potential reconciliation issue" in out.message


def test_rq06_tax_type_fails_cgst_sgst_on_interstate():
    out = check_tax_type(ctx(_fields(KA, MH, cgst_amount="900.00", sgst_amount="900.00")))
    assert out.status == RuleStatus.FAIL and out.expected == "IGST"


def test_rq06_tax_type_fails_when_both_kinds_are_charged():
    out = check_tax_type(
        ctx(_fields(MH, MH2, cgst_amount="900", sgst_amount="900", igst_amount="5"))
    )
    assert out.status == RuleStatus.FAIL and out.actual == "CGST+SGST+IGST"


def test_rq06_tax_type_zero_amounts_count_as_not_charged():
    out = check_tax_type(ctx(_fields(KA, MH, igst_amount="1800.00", cgst_amount="0.00")))
    assert out.status == RuleStatus.PASS


def test_rq06_tax_type_uncertain_without_recipient_gstin():
    out = check_tax_type(ctx({**BASE, "supplier_gstin": KA, "igst_amount": "10"}))
    assert out.status == RuleStatus.UNCERTAIN


def test_rq06_tax_type_uncertain_when_no_tax_amounts_extracted():
    assert check_tax_type(ctx(_fields(KA, MH))).status == RuleStatus.UNCERTAIN


def test_rq06_tax_type_uncertain_on_unknown_state_code():
    bad = gstin_with_check("00AAAAA0000A1Z")
    out = check_tax_type(ctx(_fields(bad, MH, igst_amount="10")))
    assert out.status == RuleStatus.UNCERTAIN and out.evidence_refs["state_codes"] == ["00"]


def test_ns13_tax_type_low_confidence_head_is_uncertain():
    f = _fields(MH, MH2, igst_amount=field("1800.00", confidence=0.5))
    out = check_tax_type(ctx(f))
    assert out.status == RuleStatus.UNCERTAIN
    assert out.evidence_refs["low_confidence_fields"] == ["igst_amount"]


def test_ns30_tax_type_result_is_hedged_while_packs_are_unverified():
    out = check_tax_type(ctx(_fields(KA, MH, igst_amount="1800.00")))
    assert out.hedged


def test_rq06_tax_type_intrastate_is_uncertain_when_cgst_sgst_rate_not_confirmed():
    # From 22 Sep 2025 (rate pack v3) the CGST/SGST rates are a stub: never derived from IGST.
    f = {**_fields(MH, MH2, igst_amount="1800.00"), "invoice_date": "2025-11-10"}
    out = check_tax_type(ctx(f))
    assert out.status == RuleStatus.UNCERTAIN
    assert "CGST/SGST rate not confirmed" in out.message
    assert out.evidence_refs["rate_pack_version"] == 3
    assert "gst.tax_rates_demo" in [p.pack for p in out.packs]


def test_rq06_tax_type_intrastate_is_uncertain_for_an_hsn_outside_the_demo_list():
    f = {**_fields(MH, MH2, cgst_amount="9", sgst_amount="9"), "hsn_code": "9999"}
    assert check_tax_type(ctx(f)).status == RuleStatus.UNCERTAIN


def test_rq06_tax_type_interstate_does_not_need_cgst_sgst_rates():
    f = {**_fields(KA, MH, igst_amount="1800.00"), "invoice_date": "2025-11-10"}
    assert check_tax_type(ctx(f)).status == RuleStatus.PASS
