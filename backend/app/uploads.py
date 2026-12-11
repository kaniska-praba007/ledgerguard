"""Storing an uploaded original, whichever way it arrived: the web upload and the chat channels
both end here (non-negotiable 3: kept unchanged, with its SHA-256)."""

from datetime import date

from sqlmodel import Session, select

from app.audit.chain import append_event, doc_chain_id
from app.db.enums import ActorType, AuditEventType
from app.db.models import Document
from app.storage import PostgresByteaStorage


def _find_by_hash(session: Session, client_id: int, sha256: str) -> Document | None:
    stmt = select(Document).where(Document.client_id == client_id, Document.sha256 == sha256)
    return session.exec(stmt).first()


def store_upload(
    session: Session,
    *,
    client_id: int,
    data: bytes,
    filename: str,
    mime: str,
    received_on: date,
    channel: str = "web",
    uploaded_by: int | None = None,
    actor_type: ActorType = ActorType.SYSTEM,
    actor_id: str = "api:documents",
) -> tuple[Document, bool]:
    """The stored document, and True if these exact bytes were already there. Adds the audit
    event; the caller commits. Raises FileTooLarge."""
    blob = PostgresByteaStorage(session).put(data)
    existing = _find_by_hash(session, client_id, blob.sha256)
    if existing is not None:
        append_event(
            session,
            chain_id=doc_chain_id(existing.id),
            client_id=client_id,
            event_type=AuditEventType.DOCUMENT_DUPLICATE_RECEIVED,
            actor_type=actor_type,
            actor_id=actor_id,
            payload={
                "document_id": existing.id,
                "sha256": blob.sha256,
                "size": blob.size,
                "mime": mime,
                "original_filename": filename,  # the name on this repeat upload
                "channel": existing.channel,
            },
        )
        return existing, True
    doc = Document(
        client_id=client_id,
        sha256=blob.sha256,
        mime=mime,
        size=blob.size,
        original_filename=filename,
        storage_backend=blob.backend,
        storage_key=blob.key,
        content=blob.content,
        channel=channel,
        uploaded_by=uploaded_by,
        received_on=received_on,
    )
    session.add(doc)
    session.flush()  # need the id for the chain
    append_event(
        session,
        chain_id=doc_chain_id(doc.id),
        client_id=client_id,
        event_type=AuditEventType.DOCUMENT_UPLOADED,
        actor_type=actor_type,
        actor_id=actor_id,
        payload={
            "document_id": doc.id,
            "sha256": doc.sha256,
            "size": doc.size,
            "mime": doc.mime,
            "original_filename": doc.original_filename,
            "channel": doc.channel,
        },
    )
    return doc, False
