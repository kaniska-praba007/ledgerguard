from app.db.enums import RuleStatus
from app.rules.tax_rate import check_tax_rate
from tests.rule_helpers import ctx, field

# Rate pack v2 (to 21 Sep 2025): HSN 7318 is IGST 18, CGST 9, SGST 9.
# v3 (from 22 Sep 2025): IGST 18, CGST 9, SGST 9 (SGST assumed equal to CGST).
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


def test_rq06_tax_rate_november_intrastate_line_passes_at_the_confirmed_cgst_sgst_rate():
    # Rate pack v3, CGST read from Notification 9/2025-Central Tax (Rate): 7318 is 9% + 9%.
    out = check_tax_rate(ctx({**V3, "cgst_amount": "900.00", "sgst_amount": "900.00"}))
    assert out.status == RuleStatus.PASS
    assert out.evidence_refs["rate_pack_version"] == 3
    assert out.evidence_refs["rate_percent"] == {"CGST": "9", "SGST": "9"}
    assert "assumed equal to CGST" in out.evidence_refs["sgst_rate_note"]
    assert "gst.tax_rates_demo" in [p.pack for p in out.packs]


def test_rq06_tax_rate_november_intrastate_line_fails_at_the_old_rate():
    # 14% + 14% was the cement CGST/SGST to 21 Sep 2025; from 22 Sep 2025 it is 9% + 9%.
    f = {**V3, "hsn_code": "2523", "cgst_amount": "1400.00", "sgst_amount": "1400.00"}
    out = check_tax_rate(ctx(f))
    assert out.status == RuleStatus.FAIL and out.evidence_refs["heads_off"] == ["CGST", "SGST"]
    assert check_tax_rate(ctx({**f, "invoice_date": "2025-08-15"})).status == RuleStatus.PASS


def test_rq06_tax_rate_november_reduced_rate_goods_use_the_schedule_i_rate():
    f = {**V3, "hsn_code": "3306", "cgst_amount": "250.00", "sgst_amount": "250.00"}  # 2.5% + 2.5%
    assert check_tax_rate(ctx(f)).status == RuleStatus.PASS


def test_rq06_tax_rate_uncertain_for_an_hsn_outside_the_demo_list():
    for base in (V2, V3):
        f = {**base, "hsn_code": "9999", "cgst_amount": "900", "sgst_amount": "900"}
        out = check_tax_rate(ctx(f))
        assert out.status == RuleStatus.UNCERTAIN and "CGST/SGST rate not confirmed" in out.message


def test_rq06_tax_rate_igst_is_checked_against_the_v3_igst_rate():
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
