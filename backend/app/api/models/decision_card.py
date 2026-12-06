"""Pydantic mirror of schemas/decision_card.schema.json (K5). A test checks both directions."""

from datetime import datetime
from typing import Any, Literal

from pydantic import BaseModel, Field

from app.db.enums import Agent

ActionType = Literal[
    "ask_owner", "request_retake", "draft_supplier_query", "route_to_accountant",
    "suggest_ims_action", "schedule_recheck", "open_passport", "no_action", "abstain",
]  # fmt: skip


class CardInputs(BaseModel):
    evidence_ids: list[str]
    rule_pack_versions: dict[str, int]
    snapshot_as_of: dict[str, str] | None = None


class ToolCall(BaseModel):
    tool: str
    args_hash: str
    result_ref: str


class Hypothesis(BaseModel):
    cause: str
    supports: list[str]
    against: list[str]
    rank: int = Field(ge=1)


class ProposedAction(BaseModel):
    type: ActionType
    params: dict[str, Any] | None = None


class Claim(BaseModel):
    text: str
    cites: list[str] = Field(min_length=1)


class Rationale(BaseModel):
    claims: list[Claim] | None = None


class VerifierResult(BaseModel):
    schema_ok: bool
    citations_valid: bool
    action_in_allowed_set: bool
    linter_ok: bool
    arithmetic_recomputed: bool


class CardApproval(BaseModel):
    required: bool
    by: str | None = None
    at: str | None = None


class ModelInfo(BaseModel):
    name: str
    prompt_version: str
    temperature: float | None = None
    raw_output_ref: str | None = None


class DecisionCardOut(BaseModel):
    decision_id: str
    passport_id: str | None
    ts: datetime
    agent: Agent
    autonomy_level: Literal["L0", "L1", "L2"]
    inputs: CardInputs
    tools_called: list[ToolCall] | None = None
    hypotheses: list[Hypothesis] | None = None
    proposed_action: ProposedAction
    rationale: Rationale | None = None
    confidence: Literal["rule_verified", "uncertain", "needs_professional_review"]
    verifier: VerifierResult
    approval: CardApproval
    model: ModelInfo
    prev_hash: str | None
    hash: str
