"""Response models for processing a document (S1). Confidences are numbers 0..1 as extracted;
money stays a string. Rule results carry pack id, version and status; `hedged` is true while any
pack behind the result is UNVERIFIED (NS-30)."""

from datetime import datetime

from pydantic import BaseModel, ConfigDict

from app.api.models.documents import ExtractedField
from app.api.models.rules import RuleResultOut
from app.db.enums import ActionType, Confidence, DocType


class RuleResultView(RuleResultOut):
    message: str  # plain language, from the rule itself; never from a model
    hedged: bool


class ProcessResponse(BaseModel):
    model_config = ConfigDict(protected_namespaces=())

    document_id: int
    doc_type: DocType | None  # None when the agent abstained
    extraction_id: int | None
    decision_id: str
    proposed_action: ActionType
    confidence: Confidence
    rule_results: list[RuleResultView]


class ResultsOut(BaseModel):
    document_id: int
    doc_type: DocType | None
    extraction_id: int | None
    extraction_version: int | None
    decision_id: str | None
    processed_at: datetime | None
    fields: dict[str, ExtractedField]
    rule_results: list[RuleResultView]
