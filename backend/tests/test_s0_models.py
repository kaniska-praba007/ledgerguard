from datetime import UTC, datetime
from hashlib import sha256

import pytest
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm.exc import StaleDataError
from sqlmodel import Session, select

from app.db.models import (
    AuditEvent,
    Client,
    Document,
    Extraction,
    Gstr2bRecord,
    Gstr2bSnapshot,
    ImmutableError,
    Passport,
    User,
)


def _client(s: Session) -> Client:
    c = Client(name="Demo Traders (synthetic)")
    s.add(c)
    s.commit()
    return c


def _doc(s: Session, client_id: int, data: bytes = b"bill-1") -> Document:
    d = Document(
        client_id=client_id,
        sha256=sha256(data).hexdigest(),
        mime="image/jpeg",
        size=len(data),
        original_filename="bill.jpg",
        content=data,
    )
    s.add(d)
    s.commit()
    return d


def test_rq01_document_row_is_immutable(session):
    c = _client(session)
    d = _doc(session, c.id)
    d.original_filename = "other.jpg"
    with pytest.raises(ImmutableError):
        session.commit()
    session.rollback()
    session.delete(session.get(Document, d.id))
    with pytest.raises(ImmutableError):
        session.commit()


def test_rq01_stored_content_hash_matches_sha256(session):
    c = _client(session)
    d = _doc(session, c.id, b"\x00\x01original-bytes")
    session.expire_all()
    stored = session.get(Document, d.id)
    assert sha256(stored.content).hexdigest() == stored.sha256


def test_rq01_unique_client_sha256(session):
    c = _client(session)
    _doc(session, c.id)
    with pytest.raises(IntegrityError):
        _doc(session, c.id)


def test_rq01_document_over_5mb_rejected(session):
    c = _client(session)
    big = Document(
        client_id=c.id,
        sha256="a" * 64,
        mime="application/pdf",
        size=5_242_881,
        original_filename="big.pdf",
        content=b"x",
    )
    session.add(big)
    with pytest.raises(IntegrityError):
        session.commit()


def test_rq03_extractions_are_append_only(session):
    c = _client(session)
    d = _doc(session, c.id)
    x = Extraction(
        document_id=d.id,
        version=1,
        doc_type="INVOICE",
        fields={},
        model_name="m",
        prompt_version="p",
    )
    session.add(x)
    session.commit()
    x.doc_type = "NOT_INVOICE"
    with pytest.raises(ImmutableError):
        session.commit()
    session.rollback()
    session.add(
        Extraction(
            document_id=d.id,
            version=1,
            doc_type="INVOICE",
            fields={},
            model_name="m",
            prompt_version="p",
        )
    )
    with pytest.raises(IntegrityError):
        session.commit()


def test_rq09_passport_enums_reject_unknown_values(session):
    c = _client(session)
    session.add(Passport(ref="LG-0001", client_id=c.id, type="MADE_UP"))
    with pytest.raises(IntegrityError):
        session.commit()
    session.rollback()
    session.add(Passport(ref="LG-0002", client_id=c.id, type="TIMING", state="DONE"))
    with pytest.raises(IntegrityError):
        session.commit()


def test_rq09_passport_version_lock(engine):
    with Session(engine) as s1:
        c = _client(s1)
        p = Passport(ref="LG-0003", client_id=c.id, type="VALUE_MISMATCH")
        s1.add(p)
        s1.commit()
        pid = p.id
    with Session(engine) as a, Session(engine) as b:
        pa, pb = a.get(Passport, pid), b.get(Passport, pid)
        pa.state = "WAITING_OWNER"
        a.commit()
        pb.state = "WAITING_SUPPLIER"
        with pytest.raises(StaleDataError):
            b.commit()


def test_rq07_ims_action_enum(session):
    c = _client(session)
    snap = Gstr2bSnapshot(
        client_id=c.id, as_of=datetime.now(UTC), sha256="b" * 64, source_filename="f.json"
    )
    session.add(snap)
    session.commit()
    ok = Gstr2bRecord(
        snapshot_id=snap.id,
        supplier_gstin="X",
        invoice_no="1",
        invoice_no_normalised="1",
        invoice_date=datetime.now(UTC).date(),
        taxable="100.00",
    )
    session.add(ok)
    session.commit()
    assert session.exec(select(Gstr2bRecord)).one().ims_action == "none"
    session.add(
        Gstr2bRecord(
            snapshot_id=snap.id,
            supplier_gstin="X",
            invoice_no="2",
            invoice_no_normalised="2",
            invoice_date=datetime.now(UTC).date(),
            taxable="1.00",
            ims_action="maybe",
        )
    )
    with pytest.raises(IntegrityError):
        session.commit()


def test_rq11_user_role_enum(session):
    session.add(User(name="A", role="owner"))
    session.commit()
    session.add(User(name="B", role="superuser"))
    with pytest.raises(IntegrityError):
        session.commit()


def test_k6_audit_unique_chain_seq_and_append_only(session):
    ev = dict(
        chain_id="doc:1", event_type="document.uploaded", actor="user:1", payload={}, hash="h" * 64
    )
    session.add(AuditEvent(seq=1, **ev))
    session.commit()
    session.add(AuditEvent(seq=1, **ev))
    with pytest.raises(IntegrityError):
        session.commit()
    session.rollback()
    row = session.exec(select(AuditEvent)).one()
    row.actor = "tamper"
    with pytest.raises(ImmutableError):
        session.commit()
