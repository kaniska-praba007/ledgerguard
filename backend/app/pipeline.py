"""Document pipeline (S1): classify, extract, six rules, one verified Decision Card, audit events.

Everything for one document happens in the caller's transaction. Nothing is stored until the card
has passed the verifier, which this module runs itself against freshly recomputed rule outcomes
(it does not trust the runtime's own flags). A rejected card changes no state: the transaction is
rolled back and only a `CARD_REJECTED` event is kept (NS-32). Originals are never touched; the
bytes are re-read through the storage adapter, which re-checks the SHA-256.
"""

from dataclasses import dataclass
from datetime import UTC, date, datetime
from typing import Any

from sqlmodel import Session, select

from app.agents.card import hash_ok
from app.agents.document import BANNED
from app.agents.verifier import VerifyContext, verify_card
from app.audit.chain import append_event, doc_chain_id
from app.db.enums import ActorType, AuditEventType
from app.db.models import AuditEvent, DecisionCard, Document, Extraction, RuleResult
from app.rules.base import RuleContext
from app.rules.packs import PackRegistry
from app.rules.service import _others as other_documents
from app.rules.service import evaluate_extraction, run_rules
from app.runtime.port import AgentRuntime, DocumentRequest, DocumentRun
from app.storage import PostgresByteaStorage

ACTOR = "agent:document"
SUPPORTED_MIMES = {
    "image/jpeg",
    "image/png",
    "image/webp",
    "application/pdf",
    "text/plain",
    "text/csv",
}


class UnsupportedDocument(Exception):
    pass


class CardRejected(Exception):
    def __init__(self, decision_id: str, failed: str | None, problems: list[str]) -> None:
        super().__init__(f"Decision Card {decision_id} rejected: {failed}")
        self.decision_id, self.failed, self.problems = decision_id, failed, problems


@dataclass
class Processed:
    document: Document
    run: DocumentRun
    extraction: Extraction | None
    rule_results: list[RuleResult]


def _prev_card_hash(session: Session, document_id: int) -> str | None:
    stmt = (
        select(AuditEvent)
        .where(
            AuditEvent.chain_id == doc_chain_id(document_id),
            AuditEvent.event_type == AuditEventType.DECISION_CARD_WRITTEN,
        )
        .order_by(AuditEvent.seq.desc())
    )
    last = session.exec(stmt).first()
    return last.payload["card_hash"] if last else None


def _verify(run: DocumentRun, req: DocumentRequest) -> tuple[Any, list]:
    fields = run.extraction.fields if run.extraction else {}
    doc_type = run.extraction.doc_type if run.extraction else None
    outcomes = (
        run_rules(RuleContext(fields, doc_type, req.packs, req.evaluated_on), req.others)
        if run.extraction
        else []
    )
    banned = req.packs.resolve(BANNED, req.evaluated_on, evaluated_on=req.evaluated_on)
    ctx = VerifyContext(req.document_id, fields, outcomes, banned.value["phrases"], doc_type)
    report = verify_card(run.card, ctx)
    if report.ok and run.card["verifier"] != report.flags:
        report.problems.append("the card's verifier flags do not match a fresh verification")
    if not hash_ok(run.card, expected_prev_hash=req.prev_card_hash or ""):
        report.problems.append("the card hash does not recompute or does not chain onto prev_hash")
    return report, outcomes


def process_document(
    session: Session,
    document: Document,
    runtime: AgentRuntime,
    packs: PackRegistry,
    *,
    evaluated_on: date | None = None,
) -> Processed:
    """Caller commits on success. On rejection the session is rolled back before raising."""
    if document.mime not in SUPPORTED_MIMES:
        raise UnsupportedDocument(document.mime)
    on = evaluated_on or datetime.now(UTC).date()
    content = PostgresByteaStorage(session).get(document.storage_key)  # re-verifies the SHA-256
    req = DocumentRequest(
        document_id=document.id, client_id=document.client_id, sha256=document.sha256,
        mime=document.mime, content=content, packs=packs, evaluated_on=on,
        others=other_documents(session, document.client_id, document.id),
        prev_card_hash=_prev_card_hash(session, document.id),
    )  # fmt: skip
    run = runtime.run_document(req)
    card = run.card
    report, outcomes = _verify(run, req)
    chain, client_id = doc_chain_id(document.id), document.client_id
    if not report.ok or report.problems:
        session.rollback()  # no state change (NS-32)
        append_event(
            session, chain_id=chain, client_id=client_id,
            event_type=AuditEventType.CARD_REJECTED, actor_type=ActorType.AGENT, actor_id=ACTOR,
            payload={
                "decision_id": card.get("decision_id"),
                "failed_check": report.failed,
                "problems": report.problems,
                "card_hash": card.get("hash"),
            },
        )  # fmt: skip
        session.commit()
        raise CardRejected(str(card.get("decision_id")), report.failed, report.problems)

    cls = run.classification
    append_event(
        session, chain_id=chain, client_id=client_id,
        event_type=AuditEventType.DOCUMENT_CLASSIFIED, actor_type=ActorType.AGENT, actor_id=ACTOR,
        payload={
            "document_id": document.id,
            "doc_type": cls.get("doc_type"),
            "confidence": cls.get("confidence"),
            "model": card["model"]["name"],
            "decision_id": card["decision_id"],
        },
    )  # fmt: skip
    session.add(
        DecisionCard(
            decision_id=card["decision_id"], passport_id=None, agent=card["agent"],
            card=card, verifier_ok=True,
        )
    )  # fmt: skip
    session.flush()  # the card row must exist before an extraction points at it
    extraction, rows = None, []
    if run.extraction is not None:
        version = 1 + max(
            (e.version for e in session.exec(
                select(Extraction).where(Extraction.document_id == document.id)
            )),
            default=0,
        )  # fmt: skip
        d = run.extraction
        extraction = Extraction(
            document_id=document.id, version=version, doc_type=d.doc_type, fields=d.fields,
            model_name=d.model_name, prompt_version=d.prompt_version,
            decision_card_id=card["decision_id"],
        )  # fmt: skip
        session.add(extraction)
        session.flush()
        uncertain = sorted(
            n for n, e in d.fields.items() if isinstance(e, dict) and e.get("uncertain")
        )
        append_event(
            session, chain_id=chain, client_id=client_id,
            event_type=AuditEventType.EXTRACTION_CREATED, actor_type=ActorType.AGENT,
            actor_id=ACTOR,
            payload={
                "extraction_id": extraction.id, "version": version, "doc_type": d.doc_type,
                "model": d.model_name, "prompt_version": d.prompt_version,
                "decision_id": card["decision_id"],
                "escalated_paths": cls.get("escalated_paths", []),
                "uncertain_fields": uncertain,
                "raw_outputs": dict(run.raw_outputs),  # sha256 -> raw model text (replay)
            },
        )  # fmt: skip
        rows = evaluate_extraction(
            session, extraction.id, packs, evaluated_on=on, actor_type=ActorType.AGENT,
            actor_id=ACTOR,
        )  # fmt: skip
        stored = [(r.rule_id, r.status) for r in rows]
        if stored != [(o.rule_id, o.status.value) for o in outcomes]:
            session.rollback()  # rules are deterministic: a difference is a bug, never ship it
            raise RuntimeError("rule results differ from the outcomes the card was verified on")
    append_event(
        session, chain_id=chain, client_id=client_id,
        event_type=AuditEventType.DECISION_CARD_WRITTEN, actor_type=ActorType.AGENT,
        actor_id=ACTOR,
        payload={
            "decision_id": card["decision_id"], "card_hash": card["hash"],
            "prev_hash": card["prev_hash"], "agent": card["agent"],
            "proposed_action": card["proposed_action"]["type"],
            "confidence": card["confidence"], "verifier": card["verifier"],
            "raw_output_ref": card["model"].get("raw_output_ref"),
            "raw_outputs": dict(run.raw_outputs) if extraction is None else {},
        },
    )  # fmt: skip
    return Processed(document, run, extraction, rows)
