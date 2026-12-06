"""Contract routes. Bodies are 501 stubs until the slice that implements them, so the OpenAPI
document (and `just types`) already shows the response shapes lane C builds against."""

from typing import Annotated
from urllib.parse import quote

from fastapi import APIRouter, Depends, HTTPException, Response, UploadFile
from sqlmodel import Session, select

from app.api.models.decision_card import DecisionCardOut
from app.api.models.documents import (
    DocumentOut,
    ExtractionOut,
    UploadBatchResponse,
    UploadResponse,
)
from app.api.models.passports import ApprovalOut, LineageOut, PassportOut
from app.audit.chain import append_event, doc_chain_id
from app.db.enums import ActorType, AuditEventType
from app.db.models import Client, Document
from app.db.session import get_session
from app.storage import (
    MAX_UPLOAD_BYTES,
    FileTooLarge,
    PostgresByteaStorage,
    StoredObjectCorrupt,
)

router = APIRouter()
SessionDep = Annotated[Session, Depends(get_session)]

INLINE_MIME_TYPES = {"image/jpeg", "image/png", "image/webp", "application/pdf"}


def _require_client(session: Session, client_id: int) -> None:
    if session.get(Client, client_id) is None:
        raise HTTPException(status_code=404, detail="client not found")


def _get_doc(session: Session, client_id: int, document_id: int) -> Document:
    doc = session.get(Document, document_id)
    if doc is None or doc.client_id != client_id:  # other clients' documents look absent
        raise HTTPException(status_code=404, detail="document not found")
    return doc


def _find_by_hash(session: Session, client_id: int, sha256: str) -> Document | None:
    stmt = select(Document).where(Document.client_id == client_id, Document.sha256 == sha256)
    return session.exec(stmt).first()


def _doc_out(doc: Document) -> DocumentOut:
    return DocumentOut(
        id=doc.id, client_id=doc.client_id, sha256=doc.sha256, mime=doc.mime, size=doc.size,
        original_filename=doc.original_filename, channel=doc.channel, uploaded_at=doc.uploaded_at,
    )  # fmt: skip


def _stub(slice_: str) -> HTTPException:
    return HTTPException(status_code=501, detail=f"Contract only; implemented in {slice_}")


@router.post("/documents", response_model=UploadBatchResponse, status_code=201, tags=["documents"])
def upload_documents(
    files: list[UploadFile],
    client_id: int,
    session: SessionDep,
) -> UploadBatchResponse:
    """Store originals (immutable, SHA-256). All-or-nothing: any file over 5 MB fails the batch
    with 413 and nothing is stored. Identical bytes for the same client return the existing
    document with `duplicate_of` set. Each new document gets a DOCUMENT_UPLOADED audit event in
    the same transaction."""
    _require_client(session, client_id)
    storage = PostgresByteaStorage(session)
    items: list[UploadResponse] = []
    try:
        for upload in files:
            name = upload.filename or "unnamed"
            data = upload.file.read(MAX_UPLOAD_BYTES + 1)
            if not data:
                raise HTTPException(status_code=400, detail=f"{name}: file is empty")
            try:
                blob = storage.put(data)
            except FileTooLarge:
                raise HTTPException(
                    status_code=413, detail=f"{name}: larger than {MAX_UPLOAD_BYTES} bytes"
                ) from None
            existing = _find_by_hash(session, client_id, blob.sha256)
            if existing is not None:
                append_event(
                    session,
                    chain_id=doc_chain_id(existing.id),
                    client_id=client_id,
                    event_type=AuditEventType.DOCUMENT_DUPLICATE_RECEIVED,
                    actor_type=ActorType.SYSTEM,
                    actor_id="api:documents",
                    payload={
                        "document_id": existing.id,
                        "sha256": blob.sha256,
                        "size": blob.size,
                        "mime": upload.content_type or "application/octet-stream",
                        "original_filename": name,  # the name on this repeat upload
                        "channel": existing.channel,
                    },
                )
                items.append(UploadResponse(document=_doc_out(existing), duplicate_of=existing.id))
                continue
            doc = Document(
                client_id=client_id,
                sha256=blob.sha256,
                mime=upload.content_type or "application/octet-stream",
                size=blob.size,
                original_filename=name,
                storage_backend=blob.backend,
                storage_key=blob.key,
                content=blob.content,
            )
            session.add(doc)
            session.flush()  # need the id for the chain
            append_event(
                session,
                chain_id=doc_chain_id(doc.id),
                client_id=client_id,
                event_type=AuditEventType.DOCUMENT_UPLOADED,
                actor_type=ActorType.SYSTEM,
                actor_id="api:documents",
                payload={
                    "document_id": doc.id,
                    "sha256": doc.sha256,
                    "size": doc.size,
                    "mime": doc.mime,
                    "original_filename": doc.original_filename,
                    "channel": doc.channel,
                },
            )
            items.append(UploadResponse(document=_doc_out(doc)))
        session.commit()
    except BaseException:
        session.rollback()
        raise
    return UploadBatchResponse(items=items)


@router.get("/documents", response_model=list[DocumentOut], tags=["documents"])
def list_documents(client_id: int, session: SessionDep) -> list[DocumentOut]:
    _require_client(session, client_id)
    rows = session.exec(
        select(Document).where(Document.client_id == client_id).order_by(Document.id)
    ).all()
    return [_doc_out(d) for d in rows]


@router.get("/documents/{document_id}", response_model=DocumentOut, tags=["documents"])
def get_document(document_id: int, client_id: int, session: SessionDep) -> DocumentOut:
    return _doc_out(_get_doc(session, client_id, document_id))


@router.get(
    "/documents/{document_id}/file",
    response_class=Response,
    responses={200: {"content": {"application/octet-stream": {}}}},
    tags=["documents"],
)
def get_document_file(document_id: int, client_id: int, session: SessionDep) -> Response:
    """The original bytes, re-verified against the stored SHA-256 on every read."""
    doc = _get_doc(session, client_id, document_id)
    try:
        data = PostgresByteaStorage(session).get(doc.storage_key)
    except StoredObjectCorrupt:
        raise HTTPException(
            status_code=500, detail="stored original fails its SHA-256 check"
        ) from None
    inline = doc.mime in INLINE_MIME_TYPES  # anything else downloads, never renders
    disposition = "inline" if inline else "attachment"
    return Response(
        content=data,
        media_type=doc.mime if inline else "application/octet-stream",
        headers={
            "Content-Disposition": (
                f"{disposition}; filename*=UTF-8''{quote(doc.original_filename)}"
            ),
            "X-Content-Type-Options": "nosniff",
            "X-Document-SHA256": doc.sha256,
        },
    )


@router.get(
    "/documents/{document_id}/extractions", response_model=list[ExtractionOut], tags=["documents"]
)
def list_extractions(document_id: int) -> list[ExtractionOut]:
    raise _stub("S1")


@router.get("/passports", response_model=list[PassportOut], tags=["passports"])
def list_passports() -> list[PassportOut]:
    raise _stub("S1")


@router.get("/passports/{ref}", response_model=PassportOut, tags=["passports"])
def get_passport(ref: str) -> PassportOut:
    raise _stub("S1")


@router.get("/passports/{ref}/lineage", response_model=LineageOut, tags=["passports"])
def get_lineage(ref: str) -> LineageOut:
    raise _stub("S1")


@router.get("/passports/{ref}/approvals", response_model=list[ApprovalOut], tags=["passports"])
def list_approvals(ref: str) -> list[ApprovalOut]:
    raise _stub("S3")


@router.get("/decision-cards/{decision_id}", response_model=DecisionCardOut, tags=["agents"])
def get_decision_card(decision_id: str) -> DecisionCardOut:
    raise _stub("S1")
