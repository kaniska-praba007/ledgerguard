"""Audit hash chain (K6, NS-29). The encoding below is a CONTRACT: changing any detail makes
every already-written chain unverifiable. Golden vectors in tests/test_s0_audit_chain.py pin it.

Hashed event fields (exactly these, no others):
    chain_id, seq, client_id, event_type, actor_type, actor_id, payload, created_at

canonical_json: keys sorted, separators (",", ":"), ensure_ascii=False, encoded as UTF-8 when
hashed. Decimal -> plain string (no exponent). datetime -> UTC ISO 8601 with microseconds and a
"Z" suffix (naive datetimes are rejected). date -> "YYYY-MM-DD". float is rejected: money and
scores travel as Decimal or string so the chain is language-neutral.

hash = sha256_hex(prev_hash_or_empty_string + canonical_json(event)); prev_hash is "" at seq 1.
"""

import json
from collections.abc import Iterable
from dataclasses import dataclass
from datetime import UTC, date, datetime
from decimal import Decimal
from hashlib import sha256
from itertools import groupby
from typing import Any

from sqlmodel import Session, select

from app.db.enums import ActorType, AuditEventType
from app.db.models import AuditEvent

HASHED_FIELDS = (
    "chain_id", "seq", "client_id", "event_type", "actor_type", "actor_id", "payload", "created_at",
)  # fmt: skip


def doc_chain_id(document_id: int) -> str:
    return f"doc:{document_id}"


def _normalise(obj: Any) -> Any:
    if isinstance(obj, bool) or obj is None or isinstance(obj, int | str):
        return obj
    if isinstance(obj, float):
        raise TypeError("float is not allowed in audit events; use Decimal or str")
    if isinstance(obj, Decimal):
        return format(obj, "f")
    if isinstance(obj, datetime):
        if obj.tzinfo is None:
            raise ValueError("naive datetime is not allowed in audit events")
        return obj.astimezone(UTC).strftime("%Y-%m-%dT%H:%M:%S.%fZ")
    if isinstance(obj, date):
        return obj.isoformat()
    if isinstance(obj, dict):
        if not all(isinstance(k, str) for k in obj):
            raise TypeError("audit event object keys must be strings")
        return {k: _normalise(v) for k, v in obj.items()}
    if isinstance(obj, list | tuple):
        return [_normalise(v) for v in obj]
    raise TypeError(f"unsupported type in audit event: {type(obj).__name__}")


def canonical_json(obj: Any) -> str:
    return json.dumps(_normalise(obj), sort_keys=True, separators=(",", ":"), ensure_ascii=False)


def compute_hash(prev_hash: str, event: dict[str, Any]) -> str:
    """`event` must hold exactly HASHED_FIELDS."""
    if set(event) != set(HASHED_FIELDS):
        raise ValueError(f"event fields must be exactly {HASHED_FIELDS}")
    return sha256((prev_hash + canonical_json(event)).encode("utf-8")).hexdigest()


def event_fields(row: AuditEvent) -> dict[str, Any]:
    return {f: getattr(row, f) for f in HASHED_FIELDS}


def verify_chain(rows: Iterable[AuditEvent]) -> list[str]:
    """Recompute one chain (rows in seq order). Returns problems; empty means intact."""
    problems: list[str] = []
    prev = ""
    for expected_seq, row in enumerate(rows, start=1):
        if row.seq != expected_seq:
            problems.append(f"{row.chain_id}: expected seq {expected_seq}, found {row.seq}")
        if row.prev_hash != prev:
            problems.append(f"{row.chain_id}#{row.seq}: prev_hash does not match previous hash")
        if row.hash != compute_hash(row.prev_hash, event_fields(row)):
            problems.append(f"{row.chain_id}#{row.seq}: hash does not match content")
        prev = row.hash
    return problems


@dataclass(frozen=True)
class Break:
    """The first place a chain stops adding up."""

    chain_id: str
    event_id: int
    seq: int
    event_type: str
    # hash_mismatch: the event's content no longer gives its stored hash (it was edited).
    # previous_hash_mismatch: it does not point at the event before it (that one was re-hashed).
    # missing_event: the numbering skips (an event was removed).
    reason: str


def first_break(rows: Iterable[AuditEvent]) -> Break | None:
    """The first event of one chain (rows in seq order) that fails; None means intact. It cannot
    see events removed from the END of a chain: nothing later points at them."""
    prev = ""
    for expected_seq, row in enumerate(rows, start=1):
        reason = None
        if row.seq != expected_seq:
            reason = "missing_event"
        elif not _recomputes(row):
            reason = "hash_mismatch"
        elif row.prev_hash != prev:
            reason = "previous_hash_mismatch"
        if reason:
            return Break(row.chain_id, row.id, row.seq, row.event_type, reason)
        prev = row.hash
    return None


def _recomputes(row: AuditEvent) -> bool:
    try:
        return row.hash == compute_hash(row.prev_hash, event_fields(row))
    except (TypeError, ValueError):  # edited into something we would never have written
        return False


def chain_rows(session: Session, chain_id: str) -> list[AuditEvent]:
    stmt = select(AuditEvent).where(AuditEvent.chain_id == chain_id).order_by(AuditEvent.seq)
    return list(session.exec(stmt))


def verify_all(session: Session) -> tuple[int, int, list[Break]]:
    """Every chain: (chains, events, breaks), the earliest-written broken event first."""
    stmt = select(AuditEvent).order_by(AuditEvent.chain_id, AuditEvent.seq)
    chains = events = 0
    breaks = []
    for _, group in groupby(session.exec(stmt), key=lambda r: r.chain_id):
        rows = list(group)
        chains += 1
        events += len(rows)
        if found := first_break(rows):
            breaks.append(found)
    return chains, events, sorted(breaks, key=lambda b: b.event_id)


def _tail(session: Session, chain_id: str) -> AuditEvent | None:
    stmt = select(AuditEvent).where(AuditEvent.chain_id == chain_id).order_by(AuditEvent.seq.desc())
    return session.exec(stmt).first()


def append_event(
    session: Session,
    *,
    chain_id: str,
    client_id: int,
    event_type: str,
    actor_type: ActorType,
    actor_id: str,
    payload: dict[str, Any] | None = None,
    created_at: datetime | None = None,
) -> AuditEvent:
    """Add the next event of a chain to the session; the caller commits in the same transaction
    as the change it records. The payload is stored already normalised (Decimal/datetime/date as
    strings), so the stored row hashes to exactly the same value. The unique (chain_id, seq)
    constraint rejects a concurrent writer."""
    tail = _tail(session, chain_id)
    seq = 1 if tail is None else tail.seq + 1
    prev = "" if tail is None else tail.hash
    row = AuditEvent(
        chain_id=chain_id,
        seq=seq,
        client_id=client_id,
        event_type=str(event_type),
        actor_type=actor_type.value,
        actor_id=actor_id,
        payload=_normalise(payload or {}),  # canonical form: the stored row re-hashes
        prev_hash=prev,
        hash="",
        created_at=created_at or datetime.now(UTC),
    )
    row.hash = compute_hash(prev, event_fields(row))
    session.add(row)
    return row


def link_passport_chain(
    session: Session,
    *,
    passport_ref: str,
    client_id: int,
    document_id: int,
    actor_type: ActorType,
    actor_id: str,
    created_at: datetime | None = None,
) -> AuditEvent:
    """First event of a passport chain: records `links_chain: doc:<id>` and that chain's last hash,
    so lineage connects without rewriting the document chain's history."""
    doc_chain = doc_chain_id(document_id)
    doc_tail = _tail(session, doc_chain)
    return append_event(
        session,
        chain_id=passport_ref,
        client_id=client_id,
        event_type=AuditEventType.LINKS_CHAIN,
        actor_type=actor_type,
        actor_id=actor_id,
        payload={
            "links_chain": doc_chain,
            "linked_chain_last_hash": "" if doc_tail is None else doc_tail.hash,
            "linked_chain_last_seq": 0 if doc_tail is None else doc_tail.seq,
        },
        created_at=created_at,
    )
