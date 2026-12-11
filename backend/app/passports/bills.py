"""Reads shared by reconcile and the month's figures: the bills, the government list that counts
for each return period, and the stored rule results that keep a bill out of a figure."""

from dataclasses import dataclass
from datetime import date
from typing import Any

from sqlmodel import Session, select

from app.db.enums import DocType, ImportKind, RuleStatus
from app.db.models import Document, Extraction, ImportBatch, RuleResult
from app.passports import practice
from app.rules.base import RuleContext, money_of
from app.rules.duplicate import KEY_FIELDS
from app.rules.gstin import CHECKSUM_RULE, FORMAT_RULE
from app.rules.matching import AMOUNTS, Entry
from app.rules.packs import PackRegistry
from app.rules.tax_rate import AMOUNT_DIFFERS_FROM_PACK, RATE_DIFFERS
from app.rules.tax_rate import RULE as TAX_RATE

# extraction field behind each compared amount
BILL_AMOUNTS = dict(
    zip(AMOUNTS, ("taxable_value", "igst_amount", "cgst_amount", "sgst_amount"), strict=True)
)
GSTIN_FAILED_REASON = "the supplier GSTIN printed on the bill fails its check"


@dataclass(frozen=True)
class InvoiceBill:
    entry: Entry
    extraction: Extraction
    document: Document


def invoice_bills(
    session: Session, client_id: int, as_of: date, packs: PackRegistry, evaluated_on: date
) -> tuple[list[InvoiceBill], dict[int, str]]:
    """Latest extraction of every invoice the business had by `as_of` (its received date, or the
    invoice date if it has none), and why any other invoice cannot be read:
    document id -> reason."""
    stmt = (
        select(Extraction, Document)
        .join(Document, Document.id == Extraction.document_id)
        .where(Document.client_id == client_id, practice.counted(session, client_id))
        .order_by(Extraction.document_id, Extraction.version)
    )
    latest = {ex.document_id: (ex, doc) for ex, doc in session.exec(stmt)}
    bills: list[InvoiceBill] = []
    skipped: dict[int, str] = {}
    for document_id, (ex, doc) in latest.items():
        if ex.doc_type != DocType.INVOICE:
            continue
        ctx = RuleContext(ex.fields, ex.doc_type, packs, evaluated_on)
        gstin, number = ctx.text("supplier_gstin"), ctx.text("invoice_number")
        day = ctx.valid_date
        had_by = doc.received_on or day
        if had_by is not None and had_by > as_of:
            continue
        if not (gstin and number and day):
            skipped[document_id] = "supplier GSTIN, invoice number or date is missing"
            continue
        if ctx.low_confidence(KEY_FIELDS):
            skipped[document_id] = "supplier GSTIN, invoice number or date is uncertain"
            continue
        amounts = {name: money_of(ex.fields.get(f)) for name, f in BILL_AMOUNTS.items()}
        entry = Entry(document_id, gstin.upper(), number, day, amounts)
        bills.append(InvoiceBill(entry, ex, doc))
    return bills, skipped


def _newest_result(session: Session, extraction_id: int, rule_id: str) -> RuleResult | None:
    stmt = (
        select(RuleResult)
        .where(RuleResult.extraction_id == extraction_id, RuleResult.rule_id == rule_id)
        .order_by(RuleResult.id.desc())
    )
    return session.exec(stmt).first()


def gstin_check_failed(session: Session, extraction_id: int) -> bool:
    return any(
        (r := _newest_result(session, extraction_id, rule)) is not None
        and r.status == RuleStatus.FAIL
        for rule in (FORMAT_RULE, CHECKSUM_RULE)
    )


def rate_failure(session: Session, extraction_id: int) -> tuple[RuleResult, list[dict]] | None:
    """The newest TAX_RATE result and its lines, if it failed on the rate itself. A bill whose own
    arithmetic is off is not a rate question."""
    result = _newest_result(session, extraction_id, TAX_RATE)
    if result is None or result.status != RuleStatus.FAIL:
        return None
    evidence: dict[str, Any] = result.evidence_refs
    lines = evidence.get("lines") or [evidence]
    about_rate = [
        line
        for line in lines
        if any(
            f["kind"] in (RATE_DIFFERS, AMOUNT_DIFFERS_FROM_PACK) for f in line.get("failures", [])
        )
    ]
    return (result, about_rate) if about_rate else None


def government_batches(
    session: Session, client_id: int, as_of: date, last_period: str
) -> dict[str, ImportBatch]:
    """The batch that counts for each return period up to `last_period`, from what had been
    received by `as_of`: the GSTR-2B if there is one, otherwise the latest IMS/2A view."""
    stmt = (
        select(ImportBatch)
        .where(
            ImportBatch.client_id == client_id,
            ImportBatch.kind.in_([ImportKind.GSTR_2B.value, ImportKind.IMS_2A_VIEW.value]),
            ImportBatch.received_on <= as_of,
            ImportBatch.period <= last_period,
        )
        .order_by(ImportBatch.received_on, ImportBatch.id)
    )
    chosen: dict[str, ImportBatch] = {}
    for batch in session.exec(stmt):
        current = chosen.get(batch.period)
        if current is None or not (
            current.kind == ImportKind.GSTR_2B and batch.kind != ImportKind.GSTR_2B
        ):
            chosen[batch.period] = batch
    return chosen
