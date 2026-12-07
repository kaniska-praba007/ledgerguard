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


# --- per-line contract (PR-3a): every line is checked against the rate for its own HSN ---------
def _line(hsn, taxable, cgst=None, sgst=None, igst=None, confidence=0.95):
    out = {
        "hsn_code": field(hsn, confidence),
        "taxable_value": field(taxable, confidence),
    }
    for name, v in (("cgst_amount", cgst), ("sgst_amount", sgst), ("igst_amount", igst)):
        if v is not None:
            out[name] = field(v, confidence)
    return out


CEMENT_AT_OLD_RATE = _line("2523", "10000.00", cgst="1400.00", sgst="1400.00")  # 14% + 14%
TOOTHPASTE = _line("33061010", "2000.00", cgst="50.00", sgst="50.00")  # 2.5% + 2.5%


def _bill(*lines):
    return {"invoice_date": "2025-11-10", "line_items": list(lines)}


def test_rq06_tax_rate_mixed_bill_fails_on_the_cement_line_only():
    out = check_tax_rate(ctx(_bill(CEMENT_AT_OLD_RATE, TOOTHPASTE)))
    assert out.status == RuleStatus.FAIL
    assert out.evidence_refs["failing_lines"] == [1]
    assert out.evidence_refs["unconfirmed_lines"] == []
    by_line = {r["line"]: r for r in out.evidence_refs["lines"]}
    assert by_line[1]["status"] == "FAIL" and by_line[1]["heads_off"] == ["CGST", "SGST"]
    assert by_line[2]["status"] == "PASS" and by_line[2]["heads_off"] == []
    assert "line 1 (HSN 2523)" in out.message and "line 2" not in out.message
    assert out.hedged


def test_rq06_tax_rate_all_lines_pass():
    cement = _line("2523", "10000.00", cgst="900.00", sgst="900.00")
    out = check_tax_rate(ctx(_bill(cement, TOOTHPASTE)))
    assert out.status == RuleStatus.PASS
    assert out.evidence_refs["failing_lines"] == [] and "all 2 lines" in out.message


def test_rq06_tax_rate_unconfirmed_lines_are_listed_and_give_uncertain():
    unknown = _line("9999", "500.00", cgst="45.00", sgst="45.00")
    out = check_tax_rate(ctx(_bill(TOOTHPASTE, unknown)))
    assert out.status == RuleStatus.UNCERTAIN
    assert out.evidence_refs["unconfirmed_lines"] == [2]
    assert "line 2 (HSN 9999)" in out.message and "CGST/SGST rate not confirmed" in out.message


def test_rq06_tax_rate_fail_wins_over_uncertain_and_lists_both():
    unknown = _line("9999", "500.00", cgst="45.00", sgst="45.00")
    out = check_tax_rate(ctx(_bill(CEMENT_AT_OLD_RATE, unknown)))
    assert out.status == RuleStatus.FAIL
    assert out.evidence_refs["failing_lines"] == [1]
    assert out.evidence_refs["unconfirmed_lines"] == [2]


def test_ns13_tax_rate_low_confidence_on_one_line_makes_only_that_line_uncertain():
    shaky = _line("2523", "10000.00", cgst="900.00", sgst="900.00", confidence=0.5)
    out = check_tax_rate(ctx(_bill(shaky, TOOTHPASTE)))
    assert out.status == RuleStatus.UNCERTAIN
    assert out.evidence_refs["unconfirmed_lines"] == [1]
    assert out.evidence_refs["lines"][0]["low_confidence_fields"]
    assert out.evidence_refs["lines"][1]["status"] == "PASS"


def test_ns26_tax_rate_lines_use_the_pack_in_force_on_the_invoice_date():
    # Same bill in August 2025 (pack v2): cement 14% + 14% was right, tooth powder was 6% + 6%.
    bill = {**_bill(CEMENT_AT_OLD_RATE, TOOTHPASTE), "invoice_date": "2025-08-15"}
    out = check_tax_rate(ctx(bill))
    assert out.status == RuleStatus.FAIL and out.evidence_refs["failing_lines"] == [2]
    assert out.evidence_refs["rate_pack_version"] == 2


def test_rq06_tax_rate_without_line_items_still_uses_the_flat_fields():
    f = {**V3, "cgst_amount": "900.00", "sgst_amount": "900.00"}
    assert "lines" not in check_tax_rate(ctx(f)).evidence_refs


# --- printed rate vs pack rate, and amount vs the printed rate: two separate failures ----------
def _printed(amount, rate, taxable="10000.00", hsn="2523"):
    return {
        **_line(hsn, taxable, cgst=amount, sgst=amount),
        "cgst_rate": field(rate),
        "sgst_rate": field(rate),
        "igst_rate": field("0.00"),
    }


def _kinds(out):
    return [(f["kind"], f["head"]) for f in out.evidence_refs["lines"][0]["failures"]]


def test_rq06_tax_rate_printed_rate_differs_but_the_bills_arithmetic_is_right():
    out = check_tax_rate(ctx(_bill(_printed("1400.00", "14"))))
    assert out.status == RuleStatus.FAIL
    assert _kinds(out) == [("RATE_DIFFERS", "CGST"), ("RATE_DIFFERS", "SGST")]
    assert "CGST: bill says 14%, rule says 9%" in out.message
    assert "amount" not in out.message


def test_ns13_tax_rate_right_printed_rate_but_wrong_amount():
    out = check_tax_rate(ctx(_bill(_printed("950.00", "9"))))
    assert _kinds(out) == [("AMOUNT_DIFFERS", "CGST"), ("AMOUNT_DIFFERS", "SGST")]
    assert "amount 950.00 is not taxable value 10000.00 x 9% = 900.00" in out.message
    assert "rule says" not in out.message


def test_rq06_tax_rate_both_failures_are_reported_separately():
    out = check_tax_rate(ctx(_bill(_printed("1000.00", "14"))))
    assert [k for k, _ in _kinds(out)] == ["RATE_DIFFERS", "AMOUNT_DIFFERS"] * 2


def test_rq06_tax_rate_printed_rate_matching_the_pack_passes():
    assert check_tax_rate(ctx(_bill(_printed("900.00", "9")))).status == RuleStatus.PASS


def test_rq06_tax_rate_bill_arithmetic_is_checked_even_without_a_confirmed_pack_rate():
    assert check_tax_rate(ctx(_bill(_printed("900.00", "9", hsn="9999")))).status == (
        RuleStatus.UNCERTAIN
    )
    out = check_tax_rate(ctx(_bill(_printed("950.00", "9", hsn="9999"))))
    assert out.status == RuleStatus.FAIL and _kinds(out)[0] == ("AMOUNT_DIFFERS", "CGST")


def test_rq06_tax_rate_low_confidence_printed_rate_is_uncertain():
    line = {**_printed("900.00", "9"), "cgst_rate": field("9", confidence=0.4)}
    out = check_tax_rate(ctx(_bill(line)))
    assert out.status == RuleStatus.UNCERTAIN
    assert out.evidence_refs["lines"][0]["low_confidence_fields"] == ["cgst_rate"]
