"""In demo mode an upload to the sample business is read and checked but stays out of the sample
month. All data is synthetic."""

import json
from datetime import date, timedelta
from pathlib import Path

import pytest
from sqlalchemy import create_engine
from sqlalchemy.pool import StaticPool
from sqlmodel import Session, SQLModel, select

from app.agents import slots
from app.agents.budget import AgentSettings
from app.agents.loop import run_up_to
from app.db.models import Client, Extraction, RuleResult
from app.passports.month import data_window
from app.passports.sample import load_sample
from app.passports.snapshot import build_snapshot
from app.rules.names import rule_name
from app.rules.service import evaluate_extraction
from app.runtime.local import LocalRuntime
from app.uploads import store_upload
from tests.rule_helpers import PACKS

BILLS = Path(__file__).resolve().parents[2] / "data" / "synthetic" / "d1-hosur" / "manifest.json"
UPLOADS = ("hosur-001", "hosur-002", "hosur-013")


def _field(value):
    return {"value": value, "confidence": 1.0, "uncertain": False}


def upload(session: Session, client: Client, bill_id: str, received: date) -> Extraction:
    """What an upload leaves behind once read: the stored file, its reading, the rule results."""
    bills = json.loads(BILLS.read_text("utf-8"))["bills"]
    bill = next(b for b in bills if b["id"] == bill_id)
    document, _ = store_upload(
        session,
        client_id=client.id,
        data=f"%PDF synthetic upload {bill_id}".encode(),
        filename=f"{bill_id}.pdf",
        mime="application/pdf",
        received_on=received,
    )
    fields = {k: _field(v) for k, v in bill["fields"].items() if v is not None}
    fields["line_items"] = _field(
        [{k: _field(v) for k, v in line.items()} for line in bill["line_items"]]
    )
    extraction = Extraction(
        document_id=document.id,
        doc_type=bill["doc_type"],
        fields=fields,
        model_name="synthetic",
        prompt_version="none",
    )
    session.add(extraction)
    session.flush()
    evaluate_extraction(session, extraction.id, PACKS)
    session.commit()
    return extraction


@pytest.fixture
def sample():
    engine = create_engine("sqlite://", poolclass=StaticPool)
    SQLModel.metadata.create_all(engine)
    with Session(engine) as session:
        client = load_sample(session, PACKS)
        session.commit()
        yield session, client
    engine.dispose()


def every_day(session: Session, client: Client):
    first, last = data_window(session, client.id)
    return [first + timedelta(days=n) for n in range((last - first).days + 1)]


def run_to(session: Session, client: Client, day: date) -> None:
    run_up_to(session, client, day, PACKS, AgentSettings(), LocalRuntime())
    session.commit()


def story(session: Session, client: Client, day: date) -> dict:
    run_to(session, client, day)
    shown = build_snapshot(session, client, day, PACKS)
    return {
        "numbers": [
            shown.month.tax_collected,
            shown.month.credit_confirmed,
            shown.month.stuck,
            shown.month.to_pay,
        ],
        "cases": [c.id for c in shown.cases],
        "bills": [b.id for b in shown.bills],
    }


def test_s3_practice_uploads_change_nothing_on_any_demo_date(sample, monkeypatch):
    monkeypatch.setenv("DEMO_MODE", "1")
    session, client = sample
    other_engine = create_engine("sqlite://", poolclass=StaticPool)
    SQLModel.metadata.create_all(other_engine)
    with Session(other_engine) as untouched:
        twin = load_sample(untouched, PACKS)
        untouched.commit()
        first = every_day(session, client)[0]
        for bill_id in UPLOADS:  # there from the first day, so every date could see them
            upload(session, client, bill_id, first)
        for day in every_day(untouched, twin):
            assert story(session, client, day) == story(untouched, twin, day), day
    other_engine.dispose()


def test_s3_a_practice_upload_is_still_checked_for_duplicates(sample, monkeypatch):
    monkeypatch.setenv("DEMO_MODE", "1")
    session, client = sample
    read = upload(session, client, "hosur-013", date(2026, 12, 1))  # the sample has bill 0457
    stmt = select(RuleResult).where(
        RuleResult.extraction_id == read.id, RuleResult.rule_id == "DUPLICATE"
    )
    assert session.exec(stmt).one().status == "FAIL"


@pytest.mark.parametrize("is_sample, demo", [(True, "0"), (False, "1")])
def test_s3_otherwise_an_upload_counts(sample, monkeypatch, is_sample, demo):
    """The cause of ₹11,147.84: hosur-001 and its copy hosur-002, ₹1,073.92 of tax each, joined
    the ₹9,000 stuck."""
    monkeypatch.setenv("DEMO_MODE", demo)
    session, client = sample
    day = date(2026, 12, 14)
    run_to(session, client, day)
    client.is_sample = is_sample
    session.add(client)
    session.commit()
    before = build_snapshot(session, client, day, PACKS).month.stuck
    for bill_id in ("hosur-001", "hosur-002"):
        upload(session, client, bill_id, date(2026, 12, 1))
    after = build_snapshot(session, client, day, PACKS).month.stuck
    assert (str(before), str(after)) == ("9000.00", "11147.84")


@pytest.mark.parametrize(
    "text, filled",
    [
        ("That means {money}", "That means the bill's tax is held."),
        ("Because of this, {money}", "Because of this, the bill's tax is held."),
        ("{money}", "The bill's tax is held."),
        ("Done. {money}", "Done. The bill's tax is held."),
        ("That means {who}", "That means Nandi Paints has not filed."),
    ],
)
def test_s3_a_sentence_carried_on_loses_its_capital(text, filled):
    values = {"money": "The bill's tax is held.", "who": "Nandi Paints has not filed."}
    assert slots.fill(text, values) == filled


def test_s3_a_rule_is_named_for_a_person():
    assert rule_name("gst.tax_rates_demo", 3) == "GST rate list (CGST notification 9/2025), v3"
    assert "gst." not in rule_name("gst.gstin_format", 1)


def test_s3_every_gst_pack_has_a_readable_name():
    for pack_id in PACKS.ids():
        if pack_id.startswith("gst."):
            assert not rule_name(pack_id, 1).startswith(pack_id), pack_id
