"""LedgerGuard tables (contract: S0). Money is Decimal (Numeric 18,2), never float.

Originals are immutable (non-negotiable 3): `documents`, `document_fingerprints`, `extractions`,
`decision_cards`, `audit_events`, `import_batches`, `return_records`, `sales_records`, `matches`,
`originals`, `agent_runs` and `model_calls` reject ORM updates/deletes here, and Postgres has
triggers on the same tables (migrations 0001 to 0004).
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
    false,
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
    __table_args__ = (
        _in("default_filing_frequency", e.FilingFrequency),
        UniqueConstraint("slug", name="uq_clients_slug"),
    )

    id: int | None = Field(default=None, primary_key=True)
    slug: str | None = None  # the business id in the story API
    is_sample: bool = Field(default=False, sa_column_kwargs={"server_default": false()})
    name: str
    gstin: str | None = None
    state_code: str | None = None
    default_filing_frequency: str = e.FilingFrequency.UNKNOWN.value
    town: str | None = None
    state_name: str | None = None
    scheme: str | None = None
    # A copy of a sample business: `sample_of` is the id the story API uses; the newest copy that
    # is not retired answers to it (app/passports/businesses.py).
    sample_of: str | None = None
    copy_no: int | None = None
    retired_at: datetime | None = None


class User(SQLModel, table=True):
    __tablename__ = "users"
    __table_args__ = (
        _in("role", e.Role),
        UniqueConstraint("client_id", "slug", name="uq_users_client_slug"),
    )

    id: int | None = Field(default=None, primary_key=True)
    client_id: int | None = Field(default=None, foreign_key="clients.id", index=True)
    name: str
    email: str | None = None
    role: str
    slug: str | None = None  # the person id in the story API (X-Person-Id)
    lang: str | None = None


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
    # Business date (IST) the business got the bill. None: reconcile uses the invoice date.
    received_on: date | None = None
    external_ref: str | None = None  # sample bills: the manifest id ("hosur-013")
    badge: str | None = None
    source: str | None = None


class Original(SQLModel, table=True):
    """File bytes stored once, by SHA-256, and shared by every row that names that hash (storage
    backend SHARED; sample business copies). Append-only."""

    __tablename__ = "originals"
    __table_args__ = (CheckConstraint("size <= 5242880", name="ck_originals_max_5mb"),)

    sha256: str = Field(primary_key=True, min_length=64, max_length=64)
    size: int
    content: bytes = Field(sa_column=Column(LargeBinary, nullable=False))
    created_at: datetime = Field(default_factory=utcnow)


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
        # one passport per thing it is about, so a reconcile re-run opens nothing twice
        UniqueConstraint("client_id", "subject_ref", name="uq_passports_client_subject"),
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
    period: str | None = None  # tax period yyyy-mm
    subject_ref: str | None = None  # e.g. "2b:bill:12"; see app/passports/reconcile.py
    expected_by: date | None = None  # TIMING only: when the record is expected
    external_ref: str | None = None  # sample cases: the story id ("case-0457")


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


class Supplier(SQLModel, table=True):
    __tablename__ = "suppliers"
    __table_args__ = (
        UniqueConstraint("client_id", "gstin", name="uq_suppliers_client_gstin"),
        _in("filing_frequency", e.FilingFrequency),
    )

    id: int | None = Field(default=None, primary_key=True)
    client_id: int = Field(foreign_key="clients.id", index=True)
    gstin: str
    name: str
    filing_frequency: str = e.FilingFrequency.UNKNOWN.value
    slug: str | None = None
    city: str | None = None
    state: str | None = None
    lang: str | None = None
    wa_number: str | None = None


class CaFlag(SQLModel, table=True):
    """A question only the accountant can answer about one bill. The app never answers it: the
    answer is a CA_DECIDED audit event (app/passports/decisions.py)."""

    __tablename__ = "ca_flags"
    __table_args__ = (UniqueConstraint("client_id", "external_ref", name="uq_ca_flags_client_ref"),)

    id: int | None = Field(default=None, primary_key=True)
    client_id: int = Field(foreign_key="clients.id", index=True)
    external_ref: str
    period: str
    document_id: int | None = Field(default=None, foreign_key="documents.id")
    title: str
    detail: str
    amount: Decimal = Field(max_digits=18, decimal_places=2)
    rule_ref: str
    # [{id, label, keeps_credit}]
    options: list[dict[str, Any]] = Field(
        default_factory=list, sa_column=Column(JSON, nullable=False)
    )
    source: str
    raised_on: date
    raised_by: int | None = Field(default=None, foreign_key="users.id")


class ImportBatch(SQLModel, table=True):
    """One imported file (2B, IMS/2A view, GSTR-1, sales register): the original bytes with their
    SHA-256. Append-only; a newer file for the same period is a new batch."""

    __tablename__ = "import_batches"
    __table_args__ = (
        UniqueConstraint(
            "client_id", "kind", "period", "sha256", name="uq_import_batches_same_file"
        ),
        CheckConstraint("size <= 5242880", name="ck_import_batches_max_5mb"),
        _in("kind", e.ImportKind),
        _in("badge", e.DataBadge),
    )

    id: int | None = Field(default=None, primary_key=True)
    client_id: int = Field(foreign_key="clients.id", index=True)
    kind: str
    period: str  # tax period yyyy-mm
    as_of: date  # the date the file says its data is as of; received_on if it says none
    received_on: date  # business date (IST)
    received_by: int | None = Field(default=None, foreign_key="users.id")
    sha256: str = Field(min_length=64, max_length=64)
    original_filename: str
    size: int
    # None when the bytes are in `originals` under the same sha256
    content: bytes | None = Field(default=None, sa_column=Column(LargeBinary, nullable=True))
    badge: str
    record_count: int
    findings: list[str] = Field(default_factory=list, sa_column=Column(JSON, nullable=False))
    imported_at: datetime = Field(default_factory=utcnow)
    external_ref: str | None = None  # sample files: the story id ("upload-2b-nov")


class ReturnRecord(SQLModel, table=True):
    """One supplier document as a GSTR-2B or IMS/2A view lists it. Append-only."""

    __tablename__ = "return_records"
    __table_args__ = (_in("section", e.ReturnSection), _in("ims_action", e.ImsAction))

    id: int | None = Field(default=None, primary_key=True)
    batch_id: int = Field(foreign_key="import_batches.id", index=True)
    section: str = e.ReturnSection.B2B.value
    supplier_gstin: str
    trade_name: str | None = None
    invoice_no: str
    invoice_no_normalised: str
    invoice_date: date
    taxable: Decimal = Field(max_digits=18, decimal_places=2)
    igst: Decimal = Field(default=Decimal("0"), max_digits=18, decimal_places=2)
    cgst: Decimal = Field(default=Decimal("0"), max_digits=18, decimal_places=2)
    sgst: Decimal = Field(default=Decimal("0"), max_digits=18, decimal_places=2)
    cess: Decimal = Field(default=Decimal("0"), max_digits=18, decimal_places=2)
    ims_action: str = e.ImsAction.NONE.value
    supplier_filed_on: date | None = None
    supplier_period: str | None = None
    itc_available: str | None = None  # the portal's own flag, as imported; never our conclusion


class SalesRecord(SQLModel, table=True):
    """One rate-wise sales row. B2C summary rows have no invoice number or date. Append-only."""

    __tablename__ = "sales_records"

    id: int | None = Field(default=None, primary_key=True)
    batch_id: int = Field(foreign_key="import_batches.id", index=True)
    period: str
    invoice_no: str | None = None
    invoice_date: date | None = None
    buyer_gstin: str | None = None  # None: sale to an unregistered buyer
    place_of_supply: str | None = None
    rate: Decimal | None = Field(default=None, max_digits=6, decimal_places=2)
    taxable: Decimal = Field(max_digits=18, decimal_places=2)
    igst: Decimal = Field(default=Decimal("0"), max_digits=18, decimal_places=2)
    cgst: Decimal = Field(default=Decimal("0"), max_digits=18, decimal_places=2)
    sgst: Decimal = Field(default=Decimal("0"), max_digits=18, decimal_places=2)


class Match(SQLModel, table=True):
    """A return record paired with a bill. Append-only: a re-match writes new rows."""

    __tablename__ = "matches"
    __table_args__ = (_in("tier", e.MatchTier),)

    id: int | None = Field(default=None, primary_key=True)
    client_id: int = Field(foreign_key="clients.id", index=True)
    return_record_id: int = Field(foreign_key="return_records.id", index=True)
    document_id: int = Field(foreign_key="documents.id", index=True)
    extraction_id: int = Field(foreign_key="extractions.id")
    tier: str
    keys: dict[str, Any] = _json()  # both forms of each key compared (NS-03)
    differences: dict[str, Any] = _json()  # amounts that differ beyond tolerance
    timing_note: str | None = None
    run_id: str
    created_at: datetime = Field(default_factory=utcnow)


class AgentRun(SQLModel, table=True):
    """One run of the monthly loop. The unique key is what makes running a date twice do nothing.
    `trigger_ref` tells event runs apart ("import:12"); it is "" for a scheduled run. Append-only.
    """

    __tablename__ = "agent_runs"
    __table_args__ = (
        _in("kind", e.RunKind),
        _in("status", e.RunStatus),
        UniqueConstraint("client_id", "period", "kind", "trigger_ref", name="uq_agent_runs_once"),
    )

    id: int | None = Field(default=None, primary_key=True)
    client_id: int = Field(foreign_key="clients.id", index=True)
    period: str
    kind: str
    trigger_ref: str = ""
    due_on: date
    ran_on: date
    runtime: str
    status: str
    decision_ids: list[str] = Field(default_factory=list, sa_column=Column(JSON, nullable=False))
    result: dict[str, Any] = _json()
    created_at: datetime = Field(default_factory=utcnow)


class ModelCallRow(SQLModel, table=True):
    """Every attempted model call: which prompt, what went in and out (hashes), tokens and cost.
    The daily limits are counted from here. Append-only."""

    __tablename__ = "model_calls"
    __table_args__ = (_in("outcome", e.CallOutcome),)

    id: int | None = Field(default=None, primary_key=True)
    client_id: int = Field(foreign_key="clients.id", index=True)
    period: str
    run_kind: str
    agent_id: str
    decision_id: str  # no foreign key: a rejected attempt has no stored card
    prompt_id: str
    prompt_version: int
    prompt_sha256: str
    provider: str
    model: str
    input_sha256: str
    output_sha256: str | None = None
    tokens_in: int = 0
    tokens_out: int = 0
    cost_usd: Decimal | None = Field(default=None, max_digits=12, decimal_places=6)
    outcome: str
    created_at: datetime = Field(default_factory=utcnow, index=True)


class GstinLookup(SQLModel, table=True):
    """One call to a GSTIN provider: the cache, the record of who agreed and when, and what the
    daily cap on live calls is counted from. Only these fields of an answer are kept. Not
    append-only: it is the business's own data and goes when the business goes."""

    __tablename__ = "gstin_lookups"
    __table_args__ = (
        CheckConstraint("source IN ('live', 'test')", name="ck_gstin_lookups_source"),
        CheckConstraint(
            "outcome IN ('found', 'not_found', 'failed')", name="ck_gstin_lookups_outcome"
        ),
        CheckConstraint(
            "source <> 'live' OR consent_id IS NOT NULL", name="ck_gstin_lookups_live_consent"
        ),
    )

    id: int | None = Field(default=None, primary_key=True)
    client_id: int = Field(foreign_key="clients.id", ondelete="CASCADE", index=True)
    gstin: str
    source: str
    subject: str
    outcome: str
    legal_name: str | None = None
    trade_name: str | None = None
    state_name: str | None = None
    registration_status: str | None = None
    requested_by: int = Field(foreign_key="users.id", ondelete="CASCADE")
    consent_id: str | None = None  # the notice the person agreed to; None for test lookups
    checked_at: datetime = Field(default_factory=utcnow, index=True)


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
@event.listens_for(ImportBatch, "before_update")
@event.listens_for(ImportBatch, "before_delete")
@event.listens_for(ReturnRecord, "before_update")
@event.listens_for(ReturnRecord, "before_delete")
@event.listens_for(SalesRecord, "before_update")
@event.listens_for(SalesRecord, "before_delete")
@event.listens_for(Match, "before_update")
@event.listens_for(Match, "before_delete")
@event.listens_for(Original, "before_update")
@event.listens_for(Original, "before_delete")
@event.listens_for(AgentRun, "before_update")
@event.listens_for(AgentRun, "before_delete")
@event.listens_for(ModelCallRow, "before_update")
@event.listens_for(ModelCallRow, "before_delete")
def _reject_mutation(mapper: Any, connection: Any, target: Any) -> None:
    raise ImmutableError(f"{type(target).__name__} rows are append-only")


class LearnedRuleRow(SQLModel, table=True):
    """One version of a rule a business agreed to (or was asked about). Append-only: accepting,
    declining or retiring adds a version. The newest version up to a date is the one in force."""

    __tablename__ = "learned_rules"
    __table_args__ = (
        _in("status", e.LearnedRuleStatus),
        CheckConstraint(  # non-negotiable 2: active means a recorded user + date
            "status <> 'active' OR (accepted_by IS NOT NULL AND accepted_on IS NOT NULL)",
            name="ck_learned_rules_active_has_user_date",
        ),
        UniqueConstraint("client_id", "rule_key", "version", name="uq_learned_rules_version"),
    )

    id: int | None = Field(default=None, primary_key=True)
    client_id: int = Field(foreign_key="clients.id", index=True)
    rule_key: str  # numbering:<supplier gstin>
    version: int
    supersedes: int | None = None
    title: str
    scope: str  # supplier:<id>
    effect: str  # normalise_invoice_no
    pattern: dict[str, Any] = _json()
    changes_tax_outcome: bool = False
    status: str = e.LearnedRuleStatus.PROPOSED.value
    effective_on: date  # the business date this version counts from
    proposed_on: date
    proposed_from: str  # the confirming action
    decision_id: str  # the card that proposed it
    accepted_by: int | None = Field(default=None, foreign_key="users.id")
    accepted_on: date | None = None
    accepted_time: str | None = None
    ca_approved_by: int | None = Field(default=None, foreign_key="users.id")
    ca_approved_on: date | None = None
    ca_approved_time: str | None = None
    created_at: datetime = Field(default_factory=utcnow)


# ---------- Chat channels (S3, PR 7a) ----------


class ChannelLink(SQLModel, table=True):
    """A chat was connected to a person, or disconnected. Append-only: the newest row for a chat
    says what it is now. The person is named by slugs, not row ids, so a link survives a demo
    reset (which makes new rows for the same people)."""

    __tablename__ = "channel_links"
    __table_args__ = (
        CheckConstraint("event IN ('linked', 'unlinked')", name="ck_channel_links_event"),
    )

    id: int | None = Field(default=None, primary_key=True)
    channel: str
    chat_id: str = Field(index=True)
    business_id: str  # the story API's business id
    person_id: str
    event: str
    created_at: datetime = Field(default_factory=utcnow)


class LinkCode(SQLModel, table=True):
    """A one-time code that connects a chat. Only its SHA-256 is kept."""

    __tablename__ = "link_codes"
    __table_args__ = (UniqueConstraint("code_sha256", name="uq_link_codes_sha256"),)

    id: int | None = Field(default=None, primary_key=True)
    channel: str
    code_sha256: str = Field(min_length=64, max_length=64)
    business_id: str
    person_id: str
    expires_at: datetime
    used_at: datetime | None = None
    created_at: datetime = Field(default_factory=utcnow)


class ChannelChat(SQLModel, table=True):
    """What one chat is looking at: its own demo date, and the list `/why 2` refers to."""

    __tablename__ = "channel_chats"

    channel: str = Field(primary_key=True)
    chat_id: str = Field(primary_key=True)
    demo_day: date | None = None  # /day: this chat only
    listed: list[str] = Field(default_factory=list, sa_column=Column(JSON, nullable=False))


class ChannelUpdate(SQLModel, table=True):
    """An update already handled, so that a redelivery does nothing."""

    __tablename__ = "channel_updates"

    channel: str = Field(primary_key=True)
    update_id: str = Field(primary_key=True)
    received_at: datetime = Field(default_factory=utcnow)


class ChannelOutbox(SQLModel, table=True):
    """Something pushed to a chat, so that it is pushed once."""

    __tablename__ = "channel_outbox"

    channel: str = Field(primary_key=True)
    chat_id: str = Field(primary_key=True)
    dedupe_key: str = Field(primary_key=True)
    sent_at: datetime = Field(default_factory=utcnow)


class ChannelButton(SQLModel, table=True):
    """What a button does. The chat only holds the random id, so a press cannot be edited into
    something else, and it only works from the chat it was sent to."""

    __tablename__ = "channel_buttons"

    id: str = Field(primary_key=True)
    channel: str
    chat_id: str = Field(index=True)
    business_id: str
    person_id: str
    data: dict[str, Any] = _json()
    created_at: datetime = Field(default_factory=utcnow)


event.listen(ChannelLink, "before_update", _reject_mutation)
event.listen(ChannelLink, "before_delete", _reject_mutation)
