"""Store one imported file: the original bytes with their SHA-256, `as_of` and the business date it
was received, its parsed rows, and an IMPORT_RECEIVED audit event, all in the caller's transaction
(the caller commits). Nothing is stored if the file is rejected. The same bytes for the same
business, kind and period return the existing import.

Importing opens no case: app/passports/reconcile.py does that.
"""

from datetime import date
from hashlib import sha256

from sqlmodel import Session, select

from app.audit.chain import append_event
from app.db.enums import ActorType, AuditEventType, DataBadge, ImportKind, ImsAction
from app.db.models import Client, ImportBatch, ReturnRecord, SalesRecord, User
from app.passports.importers import parse
from app.rules.base import TOLERANCES
from app.rules.matching import number_key
from app.rules.packs import PackRegistry
from app.storage import MAX_UPLOAD_BYTES, FileTooLarge, put_original


def import_chain_id(batch_id: int) -> str:
    return f"import:{batch_id}"


def _ims_finding(kind: ImportKind, records: list[dict]) -> list[str]:
    """RQ-07 / NS-04: say out loud what no action means."""
    unanswered = sum(r["ims_action"] == ImsAction.NONE for r in records)
    if not unanswered:
        return []
    when = (
        "They count as accepted (deemed accepted)."
        if kind == ImportKind.GSTR_2B
        else "If nobody acts, they count as accepted when the GSTR-2B is generated."
    )
    return [f"Records with no IMS action: {unanswered}. {when}"]


def receive_import(
    session: Session,
    client: Client,
    *,
    kind: ImportKind,
    period: str,
    filename: str,
    data: bytes,
    received_on: date,
    received_by: User | None,
    badge: DataBadge,
    packs: PackRegistry,
    evaluated_on: date,
    shared: bool = False,
    external_ref: str | None = None,
) -> ImportBatch:
    """Raises ImportRejected or FileTooLarge, storing nothing. `shared` keeps the bytes in
    `originals`, so sample business copies don't store them again."""
    if len(data) > MAX_UPLOAD_BYTES:
        raise FileTooLarge(len(data))
    digest = sha256(data).hexdigest()
    existing = session.exec(
        select(ImportBatch).where(
            ImportBatch.client_id == client.id,
            ImportBatch.kind == kind.value,
            ImportBatch.period == period,
            ImportBatch.sha256 == digest,
        )
    ).first()
    if existing is not None:
        return existing

    parsed = parse(kind, data, period, client.gstin)
    tolerances = packs.resolve(TOLERANCES, evaluated_on, evaluated_on=evaluated_on)
    findings = [*parsed.findings, *_ims_finding(kind, parsed.records)]
    count = len(parsed.records) + len(parsed.sales)
    if not count:
        findings.append("The file holds no rows.")
    batch = ImportBatch(
        client_id=client.id,
        kind=kind.value,
        period=period,
        as_of=parsed.as_of or received_on,
        received_on=received_on,
        received_by=received_by.id if received_by else None,
        sha256=digest,
        original_filename=filename,
        size=len(data),
        content=None if shared else data,
        external_ref=external_ref,
        badge=badge.value,
        record_count=count,
        findings=findings,
    )
    if shared:
        put_original(session, data)
    session.add(batch)
    session.flush()
    session.add_all(
        ReturnRecord(
            batch_id=batch.id,
            invoice_no_normalised=number_key(r["invoice_no"], tolerances).text,
            **r,
        )
        for r in parsed.records
    )
    session.add_all(SalesRecord(batch_id=batch.id, **s) for s in parsed.sales)
    append_event(
        session,
        chain_id=import_chain_id(batch.id),
        client_id=client.id,
        event_type=AuditEventType.IMPORT_RECEIVED,
        actor_type=ActorType.USER if received_by else ActorType.SYSTEM,
        actor_id=str(received_by.id) if received_by else "import",
        payload={
            "import_id": batch.id,
            "kind": kind.value,
            "period": period,
            "sha256": digest,
            "as_of": batch.as_of,
            "received_on": received_on,
            "record_count": count,
        },
    )
    session.flush()
    return batch
