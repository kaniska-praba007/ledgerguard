"""The sample business tells the same story as the frontend mock, so swapping the mock for the API
changes no screen. Compared with the mock's own snapshots (tests/fixtures/mock_v3).

The backend has MORE bills and suppliers than the mock (all of R2 §9.2) and two sales files the
mock doesn't list. Everything the mock does show must be here, with the same ids and values."""

import json
from datetime import date
from decimal import Decimal
from pathlib import Path

import pytest
from sqlmodel import select

from app.db.models import (
    CaFlag,
    Client,
    Document,
    Extraction,
    ImportBatch,
    Passport,
    Supplier,
    User,
)
from app.passports.month import build_month
from app.passports.sample import ROLES, load_sample
from tests.rule_helpers import PACKS

FIXTURES = Path(__file__).parent / "fixtures" / "mock_v3"
SNAPSHOTS = {
    p.stem.removeprefix("snapshot-"): json.loads(p.read_text("utf-8"))
    for p in sorted(FIXTURES.glob("snapshot-*.json"))
}
LAST = SNAPSHOTS[max(SNAPSHOTS)]


@pytest.fixture
def sample(session) -> Client:
    client = load_sample(session, PACKS)
    session.commit()
    return client


def test_s2_mock_business_and_people(session, sample):
    mock = LAST["business"]
    assert sample.sample_of == mock["id"]
    assert (sample.name, sample.town, sample.state_name, sample.state_code, sample.gstin) == (
        mock["name"],
        mock["town"],
        mock["state"],
        mock["stateCode"],
        mock["gstin"],
    )
    assert (sample.scheme, sample.default_filing_frequency.lower()) == (
        mock["scheme"],
        mock["filing"],
    )
    users = session.exec(select(User).where(User.client_id == sample.id))
    ours = {u.slug: (u.name, u.role, u.lang) for u in users}
    assert ours == {p["id"]: (p["name"], ROLES[p["role"]], p["lang"]) for p in LAST["people"]}


def test_s2_mock_suppliers(session, sample):
    stmt = select(Supplier).where(Supplier.client_id == sample.id)
    ours = {s.slug: s for s in session.exec(stmt)}
    for mock in LAST["suppliers"]:
        s = ours[mock["id"]]
        assert (s.name, s.city, s.state, s.gstin, s.lang, s.wa_number) == (
            mock["name"],
            mock["city"],
            mock["state"],
            mock["gstin"],
            mock["lang"],
            mock["waNumber"],
        )


@pytest.mark.parametrize("mock", LAST["bills"], ids=lambda b: b["id"])
def test_s2_mock_bills(session, sample, mock):
    document = session.exec(
        select(Document).where(Document.client_id == sample.id, Document.external_ref == mock["id"])
    ).one()
    assert (document.sha256, document.badge, document.source) == (
        mock["sha256"],
        mock["badge"],
        mock["source"],
    )
    fields = session.exec(select(Extraction).where(Extraction.document_id == document.id)).one()
    value = {k: v["value"] for k, v in fields.fields.items()}
    assert (value["invoice_number"], value["invoice_date"], value["place_of_supply"]) == (
        mock["invoiceNumber"],
        mock["invoiceDate"],
        mock["placeOfSupply"],
    )
    for ours, theirs in (
        ("taxable_value", "taxable"),
        ("cgst_amount", "cgst"),
        ("sgst_amount", "sgst"),
        ("igst_amount", "igst"),
        ("tax_amount", "tax"),
        ("total_value", "total"),
    ):
        assert Decimal(value[ours]) == Decimal(mock[theirs]), ours
    lines = [{k: v["value"] for k, v in line.items()} for line in value["line_items"]]
    assert [
        (x["hsn_code"], x["description"], x["quantity"], x["taxable_value"]) for x in lines
    ] == [(x["hsn"], x["description"], x["quantity"], x["taxable"]) for x in mock["lines"]]
    supplier = session.exec(
        select(Supplier).where(Supplier.client_id == sample.id, Supplier.slug == mock["supplierId"])
    ).one()
    assert value["supplier_name"] == supplier.name
    # hosur-007 prints a GSTIN that fails its check, so it is not its supplier's GSTIN
    assert (value["supplier_gstin"] == supplier.gstin) is (mock["id"] != "hosur-007")


@pytest.mark.parametrize("day", sorted(SNAPSHOTS))
def test_s2_mock_four_numbers_on_every_demo_date(session, sample, day):
    mock = SNAPSHOTS[day]["month"]
    m = build_month(session, sample, mock["period"], date.fromisoformat(day), PACKS)
    ours = {
        "taxCollected": f"{m.tax_collected.value:.2f}",
        "creditConfirmed": f"{m.credit_confirmed.value:.2f}",
        "stuck": f"{m.stuck.value:.2f}",
        "toPay": f"{m.to_pay.value:.2f}",
        "toPayIfFixed": f"{m.to_pay_if_fixed.value:.2f}",
        "creditIfFixed": f"{m.credit_if_fixed.value:.2f}",
        "fixBy": m.fix_by.isoformat(),
        "payBy": m.pay_by.isoformat(),
        "basis": m.basis,
    }
    assert ours == {k: mock[k] for k in ours}


def test_s2_mock_cases(session, sample):
    stmt = select(Passport).where(Passport.client_id == sample.id)
    ours = {p.external_ref: p for p in session.exec(stmt)}
    assert ours.pop("gstin-hosur-007").type == "GSTIN_INVALID"  # not a case on the screens
    cases = {c["id"]: c for s in SNAPSHOTS.values() for c in s["cases"]}
    assert set(ours) == set(cases) == set(LAST["month"]["stuckCaseIds"]) | set(cases)
    assert [p.type for p in (ours["case-0457"], ours["ims-tiles"], ours["rate-hosur-004"])] == [
        "MISSING_IN_2B",
        "UNKNOWN_IN_2B",
        "RATE_MISMATCH",
    ]
    m = build_month(session, sample, "2026-11", date(2026, 12, 14), PACKS)
    stuck = {x.ref: x.tax.total for x in m.stuck.lines if x.included}
    chase = cases["case-0457"]
    assert stuck == {chase["billId"]: Decimal(chase["amountAtStake"])}
    unknown = next(x for x in m.credit_confirmed.lines if x.ref == "ims-tiles")
    assert unknown.tax.total == Decimal(cases["ims-tiles"]["tax"])


def test_s2_mock_ca_flag(session, sample):
    flag = session.exec(select(CaFlag).where(CaFlag.client_id == sample.id)).one()
    (mock,) = LAST["caFlags"]
    assert (flag.external_ref, flag.title, flag.detail, flag.rule_ref, flag.source) == (
        mock["id"],
        mock["title"],
        mock["detail"],
        mock["ruleRef"],
        mock["source"],
    )
    assert flag.amount == Decimal(mock["amount"])
    assert [{"id": o["id"], "label": o["label"]} for o in flag.options] == mock["options"]


def test_s2_mock_uploads(session, sample):
    stmt = select(ImportBatch).where(ImportBatch.client_id == sample.id)
    ours = {b.external_ref: b for b in session.exec(stmt)}
    people = {u.id: u.slug for u in session.exec(select(User))}
    files = [u for u in LAST["uploads"] if u["kind"] in ("IMS_2A_VIEW", "GSTR_2B")]
    assert len(files) == 4
    for mock in files:
        b = ours[mock["id"]]
        assert (b.kind, b.period, b.received_on.isoformat(), people[b.received_by]) == (
            mock["kind"],
            mock["period"],
            mock["at"],
            mock["by"],
        )
        assert (b.original_filename, b.badge) == (mock["fileName"], mock["badge"])
