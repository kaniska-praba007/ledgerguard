from app.db.enums import RuleStatus
from app.rules.gstin import CHECKSUM_RULE, FORMAT_RULE, check_gstin
from tests.rule_helpers import ctx, field, gstin_with_check

GOOD = gstin_with_check("27AAAAA0000A1Z")


def _by_rule(outs):
    return {o.rule_id: o for o in outs}


def test_ns10_gstin_checksum_passes():
    out = _by_rule(check_gstin(ctx({"supplier_gstin": GOOD, "invoice_date": "2026-11-05"})))
    assert out[FORMAT_RULE].status == RuleStatus.PASS
    assert out[CHECKSUM_RULE].status == RuleStatus.PASS
    assert out[CHECKSUM_RULE].expected == out[CHECKSUM_RULE].actual == GOOD[-1]


def test_ns10_gstin_checksum_fails():
    wrong = GOOD[:-1] + ("3" if GOOD[-1] != "3" else "4")
    out = _by_rule(check_gstin(ctx({"supplier_gstin": wrong, "invoice_date": "2026-11-05"})))
    assert out[FORMAT_RULE].status == RuleStatus.PASS
    assert out[CHECKSUM_RULE].status == RuleStatus.FAIL
    assert out[CHECKSUM_RULE].expected == GOOD[-1]
    assert out[CHECKSUM_RULE].actual == wrong[-1]


def test_ns10_gstin_wrong_length_fails_format_and_checksum_is_uncertain():
    out = _by_rule(check_gstin(ctx({"supplier_gstin": GOOD[:-1], "invoice_date": "2026-11-05"})))
    assert out[FORMAT_RULE].status == RuleStatus.FAIL
    assert out[CHECKSUM_RULE].status == RuleStatus.UNCERTAIN


def test_ns10_gstin_unknown_state_code_fails_format():
    bad = gstin_with_check("00AAAAA0000A1Z")
    out = _by_rule(check_gstin(ctx({"supplier_gstin": bad, "invoice_date": "2026-11-05"})))
    assert out[FORMAT_RULE].status == RuleStatus.FAIL
    assert any("state code" in p for p in out[FORMAT_RULE].evidence_refs["problems"])


def test_ns10_gstin_characters_outside_alphabet_fail_format():
    out = _by_rule(
        check_gstin(ctx({"supplier_gstin": "27AAAAA0000A1Z#", "invoice_date": "2026-11-05"}))
    )
    assert out[FORMAT_RULE].status == RuleStatus.FAIL


def test_ns10_gstin_lowercase_is_normalised():
    out = _by_rule(check_gstin(ctx({"supplier_gstin": GOOD.lower(), "invoice_date": "2026-11-05"})))
    assert out[CHECKSUM_RULE].status == RuleStatus.PASS


def test_ns13_low_confidence_gstin_is_uncertain_not_failed():
    c = ctx(
        {"supplier_gstin": field(GOOD[:-1] + "0", confidence=0.4), "invoice_date": "2026-11-05"}
    )
    out = check_gstin(c)
    assert {o.status for o in out} == {RuleStatus.UNCERTAIN}
    assert out[0].evidence_refs["low_confidence_fields"] == ["supplier_gstin"]


def test_ns10_missing_gstin_is_uncertain():
    out = check_gstin(ctx({"invoice_date": "2026-11-05"}))
    assert {o.status for o in out} == {RuleStatus.UNCERTAIN}


def test_ns30_results_carry_pack_status_and_are_hedged_while_unverified():
    out = check_gstin(ctx({"supplier_gstin": GOOD, "invoice_date": "2026-11-05"}))
    assert all(o.pack_status == "UNVERIFIED" and o.hedged for o in out)
    assert {p.pack for p in out[0].packs} == {"gst.gstin_format", "gst.state_codes"}


def test_k2_missing_invoice_date_uses_evaluation_date_and_says_so():
    out = check_gstin(ctx({"supplier_gstin": GOOD}))
    assert "valid_date_assumed" in out[0].evidence_refs


def test_ns10_check_gstin_algo_script_reports_counts_only(tmp_path, capsys):
    from app.tools.check_gstin_algo import main

    f = tmp_path / "gstins.txt"
    f.write_text(f"{GOOD}\n{GOOD[:-1]}9\n\n", encoding="utf-8")
    assert main(f) == 1
    out = capsys.readouterr().out
    assert "1 of 2" in out and GOOD not in out  # never prints a GSTIN
    f.write_text(GOOD + "\n", encoding="utf-8")
    assert main(f) == 0
    assert main(tmp_path / "missing.txt") == 2
