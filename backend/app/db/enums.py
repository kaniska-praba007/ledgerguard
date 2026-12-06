"""Shared enums. Stored as plain strings with CHECK constraints (no native PG enums)."""

from enum import StrEnum


class Role(StrEnum):
    STAFF = "staff"
    OWNER = "owner"
    ACCOUNTANT = "accountant"


class FilingFrequency(StrEnum):
    MONTHLY = "monthly"
    QRMP = "qrmp"
    UNKNOWN = "unknown"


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
    NONE = "none"
    ACCEPT = "accept"
    REJECT = "reject"
    PENDING = "pending"


class ApprovalStatus(StrEnum):
    PENDING = "PENDING"
    APPROVED = "APPROVED"
    REJECTED = "REJECTED"


class Agent(StrEnum):
    DOCUMENT = "document"
    EXCEPTION = "exception"
    RESOLUTION = "resolution"
    WATCHER = "watcher"
