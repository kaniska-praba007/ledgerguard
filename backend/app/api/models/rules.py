from datetime import date, datetime
from typing import Any

from pydantic import BaseModel

from app.api.models.common import PackRef
from app.db.enums import RuleStatus


class RuleResultOut(BaseModel):
    """Money values travel as strings (Decimal), never floats."""

    id: int
    rule_id: str
    status: RuleStatus
    expected: str | None = None
    actual: str | None = None
    evidence_refs: dict[str, Any] = {}
    pack_ref: PackRef
    valid_date: date
    learned_at: datetime
    evaluated_at: datetime
