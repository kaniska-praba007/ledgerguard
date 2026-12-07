from datetime import date

from app.db.enums import RuleStatus
from app.rules.arithmetic import LINE_RULE, TOTAL_RULE, check_lines, check_total
from tests.rule_helpers import ctx, field

BASE = {
    "invoice_date": "2026-11-05",
    "taxable_value": "10000.00",
    "tax_amount": "1800.00",
    "total_value": "11800.00",
}


def test_rq06_arithmetic_passes_within_tolerance():
    out = check_total(ctx({**BASE, "total_value": "11800.90"}))  # 0.90 off, limit is 1.00
    assert out.rule_id == TOTAL_RULE and out.status == RuleStatus.PASS
    assert out.expected == "11800.00" and out.actual == "11800.90"
    assert out.evidence_refs["tolerance"] == "1.00"


def test_ns13_arithmetic_fails_when_digit_misread():
    out = check_total(ctx({**BASE, "total_value": "17800.00"}))  # 1 read as 7
    assert out.status == RuleStatus.FAIL
    assert out.expected == "11800.00" and out.actual == "17800.00"
    assert out.evidence_refs["difference"] == "6000.00"
    assert "Potential reconciliation issue" in out.message


def test_rq06_arithmetic_tolerance_boundary_is_inclusive():
    assert check_total(ctx({**BASE, "total_value": "11801.00"})).status == RuleStatus.PASS
    assert check_total(ctx({**BASE, "total_value": "11801.01"})).status == RuleStatus.FAIL


def test_ns13_low_confidence_field_is_flagged():
    wrong_and_unsure = {**BASE, "total_value": field("17800.00", confidence=0.55)}
    out = check_total(ctx(wrong_and_unsure))
    assert out.status == RuleStatus.UNCERTAIN  # never FAIL on a figure we are unsure we read
    assert out.evidence_refs["low_confidence_fields"] == ["total_value"]


def test_ns13_extractor_uncertain_flag_is_flagged_even_with_high_confidence():
    out = check_total(ctx({**BASE, "tax_amount": field("1800.00", 0.99, uncertain=True)}))
    assert out.status == RuleStatus.UNCERTAIN


def test_ns13_missing_or_non_numeric_figure_is_uncertain():
    gone = {k: v for k, v in BASE.items() if k != "tax_amount"}
    assert check_total(ctx(gone)).status == RuleStatus.UNCERTAIN
    assert check_total(ctx({**BASE, "total_value": "1l800"})).status == RuleStatus.UNCERTAIN


def test_k1_confidence_floor_is_read_from_the_pack_not_code():
    # 0.80 is the pack value: exactly on the floor is confident, just under is not
    on = check_total(ctx({**BASE, "total_value": field("11800.00", 0.80)}))
    under = check_total(ctx({**BASE, "total_value": field("11800.00", 0.79)}))
    assert on.status == RuleStatus.PASS and under.status == RuleStatus.UNCERTAIN


def test_k2_tolerance_pack_is_resolved_by_evaluation_date_not_invoice_date():
    # v1 (effective 2017) lacks field_confidence_min; v2 starts 2026-12-06. An old invoice date
    # must still be checked with the tolerance setting in force today.
    out = check_total(ctx({**BASE, "invoice_date": "2024-01-15"}, evaluated_on=date(2026, 12, 7)))
    assert out.status == RuleStatus.PASS
    assert [(p.pack, p.version) for p in out.packs] == [("gst.tolerances", 2)]


LINES = [
    {"quantity": "10", "unit_price": "250.00", "amount": "2500.00"},
    {"quantity": "3", "unit_price": "99.50", "amount": "298.50"},
]


def test_rq06_line_arithmetic_passes():
    out = check_lines(ctx({**BASE, "line_items": LINES}))
    assert [o.rule_id for o in out] == [LINE_RULE, LINE_RULE]
    assert all(o.status == RuleStatus.PASS for o in out)


def test_ns13_line_arithmetic_fails_on_the_wrong_line_only():
    bad = [LINES[0], {**LINES[1], "amount": "398.50"}]
    out = check_lines(ctx({**BASE, "line_items": bad}))
    assert [o.status for o in out] == [RuleStatus.PASS, RuleStatus.FAIL]
    assert out[1].evidence_refs["line"] == 2 and out[1].expected == "298.50"


def test_ns13_line_with_missing_figure_is_uncertain():
    out = check_lines(ctx({**BASE, "line_items": [{"quantity": "1", "unit_price": "5"}]}))
    assert out[0].status == RuleStatus.UNCERTAIN


def test_rq06_no_line_items_means_no_line_results():
    assert check_lines(ctx(BASE)) == []


def _entry(v, confidence=0.95):
    return {"value": v, "confidence": confidence, "uncertain": False}


def test_rq06_line_arithmetic_reads_the_per_line_contract():
    line = {
        "quantity": _entry("10"), "unit_price": _entry("250.00"), "taxable_value": _entry("2500.00")
    }  # fmt: skip
    out = check_lines(ctx({**BASE, "line_items": [line]}))
    assert [o.status for o in out] == [RuleStatus.PASS]
    wrong = {**line, "taxable_value": _entry("2600.00")}
    assert check_lines(ctx({**BASE, "line_items": [wrong]}))[0].status == RuleStatus.FAIL


def test_ns13_line_arithmetic_low_confidence_names_the_line_field():
    line = {
        "quantity": _entry("10", 0.4), "unit_price": _entry("250.00"),
        "taxable_value": _entry("2500.00"),
    }  # fmt: skip
    out = check_lines(ctx({**BASE, "line_items": [line]}))
    assert out[0].status == RuleStatus.UNCERTAIN
    assert out[0].evidence_refs["low_confidence_fields"] == ["quantity"]
