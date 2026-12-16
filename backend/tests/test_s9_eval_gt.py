"""S9 eval harness: on ground-truth fields the rules give every outcome the D1 manifests expect,
and the report counts what it should. Pure: no model, no database."""

from eval.run import Bill, BillResult, fmt_rate, load_set, main, same, summarise, wilson


def test_s9_wilson_interval_brackets_the_rate():
    lo, hi = wilson(9, 10)
    assert lo < 0.9 < hi and 0 <= lo and hi <= 1
    assert wilson(0, 0) is None
    assert fmt_rate(0, 0).startswith("n/a")


def test_s9_values_are_normalised_before_comparing():
    assert same("taxable_value", "6034.00", "6,034")
    assert same("supplier_gstin", "36ynd mq2297F7Z5", "36YNDMQ2297F7Z5")
    assert same("place_of_supply", "Tamil Nadu (33)", "33-Tamil Nadu")
    assert not same("invoice_number", "INV/1", "INV/2")


def test_s9_gt_mode_matches_every_d1_outcome(tmp_path):
    for name in ("D1", "D1-HOSUR"):
        assert (
            main(["--set", name, "--mode", "gt", "--day", "2026-12-16", "--out", str(tmp_path)])
            == 0
        )
    runs = sorted(tmp_path.iterdir())
    assert len(runs) == 2
    for run in runs:
        text = (run / "results.md").read_text("utf-8")
        assert "## Misses (listed, not hidden)\n\n- none" in text
        assert "Errors" not in text


def test_s9_summary_scores_misses_and_false_flags_and_skips_errors():
    rs = [
        BillResult("a", "x", False, "INVOICE", "INVOICE", [("TAX_TYPE", None, "FAIL")], []),
        BillResult("b", "y", False, "INVOICE", "INVOICE", [], [("TAX_RATE", 1, "FAIL")]),
        BillResult("c", "z", False, "INVOICE", None, [], [], error="no answer"),
    ]
    s = summarise(rs, "gt")
    assert s["recall"] == (0, 1) and s["precision"] == (0, 1) and s["not_run"] == 1
    assert len(s["misses"]) == 1 and len(s["wrong_fails"]) == 1 and s["asked"] == []


def test_s9_d1_manifest_loads_with_full_expected_outcomes():
    bills, digest = load_set("D1")
    assert len(bills) == 12 and len(digest) == 64
    assert all(isinstance(b, Bill) and b.full_expected is not None for b in bills)
