from app.db.enums import RuleStatus
from app.rules.tax_rate import check_tax_rate
from tests.rule_helpers import ctx, field

# Rate pack v2 (to 21 Sep 2025): HSN 7318 is IGST 18, CGST 9, SGST 9.
# v3 (from 22 Sep 2025): IGST only.
V2 = {"invoice_date": "2025-08-15", "hsn_code": "7318", "taxable_value": "10000.00"}
V3 = {**V2, "invoice_date": "2025-11-10"}


def test_rq06_tax_rate_passes_igst_at_the_pack_rate():
    out = check_tax_rate(ctx({**V2, "igst_amount": "1800.00"}))
    assert out.status == RuleStatus.PASS
    assert "gst.tax_rates_demo" in [p.pack for p in out.packs]


def test_rq06_tax_rate_passes_cgst_sgst_at_the_pack_rates():
    out = check_tax_rate(ctx({**V2, "cgst_amount": "900.00", "sgst_amount": "900.00"}))
    assert out.status == RuleStatus.PASS and out.evidence_refs["rate_pack_version"] == 2


def test_rq06_tax_rate_fails_when_the_rate_differs():
    out = check_tax_rate(ctx({**V2, "igst_amount": "1200.00"}))
    assert out.status == RuleStatus.FAIL
    assert out.evidence_refs["heads_off"] == ["IGST"]
    assert "Potential reconciliation issue" in out.message


def test_rq06_tax_rate_uses_the_pack_in_force_on_the_invoice_date():
    cement = {**V2, "hsn_code": "2523", "igst_amount": "2800.00"}  # 28% to 21 Sep 2025
    assert check_tax_rate(ctx(cement)).status == RuleStatus.PASS
    after = {**cement, "invoice_date": "2025-11-10"}  # 18% from 22 Sep 2025
    assert check_tax_rate(ctx(after)).status == RuleStatus.FAIL


def test_rq06_tax_rate_uncertain_when_cgst_sgst_rate_not_confirmed():
    # From 22 Sep 2025 (rate pack v3) the CGST/SGST rates are a stub: never derived from IGST.
    out = check_tax_rate(ctx({**V3, "cgst_amount": "900.00", "sgst_amount": "900.00"}))
    assert out.status == RuleStatus.UNCERTAIN
    assert "CGST/SGST rate not confirmed" in out.message
    assert out.evidence_refs["rate_pack_version"] == 3
    assert "gst.tax_rates_demo" in [p.pack for p in out.packs]


def test_rq06_tax_rate_uncertain_for_an_hsn_outside_the_demo_list():
    f = {**V2, "hsn_code": "9999", "cgst_amount": "900", "sgst_amount": "900"}
    out = check_tax_rate(ctx(f))
    assert out.status == RuleStatus.UNCERTAIN and "CGST/SGST rate not confirmed" in out.message


def test_rq06_tax_rate_igst_is_still_checked_when_cgst_sgst_rates_are_a_stub():
    assert check_tax_rate(ctx({**V3, "igst_amount": "1800.00"})).status == RuleStatus.PASS


def test_rq06_tax_rate_uncertain_without_taxable_value_or_amounts():
    no_taxable = {k: v for k, v in V2.items() if k != "taxable_value"}
    assert check_tax_rate(ctx({**no_taxable, "igst_amount": "1"})).status == RuleStatus.UNCERTAIN
    assert check_tax_rate(ctx(V2)).status == RuleStatus.UNCERTAIN


def test_ns13_tax_rate_low_confidence_amount_is_uncertain():
    out = check_tax_rate(ctx({**V2, "igst_amount": field("1800.00", confidence=0.5)}))
    assert out.status == RuleStatus.UNCERTAIN
    assert out.evidence_refs["low_confidence_fields"] == ["igst_amount"]


def test_ns30_tax_rate_result_is_hedged_while_the_rate_pack_is_unverified():
    assert check_tax_rate(ctx({**V2, "igst_amount": "1800.00"})).hedged
