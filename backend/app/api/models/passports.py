from datetime import datetime

from pydantic import BaseModel

from app.api.models.rules import RuleResultOut
from app.db.enums import ApprovalStatus, ClosedReason, DocumentRole, PassportState, PassportType


class PassportOut(BaseModel):
    id: int
    ref: str
    client_id: int
    type: PassportType
    state: PassportState
    closed_reason: ClosedReason | None = None
    version: int
    attempt_count: int
    opened_at: datetime
    closed_at: datetime | None = None
    rule_results: list[RuleResultOut] = []


class LineageExtraction(BaseModel):
    extraction_id: int
    version: int
    rule_results: list[RuleResultOut]


class LineageDocument(BaseModel):
    document_id: int
    role: DocumentRole
    sha256: str
    extractions: list[LineageExtraction]


class LineageOut(BaseModel):
    """RQ-03: every displayed number traces document → extraction version → rule result."""

    passport_ref: str
    documents: list[LineageDocument]


class ApprovalOut(BaseModel):
    id: int
    passport_id: int
    decision_id: str | None = None
    action_type: str
    requested_by: str
    approved_by: int | None = None
    approved_at: datetime | None = None
    status: ApprovalStatus
    reason: str | None = None
