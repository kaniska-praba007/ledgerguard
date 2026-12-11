"""Rule-result service (RQ-06, K2): run the six rules on one extraction, write one `rule_results`
row per outcome and ONE `RULE_EVALUATED` audit event, all in the caller's transaction (the caller
commits). Nothing here changes an extraction or a document: results are new rows.

Each row records the pack it relied on (K2): `pack_id`/`pack_version` are the first pack the rule
used, `pack_status` is the weakest status among all of them (any UNVERIFIED makes the row
UNVERIFIED, NS-30), `valid_date` is the invoice date (or the evaluation date if there is none,
flagged in `evidence_refs`), `learned_at` the latest `released_at` of the packs used. The full
list of packs is in `evidence_refs["pack_refs"]`, the readable text in `evidence_refs["message"]`.
"""

from datetime import UTC, date, datetime
from typing import Any

from sqlmodel import Session, select

from app.api.models.common import PackRef
from app.api.models.rules import RuleResultOut
from app.audit.chain import append_event, doc_chain_id
from app.db.enums import ActorType, AuditEventType, PackStatus, RuleStatus
from app.db.models import Document, Extraction, RuleResult
from app.passports import practice
from app.rules.arithmetic import check_lines, check_total
from app.rules.base import RuleContext, RuleOutcome
from app.rules.duplicate import KEY_FIELDS, check_duplicate
from app.rules.gstin import check_gstin
from app.rules.missing_field import check_missing_fields
from app.rules.packs import PackRegistry
from app.rules.tax_rate import check_tax_rate
from app.rules.tax_type import check_tax_type


class ExtractionNotFound(Exception):
    pass


def _others(session: Session, client_id: int, document_id: int) -> list[dict[str, Any]]:
    """Latest extraction of every other document of the client, reduced to the duplicate keys.
    A practice upload is checked against everything; a bill of the books never sees one."""
    stmt = (
        select(Extraction)
        .join(Document, Document.id == Extraction.document_id)
        .where(Document.client_id == client_id, Extraction.document_id != document_id)
        .order_by(Extraction.document_id, Extraction.version)
    )
    if not practice.is_practice(session, session.get(Document, document_id)):
        stmt = stmt.where(practice.counted(session, client_id))
    latest: dict[int, Extraction] = {}
    for ex in session.exec(stmt):
        latest[ex.document_id] = ex  # ascending version: the last one wins
    out = []
    for doc_id, ex in latest.items():
        row: dict[str, Any] = {"document_id": doc_id}
        for name in KEY_FIELDS:
            entry = ex.fields.get(name)
            row[name] = entry.get("value") if isinstance(entry, dict) else None
        out.append(row)
    return out


def run_rules(ctx: RuleContext, others: list[dict[str, Any]]) -> list[RuleOutcome]:
    """The six rules, in a fixed order. Pure: no database."""
    outcomes = [
        *check_gstin(ctx),
        check_total(ctx),
        *check_lines(ctx),
        check_tax_type(ctx),
        check_tax_rate(ctx),
    ]
    outcomes.append(check_duplicate(ctx, others))
    missing = check_missing_fields(ctx)
    if missing is not None:
        outcomes.append(missing)
    return outcomes


def _row(extraction_id: int, o: RuleOutcome, valid: date, evaluated_at: datetime) -> RuleResult:
    first = o.packs[0]
    return RuleResult(
        extraction_id=extraction_id,
        rule_id=o.rule_id,
        status=o.status.value,
        expected=o.expected,
        actual=o.actual,
        evidence_refs={
            **o.evidence_refs,
            "message": o.message,
            "hedged": o.hedged,
            "pack_refs": [
                {
                    "id": p.pack,
                    "version": p.version,
                    "status": p.status,
                    "learned_at": p.learned_at.isoformat(),
                }
                for p in o.packs
            ],
        },
        pack_id=first.pack,
        pack_version=first.version,
        pack_status=o.pack_status,
        valid_date=valid,
        learned_at=max(p.learned_at for p in o.packs),
        evaluated_at=evaluated_at,
    )


def evaluate_extraction(
    session: Session,
    extraction_id: int,
    packs: PackRegistry,
    *,
    evaluated_on: date | None = None,
    actor_type: ActorType = ActorType.SYSTEM,
    actor_id: str = "rule-service",
) -> list[RuleResult]:
    extraction = session.get(Extraction, extraction_id)
    if extraction is None:
        raise ExtractionNotFound(extraction_id)
    document = session.get(Document, extraction.document_id)
    now = datetime.now(UTC)
    on = evaluated_on or now.date()
    ctx = RuleContext(extraction.fields, extraction.doc_type, packs, on)
    outcomes = run_rules(ctx, _others(session, document.client_id, document.id))

    valid = ctx.valid_date or on
    rows = [_row(extraction_id, o, valid, now) for o in outcomes]
    session.add_all(rows)
    session.flush()  # ids for the audit payload
    append_event(
        session,
        chain_id=doc_chain_id(document.id),
        client_id=document.client_id,
        event_type=AuditEventType.RULE_EVALUATED,
        actor_type=actor_type,
        actor_id=actor_id,
        payload={
            "extraction_id": extraction_id,
            "extraction_version": extraction.version,
            "evaluated_on": on,
            "valid_date": valid,
            "results": [
                {
                    "rule_result_id": r.id,
                    "rule_id": r.rule_id,
                    "status": r.status,
                    "pack_id": r.pack_id,
                    "pack_version": r.pack_version,
                    "pack_status": r.pack_status,
                }
                for r in rows
            ],
        },
        created_at=now,
    )
    return rows


def to_out(row: RuleResult) -> RuleResultOut:
    return RuleResultOut(
        id=row.id,
        rule_id=row.rule_id,
        status=RuleStatus(row.status),
        expected=row.expected,
        actual=row.actual,
        evidence_refs=row.evidence_refs,
        pack_ref=PackRef(
            id=row.pack_id, version=row.pack_version, status=PackStatus(row.pack_status)
        ),
        valid_date=row.valid_date,
        learned_at=row.learned_at,
        evaluated_at=row.evaluated_at,
    )
