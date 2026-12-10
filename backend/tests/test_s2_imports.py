"""S2 PR 2: importers and the import endpoint (RQ-07). Synthetic files."""

import json
from datetime import date
from decimal import Decimal
from hashlib import sha256

import pytest
from fastapi.testclient import TestClient
from sqlmodel import Session, select

from app.db.enums import ImportKind
from app.db.models import AuditEvent, ImmutableError, ImportBatch, ReturnRecord, SalesRecord
from app.db.session import get_session
from app.main import app
from app.passports.importers import SALES_COLUMNS, ImportRejected
from tests.s2_helpers import NANDI, OUR_GSTIN, business, excel_2b, gstr2b, ims_view, load, row

DEC_14 = date(2026, 12, 14)
ROW = row("0457", "2026-11-03")


def _gstr1(**extra) -> bytes:
    item = {"num": 1, "itm_det": {"rt": 18, "txval": 1000.5, "camt": 90.05, "samt": 90.05}}
    return json.dumps(
        {
            "gstin": OUR_GSTIN,
            "fp": "112026",
            "b2b": [{"ctin": NANDI, "inv": [{"inum": "S-1", "idt": "02-11-2026", "itms": [item]}]}],
            "b2cs": [{"pos": "33", "rt": 5, "txval": 2000, "camt": 50, "samt": 50}],
            **extra,
        }
    ).encode()


def _csv(line: str = "S-1,2026-11-02,,33,18,1000.00,,90.00,90.00") -> bytes:
    return f"{','.join(SALES_COLUMNS)}\n{line}\n".encode()


def test_rq07_gstr2b_json_is_stored_with_hash_as_of_and_ims_action(session):
    c = business(session)
    data = gstr2b([ROW, row("9", "2026-11-04", ims="R")])
    batch = load(session, c, ImportKind.GSTR_2B, data, DEC_14)
    assert batch.sha256 == sha256(data).hexdigest() and batch.content == data
    assert batch.as_of == DEC_14 and batch.record_count == 2
    records = session.exec(select(ReturnRecord).order_by(ReturnRecord.id)).all()
    assert [r.ims_action for r in records] == ["NONE", "REJECT"]
    assert records[0].igst == Decimal("9000.00") and records[0].invoice_no_normalised == "457"
    assert any("deemed accepted" in f for f in batch.findings)
    event = session.exec(select(AuditEvent)).one()
    assert event.event_type == "IMPORT_RECEIVED" and event.payload["sha256"] == batch.sha256


def test_rq07_the_same_file_again_is_the_same_import(session):
    c = business(session)
    first = load(session, c, ImportKind.GSTR_2B, gstr2b([ROW]), DEC_14)
    again = load(session, c, ImportKind.GSTR_2B, gstr2b([ROW]), DEC_14)
    assert first.id == again.id and len(session.exec(select(ReturnRecord)).all()) == 1


def test_rq07_gstr2b_excel_is_read(session):
    c = business(session)
    sheet = [(NANDI, "Nandi", "0457", "03-11-2026", 50000, 9000.0, 0, 0, 0)]
    load(session, c, ImportKind.GSTR_2B, excel_2b(sheet), DEC_14)
    record = session.exec(select(ReturnRecord)).one()
    assert (record.invoice_date, record.igst) == (date(2026, 11, 3), Decimal("9000.00"))


def test_rq07_ims_view_is_read(session):
    c = business(session)
    batch = load(session, c, ImportKind.IMS_2A_VIEW, ims_view([ROW]), DEC_14)
    assert batch.as_of == date(2026, 12, 8) and batch.record_count == 1


def test_s2_gstr1_gives_invoice_and_summary_sales(session):
    c = business(session)
    load(session, c, ImportKind.GSTR_1, _gstr1(), DEC_14)
    invoice, summary = session.exec(select(SalesRecord).order_by(SalesRecord.id)).all()
    assert (invoice.invoice_no, invoice.taxable) == ("S-1", Decimal("1000.50"))
    assert summary.invoice_no is None and summary.cgst == Decimal("50.00")


def test_s2_sales_register_csv_is_read(session):
    c = business(session)
    load(session, c, ImportKind.SALES_REGISTER, _csv(), DEC_14)
    sale = session.exec(select(SalesRecord)).one()
    assert sale.buyer_gstin is None and sale.sgst == Decimal("90.00") and sale.igst == 0


@pytest.mark.parametrize(
    ("kind", "data", "why"),
    [
        (ImportKind.GSTR_2B, b"not json", "not readable JSON"),
        (ImportKind.GSTR_2B, ims_view([ROW]), "not a GSTR-2B"),
        (ImportKind.GSTR_2B, gstr2b([ROW], period="2026-10"), "return period"),
        (ImportKind.GSTR_2B, gstr2b([ROW]).replace(OUR_GSTIN.encode(), b"X" * 15), "GSTIN"),
        (ImportKind.GSTR_2B, gstr2b([ROW]).replace(b"9000.0", b'"lots"'), "not an amount"),
        (ImportKind.GSTR_2B, gstr2b([ROW]).replace(b'"b2b"', b'"impg"'), "not supported"),
        (ImportKind.GSTR_2B, excel_2b([], headings=["Something", "Else"]), "column headings"),
        (ImportKind.GSTR_2B, b"PK\x03\x04broken", "not a readable Excel"),
        (ImportKind.IMS_2A_VIEW, gstr2b([ROW]), "unknown IMS/2A layout"),
        (ImportKind.GSTR_1, _gstr1(cdnr=[{"ctin": NANDI}]), "not supported"),
        (ImportKind.SALES_REGISTER, b"a,b\n1,2\n", "columns must be exactly"),
        (ImportKind.SALES_REGISTER, _csv("S-1,2026-10-02,,33,18,1.00,,,"), "outside 2026-11"),
        (ImportKind.SALES_REGISTER, _csv("S-1,2026-11-02,,33,18,1.005,,,"), "rupees and paise"),
    ],
)
def test_rq07_a_file_that_cannot_be_read_exactly_is_rejected_whole(session, kind, data, why):
    c = business(session)
    with pytest.raises(ImportRejected, match=why):
        load(session, c, kind, data, DEC_14)
    session.rollback()
    for table in (ImportBatch, ReturnRecord, SalesRecord, AuditEvent):
        assert session.exec(select(table)).first() is None


def test_rq01_an_import_and_its_records_are_append_only(session):
    c = business(session)
    batch = load(session, c, ImportKind.GSTR_2B, gstr2b([ROW]), DEC_14)
    batch.original_filename = "renamed"
    with pytest.raises(ImmutableError):
        session.commit()
    session.rollback()
    session.delete(session.exec(select(ReturnRecord)).one())
    with pytest.raises(ImmutableError):
        session.commit()


@pytest.fixture
def api(engine):
    def override():
        with Session(engine) as s:
            yield s

    app.dependency_overrides[get_session] = override
    with Session(engine) as s:
        business(s)
        business(s, sample=False)
    yield TestClient(app, raise_server_exceptions=False)
    app.dependency_overrides.clear()


def _post(api, person="lakshmi", business_id="sri-murugan", data=None, kind="GSTR_2B"):
    return api.post(
        f"/api/businesses/{business_id}/imports",
        params={"kind": kind, "period": "2026-11"},
        files={"file": ("2b.json", data or gstr2b([ROW]), "application/json")},
        headers={"X-Person-Id": person} if person else {},
    )


def test_rq07_the_bookkeeper_imports_over_http(api):
    response = _post(api)
    assert response.status_code == 200, response.text
    body = response.json()
    assert body["by"] == "lakshmi" and body["badge"] == "SAMPLE" and body["recordCount"] == 1
    assert body["sha256"] == sha256(gstr2b([ROW])).hexdigest()


@pytest.mark.parametrize(
    ("kwargs", "status"),
    [
        ({"person": None}, 401),
        ({"person": "nobody"}, 401),
        ({"person": "ramesh"}, 403),  # the owner does not import
        ({"business_id": "real-co"}, 403),  # D2: demo sign-in is for sample businesses only
        ({"business_id": "missing"}, 404),
        ({"kind": "BANK_STATEMENT"}, 422),
        ({"data": b"not json"}, 422),
        ({"data": b" " * (5 * 1024 * 1024 + 1)}, 413),
    ],
)
def test_ns12_import_is_refused(api, engine, kwargs, status):
    assert _post(api, **kwargs).status_code == status
    with Session(engine) as s:
        assert s.exec(select(ImportBatch)).first() is None
