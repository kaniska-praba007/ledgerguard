"""The audit check contract. The frontend takes these types from the generated api-types.ts
(`just types`)."""

from typing import Literal

from pydantic import Field

from app.api.models.story import Contract

BreakReason = Literal["hash_mismatch", "previous_hash_mismatch", "missing_event"]


class AuditBreakOut(Contract):
    seq: int = Field(description="The event's number within its chain, from 1")
    event_type: str
    reason: BreakReason = Field(
        description="hash_mismatch: the event was edited. previous_hash_mismatch: the event "
        "before it was rewritten. missing_event: an event before it was removed."
    )


class AuditVerifyOut(Contract):
    chain: str
    ok: bool
    events: int = Field(description="Events in the chain")
    first_break: AuditBreakOut | None = Field(
        default=None, description="The first event that fails. Absent when ok."
    )
