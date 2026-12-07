"""Response models for processing a document (S1). Confidences are numbers 0..1 as extracted;
money stays a string. Rule results carry pack id, version and status; `hedged` is true while any
pack behind the result is UNVERIFIED (NS-30)."""

from datetime import datetime

from pydantic import BaseModel

from app.api.models.documents import ExtractedField
from app.api.models.rules import RuleResultOut
from app.db.enums import DocType, ProcessingStatus


class RuleResultView(RuleResultOut):
    message: str  # plain language, from the rule itself; never from a model
    hedged: bool


class ProcessResponse(BaseModel):
    """202: the run was accepted. Poll `/documents/{id}/results` for the outcome."""

    document_id: int
    status: ProcessingStatus


class ResultsOut(BaseModel):
    """`status` and `error` describe the latest run. The other fields hold the latest successful
    run, and are empty if there has been none."""

    document_id: int
    status: ProcessingStatus
    error: str | None = None
    doc_type: DocType | None
    extraction_id: int | None
    extraction_version: int | None
    decision_id: str | None
    processed_at: datetime | None
    fields: dict[str, ExtractedField]
    rule_results: list[RuleResultView]
