"""D1 generator (lane B): the manifest's expected outcomes must equal what the rules say when run
on the manifest values directly. No model is involved."""

import json
from decimal import Decimal

import pytest

from app.rules.base import RuleContext
from app.rules.gstin import ALGORITHMS
from app.rules.service import run_rules
from app.scripts import gen_bills
from tests.rule_helpers import EVAL_DAY, PACKS, field

FULL = 40  # the size D1 grows to


@pytest.fixture(scope="module")
def out(tmp_path_factory):
    return tmp_path_factory.mktemp("d1")


@pytest.fixture(scope="module")
def manifest(out):
    return gen_bills.generate(FULL, 1, out, pdf=False)


def _fields(bill: dict) -> dict:
    fields = {name: field(value) for name, value in bill["fields"].items()}
    lines = [{k: field(v) for k, v in ln.items()} for ln in bill["line_items"]]
    fields["line_items"] = field(lines)
    return fields


def _run(manifest: dict) -> dict[str, list]:
    """Every invoice-like bill, checked against the bills before it, as on upload."""
    earlier: list[dict] = []
    results = {}
    for number, bill in enumerate(manifest["bills"], start=1):
        if bill["doc_type"] == "NOT_INVOICE":
            continue
        ctx = RuleContext(_fields(bill), bill["doc_type"], PACKS, EVAL_DAY)
        results[bill["id"]] = run_rules(ctx, earlier)
        earlier.append({"document_id": number, **bill["fields"]})
    return results


def test_s1_gen_manifest_expectations_match_rules(manifest):
    results = _run(manifest)
    wrong = []
    for bill in manifest["bills"]:
        if bill["doc_type"] == "NOT_INVOICE":
            continue
        expected = [(e["rule_id"], e["status"]) for e in bill["expected_rules"]]
        actual = [(o.rule_id, o.status.value) for o in results[bill["id"]]]
        if expected != actual:
            wrong.append((bill["id"], bill["scenario"], sorted(set(actual) ^ set(expected))))
    assert wrong == []


def test_ns13_gen_line_error_is_on_the_seeded_line_only(manifest):
    bill = next(b for b in manifest["bills"] if b["scenario"] == "line_arithmetic_off")
    lines = [e for e in bill["expected_rules"] if e["rule_id"] == "ARITHMETIC_LINE"]
    assert [e["line"] for e in lines if e["status"] == "FAIL"] == [2]


def test_ns26_gen_rate_pack_version_follows_bill_date(manifest):
    results = _run(manifest)
    change = gen_bills.change_date(PACKS).isoformat()
    versions = set()
    for bill in manifest["bills"]:
        if bill["doc_type"] == "NOT_INVOICE":
            continue
        used = next(o for o in results[bill["id"]] if o.rule_id == "TAX_RATE").packs[0].version
        assert used == (2 if bill["fields"]["invoice_date"] < change else 3), bill["id"]
        versions.add(used)
    assert versions == {2, 3}


def test_ns10_gen_gstins_pass_checksum_except_the_seeded_ones(manifest):
    algo = PACKS.get("gst.gstin_format", 1).value["checksum_algorithm"]
    compute = ALGORITHMS[algo["algorithm"]]
    seeded = 0
    for bill in manifest["bills"]:
        if bill["doc_type"] == "NOT_INVOICE":
            continue
        bad = bill["scenario"] == "wrong_gstin_check_character"
        seeded += bad
        supplier, recipient = bill["fields"]["supplier_gstin"], bill["fields"]["recipient_gstin"]
        assert (compute(supplier[:14], algo) == supplier[14]) is not bad, bill["id"]
        assert compute(recipient[:14], algo) == recipient[14], bill["id"]
    assert seeded >= 1


def test_s1_gen_variety_at_full_size(manifest):
    bills = manifest["bills"]
    assert len(bills) == FULL
    hsns = {ln["hsn_code"] for b in bills for ln in b["line_items"]}
    assert hsns == set(PACKS.get(gen_bills.RATES, 3).value["hsn_rates"])
    assert {b["doc_type"] for b in bills} == {
        "INVOICE", "CREDIT_NOTE", "BILL_OF_SUPPLY", "NOT_INVOICE",
    }  # fmt: skip
    numbers = [b["fields"]["invoice_number"] for b in bills[:12] if b["fields"]]
    assert {"45", "A-045"} <= set(numbers)
    assert any(n.startswith("INV/") and n.endswith("/0045") for n in numbers)
    assert all(len(n) <= 16 for n in numbers)  # Rule 46(b), as quoted in the pack


def test_s1_gen_every_html_says_synthetic(manifest, out):
    for bill in manifest["bills"]:
        text = (out / bill["files"]["html"]).read_text("utf-8")
        assert f"<footer>{gen_bills.FOOTER}</footer>" in text, bill["id"]


def test_ns21_gen_menu_has_no_gstin_and_no_rules(manifest, out):
    menu = next(b for b in manifest["bills"] if b["doc_type"] == "NOT_INVOICE")
    assert menu["fields"] == {} and menu["expected_rules"] == []
    assert "GSTIN" not in (out / menu["files"]["html"]).read_text("utf-8")


def test_s1_gen_same_seed_same_output_and_larger_count_keeps_earlier_bills(manifest, tmp_path):
    first = gen_bills.generate(12, 1, tmp_path / "a", pdf=False)
    again = gen_bills.generate(12, 1, tmp_path / "b", pdf=False)
    assert first == again
    assert first["bills"] == manifest["bills"][:12]
    assert gen_bills.generate(12, 2, tmp_path / "c", pdf=False)["bills"] != first["bills"]


def test_s1_gen_falls_back_to_html_when_edge_is_missing(monkeypatch, tmp_path, capsys):
    monkeypatch.setattr(gen_bills, "find_edge", lambda: None)
    made = gen_bills.generate(2, 1, tmp_path)
    assert [b["files"]["pdf"] for b in made["bills"]] == [None, None]
    assert "HTML only" in capsys.readouterr().err


def test_s1_gen_falls_back_to_html_when_edge_is_blocked(monkeypatch, tmp_path, capsys):
    def blocked(*args, **kwargs):
        raise OSError("blocked by policy")

    monkeypatch.setattr(gen_bills, "find_edge", lambda: "msedge.exe")
    monkeypatch.setattr(gen_bills.subprocess, "run", blocked)
    made = gen_bills.generate(2, 1, tmp_path)
    assert [b["files"]["pdf"] for b in made["bills"]] == [None, None]
    assert "blocked by policy" in capsys.readouterr().err


def test_ns26_gen_old_cement_rate_is_reported_as_a_rate_difference_only(manifest):
    bill = next(b for b in manifest["bills"] if b["scenario"] == "cement_at_previous_rate")
    outcome = next(o for o in _run(manifest)[bill["id"]] if o.rule_id == "TAX_RATE")
    failures = outcome.evidence_refs["lines"][0]["failures"]
    assert [f["kind"] for f in failures] == ["RATE_DIFFERS", "RATE_DIFFERS"]
    assert "bill says 14%, rule says 9%" in outcome.message


def test_s1_gen_uncharged_heads_are_zero_and_charged_heads_have_a_rate(manifest):
    for bill in manifest["bills"]:
        for line in bill["line_items"]:
            for head in ("cgst", "sgst", "igst"):
                rate, amount = line[f"{head}_rate"], line[f"{head}_amount"]
                assert (rate == "0.00") == (amount == "0.00"), (bill["id"], head)


# ---------------------------------------------------------------------------- Hosur demo set
# Plan: docs/plans/S1-hosur-demo-set.md. Two passes through the catalogue, so repeats are covered.

HOSUR_FULL = 2 * len(gen_bills.HOSUR_CATALOGUE)


@pytest.fixture(scope="module")
def hosur_out(tmp_path_factory):
    return tmp_path_factory.mktemp("d1-hosur")


@pytest.fixture(scope="module")
def hosur(hosur_out):
    return gen_bills.generate(HOSUR_FULL, 1, hosur_out, pdf=False, profile="hosur")


def _invoices(manifest: dict) -> list[dict]:
    return [b for b in manifest["bills"] if b["doc_type"] != "NOT_INVOICE"]


def _without_pdf(manifest: dict) -> dict:
    return {
        **manifest,
        "bills": [{**b, "files": {**b["files"], "pdf": None}} for b in manifest["bills"]],
    }


def test_s1_hosur_manifest_expectations_match_rules(hosur):
    results = _run(hosur)
    for bill in _invoices(hosur):
        expected = [(e["rule_id"], e["status"]) for e in bill["expected_rules"]]
        actual = [(o.rule_id, o.status.value) for o in results[bill["id"]]]
        assert expected == actual, (bill["id"], bill["scenario"])


def test_s1_hosur_buyer_is_rameshs_business_in_tamil_nadu(hosur):
    algo = PACKS.get("gst.gstin_format", 1).value["checksum_algorithm"]
    buyer = hosur["buyer"]
    assert buyer["name"] == "Sri Murugan Stores & Hardwares" and buyer["state"] == "33"
    assert buyer["gstin"].startswith("33")
    assert ALGORITHMS[algo["algorithm"]](buyer["gstin"][:14], algo) == buyer["gstin"][14]
    for bill in _invoices(hosur):
        assert bill["fields"]["recipient_gstin"] == buyer["gstin"], bill["id"]
        assert bill["fields"]["recipient_name"] == buyer["name"], bill["id"]
        assert bill["fields"]["place_of_supply"] == "Tamil Nadu (33)", bill["id"]


def test_s1_hosur_most_suppliers_are_in_karnataka_with_igst(hosur):
    first_pass = _invoices(hosur)[: len(gen_bills.HOSUR_CATALOGUE) - 1]
    by_state: dict[str, set[str]] = {}
    for bill in first_pass:
        by_state.setdefault(bill["fields"]["supplier_gstin"][:2], set()).add(
            bill["fields"]["supplier_gstin"]
        )
    assert set(by_state) == {"29", "33"}
    assert 1 <= len(by_state["33"]) <= 2  # one or two local suppliers
    assert len(by_state["29"]) > len(by_state["33"])
    for bill in _invoices(hosur):
        f = bill["fields"]
        if bill["scenario"] in ("wrong_tax_type", "composition_bill_of_supply"):
            continue  # seeded: CGST+SGST across States; composition: no tax printed
        if f["supplier_gstin"].startswith("29"):
            assert Decimal(f["igst_amount"]) > 0 and Decimal(f["cgst_amount"]) == 0, bill["id"]
        else:
            assert Decimal(f["igst_amount"]) == 0 and Decimal(f["cgst_amount"]) > 0, bill["id"]


def test_s1_hosur_storyline_bill_0457_has_9000_igst_and_appears_once(hosur):
    story = [b for b in hosur["bills"] if b["fields"].get("invoice_number") == "0457"]
    assert [b["scenario"] for b in story] == ["hosur_storyline_0457"]
    f = story[0]["fields"]
    assert f["supplier_gstin"].startswith("29") and "Bengaluru" in f["supplier_address"]
    assert (f["invoice_date"], f["taxable_value"], f["igst_amount"], f["total_value"]) == (
        "2026-11-03", "50000.00", "9000.00", "59000.00",
    )  # fmt: skip
    assert all(e["status"] == "PASS" for e in story[0]["expected_rules"])


def test_ns26_hosur_old_cement_rate_is_one_igst_difference(hosur):
    bill = next(b for b in hosur["bills"] if b["scenario"] == "cement_at_previous_rate")
    outcome = next(o for o in _run(hosur)[bill["id"]] if o.rule_id == "TAX_RATE")
    assert outcome.status.value == "FAIL"
    assert [f["kind"] for f in outcome.evidence_refs["lines"][0]["failures"]] == ["RATE_DIFFERS"]


def test_s1_hosur_keeps_every_seeded_error_type(hosur):
    d1_kinds = {r.__name__ for r in gen_bills.CATALOGUE}
    assert d1_kinds < {r.__name__ for r in gen_bills.HOSUR_CATALOGUE}
    seeded = {b["scenario"] for b in hosur["bills"] if b["seeded_error"]}
    assert seeded >= {
        "duplicate_of_first", "cement_at_previous_rate", "wrong_tax_type", "line_arithmetic_off",
        "wrong_gstin_check_character", "non_invoice_menu", "missing_supplier_address",
        "invoice_total_off",
    }  # fmt: skip


def test_s1_committed_sets_match_the_generator(tmp_path):
    """data/synthetic/d1 is unchanged by the Hosur profile, and d1-hosur is current."""
    for profile, count, committed in (
        ("d1", 12, gen_bills.DEFAULT_OUT),
        ("hosur", len(gen_bills.HOSUR_CATALOGUE), gen_bills.HOSUR_OUT),
    ):
        made = gen_bills.generate(count, 1, tmp_path / profile, pdf=False, profile=profile)
        on_disk = json.loads((committed / "manifest.json").read_text("utf-8"))
        assert _without_pdf(on_disk) == made, profile
