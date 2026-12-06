"""K6 / NS-29 groundwork: the audit hash-chain encoding is a contract, pinned by golden vectors.

If a golden test fails, the encoding changed and every chain already written would stop
verifying. Fix the code, not the vector (unless a new chain version is introduced on purpose).
"""

from datetime import UTC, date, datetime, timedelta, timezone
from decimal import Decimal

import pytest
from sqlmodel import Session, select

from app.audit.chain import (
    HASHED_FIELDS,
    append_event,
    canonical_json,
    compute_hash,
    doc_chain_id,
    link_passport_chain,
    verify_chain,
)
from app.db.enums import ActorType, AuditEventType
from app.db.models import AuditEvent, Client

ABC_SHA256 = "ba7816bf8f01cfea414140de5dae2223b00361a396177a9cb410ff61f20015ad"
EVENT_1 = dict(
    chain_id="doc:1", seq=1, client_id=1, event_type="DOCUMENT_UPLOADED",
    actor_type="USER", actor_id="7",
    payload={"size": 3, "sha256": ABC_SHA256},
    created_at=datetime(2026, 12, 7, 9, 30, 15, 123456, tzinfo=UTC),
)  # fmt: skip
CANONICAL_1 = (
    '{"actor_id":"7","actor_type":"USER","chain_id":"doc:1","client_id":1,'
    '"created_at":"2026-12-07T09:30:15.123456Z","event_type":"DOCUMENT_UPLOADED",'
    '"payload":{"sha256":"ba7816bf8f01cfea414140de5dae2223b00361a396177a9cb410ff61f20015ad",'
    '"size":3},"seq":1}'
)
HASH_1 = "8330ae93b1ada91497d8ad1ee0045d53b57037612e74c22da1e847284d2465e6"

EVENT_2 = dict(
    chain_id="doc:1", seq=2, client_id=1, event_type="EXTRACTION_RECORDED",
    actor_type="AGENT", actor_id="document-agent",
    payload={
        "total": Decimal("18000.00"), "rate": Decimal("1E+1"), "supplier": "Müller ₹ & Sons",
        "invoice_date": date(2026, 11, 5), "lines": [{"n": 1, "ok": True, "note": None}],
    },
    created_at=datetime(2026, 12, 7, 15, 0, 0, tzinfo=timezone(timedelta(hours=5, minutes=30))),
)  # fmt: skip
CANONICAL_2 = (
    '{"actor_id":"document-agent","actor_type":"AGENT","chain_id":"doc:1","client_id":1,'
    '"created_at":"2026-12-07T09:30:00.000000Z","event_type":"EXTRACTION_RECORDED",'
    '"payload":{"invoice_date":"2026-11-05","lines":[{"n":1,"note":null,"ok":true}],'
    '"rate":"10","supplier":"Müller ₹ & Sons","total":"18000.00"},"seq":2}'
)
HASH_2 = "129a04b73945e19bfa687fff5073821dcf7b9b38ecab2e92b55b7a2bce76dd11"


def test_k6_golden_vector_event_1_prev_hash_empty_at_seq_1():
    assert canonical_json(EVENT_1) == CANONICAL_1
    assert compute_hash("", EVENT_1) == HASH_1


def test_k6_golden_vector_event_2_decimal_unicode_date_and_utc_conversion():
    assert canonical_json(EVENT_2) == CANONICAL_2
    assert compute_hash(HASH_1, EVENT_2) == HASH_2


def test_k6_hashed_fields_are_pinned():
    assert HASHED_FIELDS == (
        "chain_id", "seq", "client_id", "event_type", "actor_type", "actor_id", "payload",
        "created_at",
    )  # fmt: skip
    with pytest.raises(ValueError):
        compute_hash("", {**EVENT_1, "extra": 1})
    with pytest.raises(ValueError):
        compute_hash("", {k: v for k, v in EVENT_1.items() if k != "client_id"})


def test_k6_canonical_json_rejects_float_and_naive_datetime():
    with pytest.raises(TypeError):
        canonical_json({"amount": 1.5})
    with pytest.raises(ValueError):
        canonical_json({"at": datetime(2026, 12, 7, 9, 30)})
    with pytest.raises(TypeError):
        canonical_json({"s": {1, 2}})


def _client(s: Session) -> Client:
    c = Client(name="Demo Traders (synthetic)")
    s.add(c)
    s.commit()
    return c


def _append(s: Session, client_id: int, chain_id: str, n: int) -> None:
    for i in range(n):
        append_event(
            s, chain_id=chain_id, client_id=client_id, event_type=f"STEP_{i}",
            actor_type=ActorType.SYSTEM, actor_id="system",
            payload={"i": i, "amt": Decimal("1.10")},
        )  # fmt: skip
        s.commit()


def test_k6_append_event_chains_and_verifies_after_db_round_trip(session):
    c = _client(session)
    _append(session, c.id, "doc:1", 3)
    session.expire_all()
    rows = session.exec(
        select(AuditEvent).where(AuditEvent.chain_id == "doc:1").order_by(AuditEvent.seq)
    ).all()
    assert [r.seq for r in rows] == [1, 2, 3]
    assert rows[0].prev_hash == ""
    assert rows[1].prev_hash == rows[0].hash and rows[2].prev_hash == rows[1].hash
    assert verify_chain(rows) == []  # hash is reproducible from the stored row


def test_ns29_tampering_is_detected(session):
    c = _client(session)
    _append(session, c.id, "LG-0001", 3)
    rows = session.exec(select(AuditEvent).order_by(AuditEvent.seq)).all()
    session.expunge_all()  # work on detached copies; the stored rows are append-only
    rows[1].payload = {"i": 99}
    problems = verify_chain(rows)
    assert any("#2" in p and "hash does not match content" in p for p in problems)
    assert not any("#1" in p for p in problems)


def test_k6_passport_chain_starts_with_links_chain_to_document_chain(session):
    c = _client(session)
    _append(session, c.id, doc_chain_id(5), 2)
    doc_tail = session.exec(
        select(AuditEvent).where(AuditEvent.chain_id == "doc:5").order_by(AuditEvent.seq.desc())
    ).first()
    link = link_passport_chain(
        session, passport_ref="LG-0001", client_id=c.id, document_id=5,
        actor_type=ActorType.AGENT, actor_id="exception-agent",
    )  # fmt: skip
    session.commit()
    assert link.seq == 1 and link.prev_hash == ""
    assert link.event_type == AuditEventType.LINKS_CHAIN.value
    assert link.payload == {
        "links_chain": "doc:5",
        "linked_chain_last_hash": doc_tail.hash,
        "linked_chain_last_seq": 2,
    }
    assert verify_chain([link]) == []
    # the document chain was not rewritten
    assert doc_tail.seq == 2


def test_k6_link_with_empty_document_chain_records_empty_hash(session):
    c = _client(session)
    link = link_passport_chain(
        session, passport_ref="LG-0002", client_id=c.id, document_id=9,
        actor_type=ActorType.SYSTEM, actor_id="system",
    )  # fmt: skip
    assert link.payload["linked_chain_last_hash"] == ""
    assert link.payload["linked_chain_last_seq"] == 0
