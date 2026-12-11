"""Shared enums: the single source of truth. Values are UPPER_SNAKE everywhere.

Stored as plain strings with CHECK constraints (no native PG enums). Both the models and the
migration build their CHECKs from here via `check_name` / `check_sql`, so they cannot drift.
A future migration that adds a value must freeze the literal list instead of importing it.
"""

from enum import StrEnum


class ProcessingStatus(StrEnum):
    """Derived from audit events (app/processing.py); not a column."""

    PROCESSING = "PROCESSING"
    DONE = "DONE"
    FAILED = "FAILED"
    WAITING = "WAITING"  # stored, not read yet: no model may be called now


class Role(StrEnum):
    STAFF = "STAFF"
    OWNER = "OWNER"
    ACCOUNTANT = "ACCOUNTANT"
    BOOKKEEPER = "BOOKKEEPER"
    FAMILY = "FAMILY"


class FilingFrequency(StrEnum):
    MONTHLY = "MONTHLY"
    QRMP = "QRMP"
    UNKNOWN = "UNKNOWN"


class DocType(StrEnum):
    INVOICE = "INVOICE"
    CREDIT_NOTE = "CREDIT_NOTE"
    BILL_OF_SUPPLY = "BILL_OF_SUPPLY"
    NOT_INVOICE = "NOT_INVOICE"


class DocumentRole(StrEnum):
    ORIGINAL = "ORIGINAL"
    CORRECTION = "CORRECTION"
    CREDIT_NOTE = "CREDIT_NOTE"
    SUPPLIER_REPLY = "SUPPLIER_REPLY"


class StorageBackend(StrEnum):
    POSTGRES = "POSTGRES"  # bytes live in documents.content (bytea)
    SHARED = "SHARED"  # bytes live in originals, stored once per SHA-256


class FingerprintKind(StrEnum):
    PERCEPTUAL_HASH = "PERCEPTUAL_HASH"  # NS-09 duplicate detection


class RuleStatus(StrEnum):
    PASS = "PASS"
    FAIL = "FAIL"
    UNCERTAIN = "UNCERTAIN"


class PackStatus(StrEnum):
    UNVERIFIED = "UNVERIFIED"
    VERIFIED = "VERIFIED"
    DESIGN_CHOICE = "DESIGN_CHOICE"


class PassportType(StrEnum):
    VALUE_MISMATCH = "VALUE_MISMATCH"
    TAX_TYPE = "TAX_TYPE"
    GSTIN_INVALID = "GSTIN_INVALID"
    MISSING_FIELD = "MISSING_FIELD"
    DUPLICATE = "DUPLICATE"
    MISSING_IN_2B = "MISSING_IN_2B"
    UNKNOWN_IN_2B = "UNKNOWN_IN_2B"
    TIMING = "TIMING"
    SPLIT_MERGE = "SPLIT_MERGE"
    CREDIT_NOTE_UNMATCHED = "CREDIT_NOTE_UNMATCHED"
    RATE_MISMATCH = "RATE_MISMATCH"


class PassportState(StrEnum):
    OPEN = "OPEN"
    WAITING_OWNER = "WAITING_OWNER"
    WAITING_SUPPLIER = "WAITING_SUPPLIER"
    RECHECKING = "RECHECKING"
    READY_TO_SIGN = "READY_TO_SIGN"
    CLOSED = "CLOSED"


class ClosedReason(StrEnum):
    RESOLVED = "RESOLVED"
    OVERRIDDEN = "OVERRIDDEN"
    NOT_AN_ISSUE = "NOT_AN_ISSUE"


class ImsAction(StrEnum):
    NONE = "NONE"
    ACCEPT = "ACCEPT"
    REJECT = "REJECT"
    PENDING = "PENDING"


class ImportKind(StrEnum):
    GSTR_2B = "GSTR_2B"
    IMS_2A_VIEW = "IMS_2A_VIEW"
    GSTR_1 = "GSTR_1"  # the business's own outward supplies
    SALES_REGISTER = "SALES_REGISTER"


class DataBadge(StrEnum):
    SAMPLE = "SAMPLE"
    USER_UPLOADED = "USER_UPLOADED"


class ReturnSection(StrEnum):
    B2B = "B2B"
    CDNR = "CDNR"  # credit and debit notes: stored, not yet matched


class MatchTier(StrEnum):
    EXACT = "EXACT"
    NORMALISED = "NORMALISED"
    CANDIDATE = "CANDIDATE"  # needs a person; never counts as matched


class LearnedRuleStatus(StrEnum):
    PROPOSED = "proposed"
    ACTIVE = "active"
    DECLINED = "declined"
    AWAITING_CA = "awaiting_ca"


class ApprovalStatus(StrEnum):
    PENDING = "PENDING"
    APPROVED = "APPROVED"
    REJECTED = "REJECTED"


class Agent(StrEnum):
    DOCUMENT = "DOCUMENT"
    EXCEPTION = "EXCEPTION"
    RESOLUTION = "RESOLUTION"
    WATCHER = "WATCHER"


class Confidence(StrEnum):
    RULE_VERIFIED = "RULE_VERIFIED"
    UNCERTAIN = "UNCERTAIN"
    NEEDS_PROFESSIONAL_REVIEW = "NEEDS_PROFESSIONAL_REVIEW"


class AutonomyLevel(StrEnum):
    L0 = "L0"
    L1 = "L1"
    L2 = "L2"  # L3 does not exist by design


class ActionType(StrEnum):
    ASK_OWNER = "ASK_OWNER"
    REQUEST_RETAKE = "REQUEST_RETAKE"
    DRAFT_SUPPLIER_QUERY = "DRAFT_SUPPLIER_QUERY"
    ROUTE_TO_ACCOUNTANT = "ROUTE_TO_ACCOUNTANT"
    SUGGEST_IMS_ACTION = "SUGGEST_IMS_ACTION"
    SCHEDULE_RECHECK = "SCHEDULE_RECHECK"
    RECORD_EVIDENCE = "RECORD_EVIDENCE"  # e.g. a supplier reply; never closes a case
    UPDATE_CASE_STAGE = "UPDATE_CASE_STAGE"  # missed, carried or verified, from imported data
    SEND_REMINDER = "SEND_REMINDER"  # to a person of the business, inside the app
    ASK_BOOKKEEPER = "ASK_BOOKKEEPER"
    OPEN_PASSPORT = "OPEN_PASSPORT"
    NO_ACTION = "NO_ACTION"
    ABSTAIN = "ABSTAIN"


class RunKind(StrEnum):
    """The monthly loop's scheduled steps (S2 plan §7). Days come from rule packs, not code."""

    IMS_CHECK = "IMS_CHECK"  # the 8th: IMS/2A view against bills
    CHASE = "CHASE"  # the 9th: chase drafts
    CUTOFF_CHECK = "CUTOFF_CHECK"  # the 11th: the supplier cut-off has passed
    GOV_LIST = "GOV_LIST"  # the 14th: GSTR-2B
    DEPOSIT = "DEPOSIT"  # the 20th: deposit reminder
    CLOSURE_CHECK = "CLOSURE_CHECK"  # next month's 14th: closure against the new 2B
    # Triggered by an event, not a date: a government list was imported. Not a plan item.
    IMPORT_CHECK = "IMPORT_CHECK"


class RunStatus(StrEnum):
    DONE = "DONE"
    WAITING_DATA = "WAITING_DATA"
    SKIPPED = "SKIPPED"
    FAILED = "FAILED"


class CallOutcome(StrEnum):
    OK = "OK"
    ERROR = "ERROR"  # the provider failed
    REJECTED = "REJECTED"  # it answered, and the answer was not used


class ActorType(StrEnum):
    USER = "USER"
    AGENT = "AGENT"
    SYSTEM = "SYSTEM"


class AuditEventType(StrEnum):
    """Known event types. No DB CHECK: the set grows every slice, so new types need no migration."""

    DOCUMENT_UPLOADED = "DOCUMENT_UPLOADED"  # first event of a doc:<id> chain
    DOCUMENT_DUPLICATE_RECEIVED = "DOCUMENT_DUPLICATE_RECEIVED"  # same bytes uploaded again
    RULE_EVALUATED = "RULE_EVALUATED"  # one per rule-service run (PR-2)
    LINKS_CHAIN = "LINKS_CHAIN"  # first event of a passport chain; points at its doc:<id> chain
    DOCUMENT_CLASSIFIED = "DOCUMENT_CLASSIFIED"  # document agent classified a document (S1)
    EXTRACTION_CREATED = "EXTRACTION_CREATED"  # a new extraction version was stored (S1)
    DECISION_CARD_WRITTEN = "DECISION_CARD_WRITTEN"  # a verified card was stored (S1)
    CARD_REJECTED = "CARD_REJECTED"  # verifier rejected a card; no state changed (NS-32)
    PROCESSING_STARTED = "PROCESSING_STARTED"  # a background run was accepted
    PROCESSING_FAILED = "PROCESSING_FAILED"  # the run stored nothing; short error in payload
    IMPORT_RECEIVED = "IMPORT_RECEIVED"  # first event of an import:<id> chain (S2)
    MATCH_RUN = "MATCH_RUN"  # a reconcile run that wrote new matches (S2)
    CASE_OPENED = "CASE_OPENED"  # reconcile opened a passport (S2)
    CASE_RECATEGORISED = "CASE_RECATEGORISED"  # e.g. TIMING became MISSING_IN_2B (S2)
    CA_DECIDED = "CA_DECIDED"  # the accountant answered a CA flag (S2)
    OWNER_ANSWERED = "OWNER_ANSWERED"  # the owner's answer about an unknown record (S2)
    AGENT_STEP_FAILED = "AGENT_STEP_FAILED"  # even the template failed; nothing changed (S2)
    CASE_STAGE_CHANGED = "CASE_STAGE_CHANGED"  # an agent moved a case: missed, carried, verified
    PROCESSING_WAITING = "PROCESSING_WAITING"  # no model may be called now; read later
    SUPPLIER_SAID = "SUPPLIER_SAID"  # the supplier page's answer: evidence only (S2 PR 5)
    CA_ROUTED = "CA_ROUTED"  # a learned rule put a bill on the accountant's list
    CA_ROUTE_UNDONE = "CA_ROUTE_UNDONE"  # a person took it off again
    MATCH_ANSWERED = "MATCH_ANSWERED"  # a person said whether a record is the same purchase
    PREFS_CHANGED = "PREFS_CHANGED"  # a person chose a language (S2 PR 5)
    ACTION_RECORDED = "ACTION_RECORDED"  # a person's tap: who, business date and time (S2 PR 5)
    GSTIN_CHECKED = "GSTIN_CHECKED"  # a GSTIN check: which service answered, never the GSTIN


def check_name(column: str, enum: type[StrEnum]) -> str:
    return f"ck_{column}_{enum.__name__.lower()}"


def check_sql(column: str, enum: type[StrEnum], *, nullable: bool = False) -> str:
    values = ", ".join(f"'{m.value}'" for m in enum)
    prefix = f"{column} IS NULL OR " if nullable else ""
    return f"{prefix}{column} IN ({values})"
