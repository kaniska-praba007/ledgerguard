"""Pydantic mirror of schemas/decision_card.schema.json (K5). A test checks both directions.

Extra properties are forbidden: a stored card must round-trip byte-for-byte, otherwise its hash
could no longer be recomputed. Enum values are UPPER_SNAKE (app/db/enums.py).
`passport_id` is the passport's integer id and `approval.by` the approving user's integer id,
matching `decision_cards.passport_id` and `approvals.approved_by`.
"""

from datetime import datetime
from typing import Any, Literal

from pydantic import BaseModel, ConfigDict, Field

from app.db.enums import ActionType, Agent, AutonomyLevel, Confidence


class _Strict(BaseModel):
    model_config = ConfigDict(extra="forbid")


class CardInputs(_Strict):
    evidence_ids: list[str]
    rule_pack_versions: dict[str, int]
    snapshot_as_of: dict[str, str] | None = None


class ToolCall(_Strict):
    tool: str
    args_hash: str
    result_ref: str


class Hypothesis(_Strict):
    cause: str
    supports: list[str]
    against: list[str]
    rank: int = Field(ge=1)


class ProposedAction(_Strict):
    type: ActionType
    params: dict[str, Any] | None = None


class Claim(_Strict):
    text: str
    cites: list[str] = Field(min_length=1)


class Rationale(_Strict):
    claims: list[Claim] | None = None


class VerifierResult(_Strict):
    schema_ok: bool
    citations_valid: bool
    action_in_allowed_set: bool
    linter_ok: bool
    arithmetic_recomputed: bool


class CardApproval(_Strict):
    required: bool
    by: int | None = None  # users.id
    at: datetime | None = None


class ModelInfo(_Strict):
    model_config = ConfigDict(extra="forbid", protected_namespaces=())

    name: str
    prompt_version: str
    temperature: float | None = None
    raw_output_ref: str | None = None
    runtime: Literal["local", "lyzr"] | None = None  # which AgentRuntime produced the card
    prompt_sha256: str | None = Field(default=None, pattern=r"^[0-9a-f]{64}$")
    fallback: bool | None = None  # True: the standard template was used, not the model's text


class DecisionCardOut(_Strict):
    decision_id: str
    passport_id: int | None  # passports.id; NULL for cards written before a passport exists
    ts: datetime
    agent: Agent
    autonomy_level: AutonomyLevel
    inputs: CardInputs
    tools_called: list[ToolCall] | None = None
    hypotheses: list[Hypothesis] | None = None
    proposed_action: ProposedAction
    rationale: Rationale | None = None
    confidence: Confidence
    verifier: VerifierResult
    approval: CardApproval
    model: ModelInfo
    prev_hash: str | None
    hash: str
