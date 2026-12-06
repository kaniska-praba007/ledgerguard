"""LedgerGuard tables (contract: S0). Money is Decimal (Numeric 18,2), never float.

Originals are immutable (non-negotiable 3): `documents`, `document_fingerprints`, `extractions`,
`decision_cards` and `audit_events` reject ORM updates/deletes here, and Postgres has triggers on
the same tables (see migration 0001).
"""

from datetime import UTC, date, datetime
from decimal import Decimal
from enum import StrEnum
from typing import Any

from sqlalchemy import (
    JSON,
    CheckConstraint,
    Column,
    Integer,
    LargeBinary,
    UniqueConstraint,
    event,
)
from sqlmodel import Field, SQLModel

from app.db import enums as e


class ImmutableError(Exception):
    """Raised on any attempt to update or delete an append-only row."""


def utcnow() -> datetime:
    return datetime.now(UTC)


def _in(column: str, enum: type[StrEnum], *, nullable: bool = False) -> CheckConstraint:
    return CheckConstraint(
        e.check_sql(column, enum, nullable=nullable), name=e.check_name(column, enum)
    )


def _json() -> Any:
    return Field(default_factory=dict, sa_column=Column(JSON, nullable=False))


class Client(SQLModel, table=True):
    __tablename__ = "clients"
    __table_args__ = (_in("default_filing_frequency", e.FilingFrequency),)

    id: int | None = Field(default=None, primary_key=True)
    name: str
    gstin: str | None = None
    state_code: str | None = None
    default_filing_frequency: str = e.FilingFrequency.UNKNOWN.value


class User(SQLModel, table=True):
    __tablename__ = "users"
    __table_args__ = (_in("role", e.Role),)

    id: int | None = Field(default=None, primary_key=True)
    client_id: int | None = Field(default=None, foreign_key="clients.id", index=True)
    name: str
    email: str | None = None
    role: str


class Document(SQLModel, table=True):
    """Original upload. Immutable; corrections are new documents (see PassportDocument)."""

    __tablename__ = "documents"
    __table_args__ = (
        UniqueConstraint("client_id", "sha256", name="uq_documents_client_sha256"),
        CheckConstraint("size <= 5242880", name="ck_documents_max_5mb"),
        _in("storage_backend", e.StorageBackend),
        CheckConstraint(
            f"storage_backend <> '{e.StorageBackend.POSTGRES.value}' OR content IS NOT NULL",
            name="ck_documents_postgres_has_content",
        ),
    )

    id: int | None = Field(default=None, primary_key=True)
    client_id: int = Field(foreign_key="clients.id", index=True)
    sha256: str = Field(min_length=64, max_length=64)
    mime: str
    size: int
    original_filename: str
    storage_backend: str = e.StorageBackend.POSTGRES.value
    storage_key: str  # handed back by StorageAdapter.put(); for POSTGRES it is the sha256
    content: bytes | None = Field(default=None, sa_column=Column(LargeBinary, nullable=True))
    channel: str = "web"
    uploaded_by: int | None = Field(default=None, foreign_key="users.id")
    uploaded_at: datetime = Field(default_factory=utcnow)


class DocumentFingerprint(SQLModel, table=True):
    """Derived fingerprints of an original (e.g. perceptual hash, NS-09). Append-only: documents
    are immutable, so anything computed about them later lives here, never on `documents`."""

    __tablename__ = "document_fingerprints"
    __table_args__ = (
        UniqueConstraint("document_id", "kind", name="uq_document_fingerprints_document_kind"),
        _in("kind", e.FingerprintKind),
    )

    id: int | None = Field(default=None, primary_key=True)
    document_id: int = Field(foreign_key="documents.id", index=True)
    kind: str
    value: str
    computed_at: datetime = Field(default_factory=utcnow)


class DecisionCard(SQLModel, table=True):
    """Append-only. `passport_id` is the passport's integer id (card JSON uses the same: K5), so a
    card written before a passport exists keeps NULL; the LINKS_CHAIN audit event joins the two.
    Approvals are recorded in `approvals`, never by editing a stored card.
    `verifier_ok` is derivable: all five `card.verifier` flags true."""

    __tablename__ = "decision_cards"
    __table_args__ = (_in("agent", e.Agent),)

    decision_id: str = Field(primary_key=True)
    passport_id: int | None = Field(default=None, foreign_key="passports.id", index=True)
    agent: str
    card: dict[str, Any] = _json()
    verifier_ok: bool = False
    created_at: datetime = Field(default_factory=utcnow)


class Extraction(SQLModel, table=True):
    """Versioned, append-only. fields = {name: {value, confidence, uncertain}}."""

    __tablename__ = "extractions"
    __table_args__ = (
        UniqueConstraint("document_id", "version", name="uq_extractions_document_version"),
        _in("doc_type", e.DocType),
    )

    id: int | None = Field(default=None, primary_key=True)
    document_id: int = Field(foreign_key="documents.id", index=True)
    version: int = 1
    doc_type: str
    fields: dict[str, Any] = _json()
    model_name: str
    prompt_version: str
    decision_card_id: str | None = Field(default=None, foreign_key="decision_cards.decision_id")
    created_at: datetime = Field(default_factory=utcnow)


_passport_version = Column("version", Integer, nullable=False, default=1)


class Passport(SQLModel, table=True):
    __tablename__ = "passports"
    __table_args__ = (
        _in("type", e.PassportType),
        _in("state", e.PassportState),
        _in("closed_reason", e.ClosedReason, nullable=True),
        CheckConstraint(  # non-negotiable 2: only a human closes, with a recorded user + time
            "state <> 'CLOSED' OR (closed_reason IS NOT NULL AND closed_by IS NOT NULL"
            " AND closed_at IS NOT NULL)",
            name="ck_passports_closed_has_reason_user_time",
        ),
    )
    __mapper_args__ = {"version_id_col": _passport_version}

    id: int | None = Field(default=None, primary_key=True)
    ref: str = Field(
        unique=True, index=True
    )  # LG-0017; also the chain_id. From next_passport_ref()
    client_id: int = Field(foreign_key="clients.id", index=True)
    type: str
    state: str = e.PassportState.OPEN.value
    closed_reason: str | None = None
    version: int = Field(default=1, sa_column=_passport_version)
    attempt_count: int = 0
    opened_at: datetime = Field(default_factory=utcnow)
    closed_by: int | None = Field(default=None, foreign_key="users.id")
    closed_at: datetime | None = None


class PassportDocument(SQLModel, table=True):
    __tablename__ = "passport_documents"
    __table_args__ = (_in("role", e.DocumentRole),)

    passport_id: int = Field(foreign_key="passports.id", primary_key=True)
    document_id: int = Field(foreign_key="documents.id", primary_key=True)
    role: str = e.DocumentRole.ORIGINAL.value


class RuleResult(SQLModel, table=True):
    __tablename__ = "rule_results"
    __table_args__ = (_in("status", e.RuleStatus), _in("pack_status", e.PackStatus))

    id: int | None = Field(default=None, primary_key=True)
    extraction_id: int = Field(foreign_key="extractions.id", index=True)
    passport_id: int | None = Field(default=None, foreign_key="passports.id", index=True)
    rule_id: str
    status: str
    expected: str | None = None
    actual: str | None = None
    evidence_refs: dict[str, Any] = _json()
    pack_id: str
    pack_version: int
    pack_status: str
    valid_date: date  # invoice / tax-period date (valid time)
    learned_at: datetime  # when we learned the pack version (system time)
    evaluated_at: datetime = Field(default_factory=utcnow)


class AuditEvent(SQLModel, table=True):
    """Hash-chained per chain_id: passport ref, or 'doc:<document_id>' before a passport exists.

    The hashed fields and the encoding are pinned in app/audit/chain.py (golden-vector tests).
    prev_hash is "" at seq 1.
    """

    __tablename__ = "audit_events"
    __table_args__ = (
        UniqueConstraint("chain_id", "seq", name="uq_audit_chain_seq"),
        _in("actor_type", e.ActorType),
    )

    id: int | None = Field(default=None, primary_key=True)
    chain_id: str = Field(index=True)
    seq: int
    client_id: int = Field(foreign_key="clients.id", index=True)
    event_type: str
    actor_type: str
    actor_id: str
    payload: dict[str, Any] = _json()
    prev_hash: str = ""
    hash: str
    created_at: datetime = Field(default_factory=utcnow)


class Approval(SQLModel, table=True):
    __tablename__ = "approvals"
    __table_args__ = (
        _in("status", e.ApprovalStatus),
        CheckConstraint(  # non-negotiable 2: approval means a recorded user + time
            "status <> 'APPROVED' OR (approved_by IS NOT NULL AND approved_at IS NOT NULL)",
            name="ck_approvals_approved_has_user_time",
        ),
    )

    id: int | None = Field(default=None, primary_key=True)
    passport_id: int = Field(foreign_key="passports.id", index=True)
    decision_id: str | None = Field(default=None, foreign_key="decision_cards.decision_id")
    action_type: str
    requested_by: str
    approved_by: int | None = Field(default=None, foreign_key="users.id")
    approved_at: datetime | None = None
    status: str = e.ApprovalStatus.PENDING.value
    reason: str | None = None


class Gstr2bSnapshot(SQLModel, table=True):
    __tablename__ = "gstr2b_snapshots"

    id: int | None = Field(default=None, primary_key=True)
    client_id: int = Field(foreign_key="clients.id", index=True)
    as_of: datetime
    sha256: str = Field(min_length=64, max_length=64)
    source_filename: str
    imported_at: datetime = Field(default_factory=utcnow)


class Gstr2bRecord(SQLModel, table=True):
    __tablename__ = "gstr2b_records"
    __table_args__ = (_in("ims_action", e.ImsAction),)

    id: int | None = Field(default=None, primary_key=True)
    snapshot_id: int = Field(foreign_key="gstr2b_snapshots.id", index=True)
    supplier_gstin: str
    invoice_no: str
    invoice_no_normalised: str
    invoice_date: date
    taxable: Decimal = Field(max_digits=18, decimal_places=2)
    igst: Decimal = Field(default=Decimal("0"), max_digits=18, decimal_places=2)
    cgst: Decimal = Field(default=Decimal("0"), max_digits=18, decimal_places=2)
    sgst: Decimal = Field(default=Decimal("0"), max_digits=18, decimal_places=2)
    ims_action: str = e.ImsAction.NONE.value
    filing_period: str | None = None


@event.listens_for(Document, "before_update")
@event.listens_for(Document, "before_delete")
@event.listens_for(DocumentFingerprint, "before_update")
@event.listens_for(DocumentFingerprint, "before_delete")
@event.listens_for(DecisionCard, "before_update")
@event.listens_for(DecisionCard, "before_delete")
@event.listens_for(Extraction, "before_update")
@event.listens_for(Extraction, "before_delete")
@event.listens_for(AuditEvent, "before_update")
@event.listens_for(AuditEvent, "before_delete")
def _reject_mutation(mapper: Any, connection: Any, target: Any) -> None:
    raise ImmutableError(f"{type(target).__name__} rows are append-only")
