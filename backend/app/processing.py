"""Background processing of one document, and the state a client polls.

There is no status column: the state is the latest of five events on the `doc:<id>` audit chain.
PROCESSING_STARTED is committed before the 202 is sent. The pipeline then runs in its own session
and one transaction, as before, so a failure leaves no extraction, card or rule result behind,
only a PROCESSING_FAILED (or CARD_REJECTED) event.

Reading a bill calls a model, so it obeys the same kill switch and daily limits as the agents
(app/agents/metering.py). When no model may be called the document is WAITING: stored unchanged,
and read by a later `/process` call or the daily tick.

A run that never reports back (restart, crash) reads as FAILED after
PROCESSING_TIMEOUT_SECONDS, so the document can be processed again.
"""

import logging
import os
from dataclasses import dataclass
from datetime import UTC, datetime, timedelta

from sqlalchemy import Engine
from sqlmodel import Session, select

from app import logsafe
from app.agents.metering import ModelPaused, metered, paused_reason, record_reading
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
    AuditEventType.PROCESSING_WAITING,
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
    if last.event_type == AuditEventType.PROCESSING_WAITING:
        return State(ProcessingStatus.WAITING, f"waiting to be read: {last.payload['reason']}")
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


def mark_waiting(session: Session, document: Document, reason: str) -> None:
    """Say that this document will be read later. Commits. Writes nothing if it already is."""
    _lock(session, document.id)
    state = processing_state(session, document.id)
    if state is not None and state.status in (
        ProcessingStatus.WAITING,
        ProcessingStatus.PROCESSING,
    ):
        session.rollback()
        return
    _event_waiting(session, document.id, document.client_id, reason)
    session.commit()


def _event_waiting(session: Session, document_id: int, client_id: int, reason: str) -> None:
    append_event(
        session, chain_id=doc_chain_id(document_id), client_id=client_id,
        event_type=AuditEventType.PROCESSING_WAITING, actor_type=ActorType.SYSTEM,
        actor_id=ACTOR, payload={"document_id": document_id, "reason": reason},
    )  # fmt: skip


def waiting_documents(session: Session, packs: PackRegistry, limit: int = 20) -> list[int]:
    """Documents to read now: they were left waiting, and a model may be called again."""
    if paused_reason(session, packs):
        return []
    stmt = select(AuditEvent.chain_id).where(
        AuditEvent.event_type == AuditEventType.PROCESSING_WAITING
    )
    ids = sorted({int(chain.split(":", 1)[1]) for chain in session.exec(stmt)})
    return [i for i in ids if processing_state(session, i).status is ProcessingStatus.WAITING][
        :limit
    ]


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
        client_id = session.get(Document, document_id).client_id
    with metered(bind, packs) as meter:
        try:
            _run(bind, document_id, seq, runtime, packs)
        finally:  # the calls were made, whatever became of the result
            record_reading(bind, client_id, document_id, seq, meter)


def _run(
    bind: Engine, document_id: int, seq: int, runtime: AgentRuntime, packs: PackRegistry
) -> None:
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
        except ModelPaused as exc:  # the switch went on, or the limit was reached, mid-read
            session.rollback()
            _lock(session, document_id)
            if _superseded(session, document_id, seq):
                session.rollback()
                return
            client_id = session.get(Document, document_id).client_id
            _event_waiting(session, document_id, client_id, str(exc))
            session.commit()
        except Exception as exc:
            logsafe.failure(log, "processing document %s failed", document_id)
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
