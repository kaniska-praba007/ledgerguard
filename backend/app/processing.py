"""Background processing of one document, and the state a client polls.

There is no status column: the state is the latest of four events on the `doc:<id>` audit chain.
PROCESSING_STARTED is committed before the 202 is sent. The pipeline then runs in its own session
and one transaction, as before, so a failure leaves no extraction, card or rule result behind,
only a PROCESSING_FAILED (or CARD_REJECTED) event.

A run that never reports back (restart, crash) reads as FAILED after
PROCESSING_TIMEOUT_SECONDS, so the document can be processed again.
"""

import logging
import os
from dataclasses import dataclass
from datetime import UTC, datetime, timedelta

from sqlalchemy import Engine
from sqlmodel import Session, select

from app.audit.chain import append_event, doc_chain_id
from app.db.enums import ActorType, AuditEventType, ProcessingStatus
from app.db.models import AuditEvent, Document
from app.pipeline import CardRejected, process_document
from app.rules.packs import PackRegistry
from app.runtime.port import AgentRuntime
from app.storage import StoredObjectCorrupt

log = logging.getLogger(__name__)

ACTOR = "api:documents"
DEFAULT_TIMEOUT_SECONDS = 600
STATE_EVENTS = (
    AuditEventType.PROCESSING_STARTED,
    AuditEventType.DECISION_CARD_WRITTEN,
    AuditEventType.CARD_REJECTED,
    AuditEventType.PROCESSING_FAILED,
)


class AlreadyProcessing(Exception):
    pass


@dataclass
class State:
    status: ProcessingStatus
    error: str | None = None


def _latest(session: Session, document_id: int, *types: AuditEventType) -> AuditEvent | None:
    stmt = select(AuditEvent).where(
        AuditEvent.chain_id == doc_chain_id(document_id), AuditEvent.event_type.in_(types)
    )
    return session.exec(stmt.order_by(AuditEvent.seq.desc())).first()


def _timeout() -> timedelta:
    seconds = os.environ.get("PROCESSING_TIMEOUT_SECONDS") or DEFAULT_TIMEOUT_SECONDS
    return timedelta(seconds=int(seconds))


def processing_state(session: Session, document_id: int) -> State | None:
    """None when processing was never asked for."""
    last = _latest(session, document_id, *STATE_EVENTS)
    if last is None:
        return None
    if last.event_type == AuditEventType.DECISION_CARD_WRITTEN:
        return State(ProcessingStatus.DONE)
    if last.event_type == AuditEventType.CARD_REJECTED:
        return State(
            ProcessingStatus.FAILED,
            f"the result was rejected by the verifier ({last.payload.get('failed_check')})",
        )
    if last.event_type == AuditEventType.PROCESSING_FAILED:
        return State(ProcessingStatus.FAILED, last.payload["error"])
    started = last.created_at
    if started.tzinfo is None:  # SQLite drops the zone; everything is written in UTC
        started = started.replace(tzinfo=UTC)
    if datetime.now(UTC) - started > _timeout():
        return State(ProcessingStatus.FAILED, "processing was interrupted; try again")
    return State(ProcessingStatus.PROCESSING)


def _lock(session: Session, document_id: int) -> None:
    """Row lock until commit (Postgres; SQLite ignores it). FOR NO KEY UPDATE, so inserts that
    reference the document are not blocked. The row itself is never changed."""
    stmt = select(Document.id).where(Document.id == document_id)
    session.exec(stmt.with_for_update(key_share=True)).one()


def start_processing(session: Session, document: Document) -> int:
    """Record PROCESSING_STARTED and commit. Returns its seq, which identifies this run."""
    document_id, client_id = document.id, document.client_id
    _lock(session, document_id)  # two requests at once: the second waits, then sees the first
    state = processing_state(session, document_id)
    if state is not None and state.status is ProcessingStatus.PROCESSING:
        session.rollback()
        raise AlreadyProcessing(document_id)
    event = append_event(
        session, chain_id=doc_chain_id(document_id), client_id=client_id,
        event_type=AuditEventType.PROCESSING_STARTED, actor_type=ActorType.SYSTEM,
        actor_id=ACTOR, payload={"document_id": document_id},
    )  # fmt: skip
    seq = event.seq
    session.commit()
    return seq


def _superseded(session: Session, document_id: int, seq: int) -> bool:
    return _latest(session, document_id, AuditEventType.PROCESSING_STARTED).seq != seq


def run_processing(
    bind: Engine,
    document_id: int,
    seq: int,
    runtime: AgentRuntime,
    packs: PackRegistry,
) -> None:
    """The background task. Never raises: every outcome ends up on the audit chain."""
    with Session(bind) as session:
        try:
            process_document(session, session.get(Document, document_id), runtime, packs)
            _lock(session, document_id)
            if _superseded(session, document_id, seq):  # timed out and was started again
                session.rollback()
                return
            session.commit()
        except CardRejected:
            return  # the pipeline already rolled back and recorded CARD_REJECTED
        except Exception as exc:
            log.exception("processing document %s failed", document_id)
            if isinstance(exc, StoredObjectCorrupt):
                error = "stored original fails its SHA-256 check"
            elif isinstance(exc, RuntimeError):
                error = "model call failed; try again"
            else:
                error = "processing failed; try again"
            session.rollback()
            _record_failure(session, document_id, seq, error, type(exc).__name__)


def _record_failure(session: Session, document_id: int, seq: int, error: str, kind: str) -> None:
    _lock(session, document_id)
    if _superseded(session, document_id, seq):
        session.rollback()
        return
    append_event(
        session, chain_id=doc_chain_id(document_id),
        client_id=session.get(Document, document_id).client_id,
        event_type=AuditEventType.PROCESSING_FAILED, actor_type=ActorType.SYSTEM, actor_id=ACTOR,
        payload={"document_id": document_id, "error": error, "error_type": kind},
    )  # fmt: skip
    session.commit()
