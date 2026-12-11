"""Contract routes. Bodies are 501 stubs until the slice that implements them, so the OpenAPI
document (and `just types`) already shows the response shapes lane C builds against."""

from datetime import datetime, timedelta, timezone
from functools import cache
from typing import Annotated
from urllib.parse import quote

from fastapi import (
    APIRouter,
    BackgroundTasks,
    Depends,
    HTTPException,
    Request,
    Response,
    UploadFile,
)
from fastapi.responses import JSONResponse
from sqlmodel import Session, select

from app import processing
from app.agents.metering import paused_reason
from app.api.access import (
    SAMPLE_ONLY,
    PersonHeader,
    SessionDep,
    require_signed_in,
    sample_person,
    signed_client,
)
from app.api.models.decision_card import DecisionCardOut
from app.api.models.documents import (
    DocumentOut,
    ExtractionOut,
    UploadBatchResponse,
    UploadResponse,
)
from app.api.models.passports import ApprovalOut, LineageOut, PassportOut
from app.api.models.results import ProcessResponse, ResultsOut, RuleResultView
from app.audit.chain import doc_chain_id
from app.db.enums import AuditEventType, DocType, ProcessingStatus
from app.db.models import (
    AuditEvent,
    Client,
    DecisionCard,
    Document,
    Extraction,
    Passport,
    RuleResult,
)
from app.passports import bill_links, supplier_page
from app.pipeline import SUPPORTED_MIMES
from app.ratelimit import PROCESSING, UPLOADS, limiter
from app.reference import hsn_description
from app.rules.packs import PackRegistry, load_packs
from app.rules.service import to_out
from app.runtime.port import AgentRuntime
from app.storage import (
    MAX_UPLOAD_BYTES,
    FileTooLarge,
    PostgresByteaStorage,
    StoredObjectCorrupt,
)
from app.uploads import store_upload

router = APIRouter()
IST = timezone(timedelta(hours=5, minutes=30))


@cache
def _default_packs() -> PackRegistry:
    return load_packs()


def get_packs(request: Request) -> PackRegistry:
    return getattr(request.app.state, "packs", None) or _default_packs()


def get_runtime(request: Request) -> AgentRuntime:
    """The local runtime on live Gemini, built on first use from the environment. Tests override
    this dependency with a recorded client; CI never makes a live call."""
    runtime = getattr(request.app.state, "runtime", None)
    if runtime is None:
        from app.agents.config import ModelConfig, ModelNotConfigured
        from app.agents.document import DocumentAgent
        from app.agents.llm import GeminiClient
        from app.agents.metering import MeteredClient
        from app.runtime.local import LocalRuntime

        try:
            agent = DocumentAgent(MeteredClient(GeminiClient()), ModelConfig.from_env())
        except (ModelNotConfigured, RuntimeError) as exc:
            raise HTTPException(status_code=503, detail=f"model not configured: {exc}") from None
        runtime = request.app.state.runtime = LocalRuntime(agent)
    return runtime


PacksDep = Annotated[PackRegistry, Depends(get_packs)]
RuntimeDep = Annotated[AgentRuntime, Depends(get_runtime)]

INLINE_MIME_TYPES = {"image/jpeg", "image/png", "image/webp", "application/pdf"}


# Every route with `client_id` depends on this: sample businesses only, with the demo header.
SignedClient = Depends(signed_client)


def _get_doc(session: Session, client_id: int, document_id: int) -> Document:
    doc = session.get(Document, document_id)
    if doc is None or doc.client_id != client_id:  # other clients' documents look absent
        raise HTTPException(status_code=404, detail="document not found")
    return doc


def _doc_out(doc: Document) -> DocumentOut:
    return DocumentOut(
        id=doc.id, client_id=doc.client_id, sha256=doc.sha256, mime=doc.mime, size=doc.size,
        original_filename=doc.original_filename, channel=doc.channel, uploaded_at=doc.uploaded_at,
    )  # fmt: skip


def _stub(slice_: str) -> HTTPException:
    return HTTPException(status_code=501, detail=f"Contract only; implemented in {slice_}")


@router.post(
    "/documents",
    dependencies=[SignedClient],
    response_model=UploadBatchResponse,
    status_code=201,
    responses={429: {"description": "hourly upload limit reached"}},
    tags=["documents"],
)
def upload_documents(
    request: Request,
    files: list[UploadFile],
    client_id: int,
    session: SessionDep,
    packs: PacksDep,
) -> UploadBatchResponse:
    """Store originals (immutable, SHA-256). All-or-nothing: any file over 5 MB fails the batch
    with 413 and nothing is stored. Identical bytes for the same client return the existing
    document with `duplicate_of` set. Each new document gets a DOCUMENT_UPLOADED audit event in
    the same transaction. Every file counts towards the hourly upload limit (429). While no model
    may be called (kill switch or daily limit), a new bill is also marked as waiting to be read."""
    limiter.acquire(request, UPLOADS, client_id, cost=len(files))
    items: list[UploadResponse] = []
    try:
        for upload in files:
            name = upload.filename or "unnamed"
            data = upload.file.read(MAX_UPLOAD_BYTES + 1)
            if not data:
                raise HTTPException(status_code=400, detail=f"{name}: file is empty")
            try:
                doc, again = store_upload(
                    session,
                    client_id=client_id,
                    data=data,
                    filename=name,
                    mime=upload.content_type or "application/octet-stream",
                    received_on=datetime.now(IST).date(),
                )
            except FileTooLarge:
                raise HTTPException(
                    status_code=413, detail=f"{name}: larger than {MAX_UPLOAD_BYTES} bytes"
                ) from None
            items.append(
                UploadResponse(document=_doc_out(doc), duplicate_of=doc.id if again else None)
            )
        session.commit()
    except BaseException:
        session.rollback()
        raise
    if reason := paused_reason(session, packs):
        for item in items:
            if item.duplicate_of is None and item.document.mime in SUPPORTED_MIMES:
                processing.mark_waiting(session, session.get(Document, item.document.id), reason)
    return UploadBatchResponse(items=items)


@router.get(
    "/documents",
    dependencies=[SignedClient],
    response_model=list[DocumentOut],
    tags=["documents"],
)
def list_documents(client_id: int, session: SessionDep) -> list[DocumentOut]:
    rows = session.exec(
        select(Document).where(Document.client_id == client_id).order_by(Document.id)
    ).all()
    return [_doc_out(d) for d in rows]


@router.get(
    "/documents/{document_id}",
    dependencies=[SignedClient],
    response_model=DocumentOut,
    tags=["documents"],
)
def get_document(document_id: int, client_id: int, session: SessionDep) -> DocumentOut:
    return _doc_out(_get_doc(session, client_id, document_id))


@router.get(
    "/documents/{document_id}/file",
    dependencies=[SignedClient],
    response_class=Response,
    responses={200: {"content": {"application/octet-stream": {}}}},
    tags=["documents"],
)
def get_document_file(document_id: int, client_id: int, session: SessionDep) -> Response:
    """The original bytes, re-verified against the stored SHA-256 on every read."""
    return _original(session, _get_doc(session, client_id, document_id))


@router.get(
    "/bill-images/{token}",
    response_class=Response,
    responses={200: {"content": {"application/octet-stream": {}}}},
    tags=["documents"],
)
def get_bill_image(token: str, session: SessionDep) -> Response:
    """An uploaded bill's original by its signed, short-lived link (the snapshot's `imageUrl`).
    No sign-in header: the link is the permission."""
    try:
        doc = bill_links.read_token(session, token)
    except supplier_page.NotConfigured:
        raise HTTPException(status_code=503, detail="bill image links are not set up") from None
    except supplier_page.BadLink:
        raise HTTPException(status_code=404, detail="no such image") from None
    except bill_links.Expired:
        raise HTTPException(status_code=410, detail="this link has expired; reload") from None
    except supplier_page.Gone:
        raise HTTPException(status_code=410, detail="this demo copy has been retired") from None
    except supplier_page.NotSample:
        raise HTTPException(status_code=403, detail=SAMPLE_ONLY) from None
    response = _original(session, doc)
    response.headers["Cache-Control"] = "private, max-age=300"
    response.headers["Referrer-Policy"] = "no-referrer"
    return response


def _original(session: Session, doc: Document) -> Response:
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


def _extraction_out(ex: Extraction) -> ExtractionOut:
    return ExtractionOut(
        id=ex.id, document_id=ex.document_id, version=ex.version, doc_type=DocType(ex.doc_type),
        fields=ex.fields, model_name=ex.model_name, prompt_version=ex.prompt_version,
        decision_card_id=ex.decision_card_id, created_at=ex.created_at,
        hsn_descriptions=_hsn_descriptions(ex.fields) or None,
    )  # fmt: skip


def _hsn_descriptions(fields: dict) -> dict[str, str]:
    lines = (fields.get("line_items") or {}).get("value") or []
    codes = {str((line.get("hsn_code") or {}).get("value") or "").strip() for line in lines}
    return {c: text for c in sorted(codes) if c and (text := hsn_description(c))}


def _view(row: RuleResult) -> RuleResultView:
    out = to_out(row)
    return RuleResultView(
        **out.model_dump(),
        message=row.evidence_refs.get("message", ""),
        hedged=bool(row.evidence_refs.get("hedged", False)),
    )


def _extractions(session: Session, document_id: int) -> list[Extraction]:
    stmt = select(Extraction).where(Extraction.document_id == document_id)
    return list(session.exec(stmt.order_by(Extraction.version)))


@router.get(
    "/documents/{document_id}/extractions",
    dependencies=[SignedClient],
    response_model=list[ExtractionOut],
    tags=["documents"],
)
def list_extractions(document_id: int, client_id: int, session: SessionDep) -> list[ExtractionOut]:
    """Every extraction version of a document, oldest first. Versions are append-only."""
    _get_doc(session, client_id, document_id)
    return [_extraction_out(e) for e in _extractions(session, document_id)]


def _valid_doc_type(raw: object) -> DocType | None:
    return DocType(raw) if raw in {d.value for d in DocType} else None


@router.post(
    "/documents/{document_id}/process",
    dependencies=[SignedClient],
    response_model=ProcessResponse,
    status_code=202,
    responses={
        409: {"description": "already processing"},
        429: {"description": "hourly processing limit reached"},
    },
    tags=["documents"],
)
def process(
    request: Request,
    document_id: int,
    client_id: int,
    background: BackgroundTasks,
    session: SessionDep,
    runtime: RuntimeDep,
    packs: PacksDep,
) -> ProcessResponse:
    """Accept the document and process it in the background: classify, extract, run the rules,
    verify and store one Decision Card, all in one transaction. Poll `/results` for DONE or FAILED.
    Processing again adds a new extraction version; earlier ones are kept.

    With the kill switch on, or today's model limit reached, the answer is WAITING: the bill is
    kept and is read later."""
    doc = _get_doc(session, client_id, document_id)
    if doc.mime not in SUPPORTED_MIMES:
        raise HTTPException(status_code=415, detail=f"cannot process {doc.mime}")
    if reason := paused_reason(session, packs):
        processing.mark_waiting(session, doc, reason)
        return ProcessResponse(document_id=document_id, status=ProcessingStatus.WAITING)
    give_back = limiter.acquire(request, PROCESSING, client_id)
    try:
        seq = processing.start_processing(session, doc)
    except processing.AlreadyProcessing:
        give_back()  # no new run was started
        raise HTTPException(status_code=409, detail="document is already processing") from None
    background.add_task(
        processing.run_processing, session.get_bind(), document_id, seq, runtime, packs
    )
    return ProcessResponse(document_id=document_id, status=ProcessingStatus.PROCESSING)


@router.get(
    "/documents/{document_id}/results",
    dependencies=[SignedClient],
    response_model=ResultsOut,
    tags=["documents"],
)
def get_results(document_id: int, client_id: int, session: SessionDep) -> ResultsOut:
    """Status of the latest run, plus the latest extraction: fields with confidence, and each rule
    result with its pack id, version and status, its plain-language message, and `hedged` while
    the pack is UNVERIFIED. 404 until processing has been asked for."""
    _get_doc(session, client_id, document_id)
    # Status first: a DONE read here guarantees the rows read below are already committed.
    state = processing.processing_state(session, document_id)
    if state is None:
        raise HTTPException(status_code=404, detail="document has not been processed")
    run = {"status": state.status, "error": state.error}
    versions = _extractions(session, document_id)
    stmt = select(AuditEvent).where(
        AuditEvent.chain_id == doc_chain_id(document_id),
        AuditEvent.event_type == AuditEventType.DOCUMENT_CLASSIFIED,
    )
    classified = session.exec(stmt.order_by(AuditEvent.seq.desc())).first()
    if classified is None:  # first run still going, or it failed
        return ResultsOut(
            document_id=document_id, **run, doc_type=None, extraction_id=None,
            extraction_version=None, decision_id=None, processed_at=None, fields={},
            rule_results=[],
        )  # fmt: skip
    if not versions or versions[-1].decision_card_id != classified.payload["decision_id"]:
        # The latest run extracted nothing (not an invoice, or the agent abstained).
        return ResultsOut(
            document_id=document_id, **run,
            doc_type=_valid_doc_type(classified.payload.get("doc_type")),
            extraction_id=None, extraction_version=None,
            decision_id=classified.payload["decision_id"],
            processed_at=classified.created_at, fields={}, rule_results=[],
        )  # fmt: skip
    ex = versions[-1]
    rows = session.exec(
        select(RuleResult).where(RuleResult.extraction_id == ex.id).order_by(RuleResult.id)
    )
    return ResultsOut(
        document_id=document_id, **run, doc_type=DocType(ex.doc_type), extraction_id=ex.id,
        extraction_version=ex.version, decision_id=ex.decision_card_id,
        processed_at=ex.created_at, fields=ex.fields, rule_results=[_view(r) for r in rows],
    )  # fmt: skip


def _passport_gate(session: Session, ref: str, person_id: str | None) -> None:
    """The stubs are gated already, so implementing one cannot leave it open."""
    passport = session.exec(select(Passport).where(Passport.ref == ref)).first()
    if passport is None:
        require_signed_in(session, person_id)
    else:
        sample_person(session, session.get(Client, passport.client_id), person_id)


@router.get("/passports", response_model=list[PassportOut], tags=["passports"])
def list_passports(session: SessionDep, x_person_id: PersonHeader = None) -> list[PassportOut]:
    require_signed_in(session, x_person_id)
    raise _stub("S1")


@router.get("/passports/{ref}", response_model=PassportOut, tags=["passports"])
def get_passport(ref: str, session: SessionDep, x_person_id: PersonHeader = None) -> PassportOut:
    _passport_gate(session, ref, x_person_id)
    raise _stub("S1")


@router.get("/passports/{ref}/lineage", response_model=LineageOut, tags=["passports"])
def get_lineage(ref: str, session: SessionDep, x_person_id: PersonHeader = None) -> LineageOut:
    _passport_gate(session, ref, x_person_id)
    raise _stub("S1")


@router.get("/passports/{ref}/approvals", response_model=list[ApprovalOut], tags=["passports"])
def list_approvals(
    ref: str, session: SessionDep, x_person_id: PersonHeader = None
) -> list[ApprovalOut]:
    _passport_gate(session, ref, x_person_id)
    raise _stub("S3")


@router.get("/decision-cards/{decision_id}", response_model=DecisionCardOut, tags=["agents"])
def get_decision_card(
    decision_id: str, session: SessionDep, x_person_id: PersonHeader = None
) -> Response:
    """The card exactly as stored, so its hash can be recomputed from the answer. An approval is
    recorded beside the card, never written into it. Only a person of the card's business."""
    row = session.get(DecisionCard, decision_id)
    # the business is the one on the audit event written with the card
    stmt = select(AuditEvent.client_id).where(
        AuditEvent.payload["decision_id"].as_string() == decision_id
    )
    owner = session.get(Client, session.exec(stmt).first() or 0) if row else None
    if owner is None:
        raise HTTPException(status_code=404, detail="no such decision card")
    sample_person(session, owner, x_person_id)
    return JSONResponse(row.card)
