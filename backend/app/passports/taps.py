"""What people did, in one shape, as of a business date.

A real tap is an ACTION_RECORDED audit event: who, the business date it is filed under, and the
time. A sample business also has the demo script's ASSUMED taps (story.json): they are shown on
read, never recorded, and a real tap on the same thing replaces them. An assumed tap is not an OK:
nothing may unlock because of one, so actions look at real taps only (`real_taps`).
"""

import json
from dataclasses import dataclass, field
from datetime import date
from functools import lru_cache
from typing import Any

from sqlmodel import Session, select

from app.db.enums import AuditEventType
from app.db.models import AuditEvent, Client
from app.passports.sample import SAMPLE_DIR, read_manifest

CHASE_TAPS = ("message_opened", "message_sent", "proposal_approved", "proposal_skipped")
UNKNOWN_TAPS = ("unknown_decided", "unknown_decision_undone", "portal_action_recorded")


@dataclass(frozen=True)
class Tap:
    type: str  # an Action `type`
    by: str  # person slug
    on: date  # the business date it is filed under
    time: str | None = None  # HH:MM IST; None for an assumed tap
    case_id: str | None = None
    round: int | None = None
    data: dict[str, Any] = field(default_factory=dict)  # the rest of the action
    assumed: bool = False
    key: str = ""  # stable id, for the feed

    @property
    def thread(self) -> tuple[str, str] | None:
        """What this tap is about. A real tap in a thread replaces every assumed tap in it."""
        if self.case_id is None:
            return None
        if self.type in UNKNOWN_TAPS:
            return (self.case_id, "unknown")
        if self.type in CHASE_TAPS and self.round is not None:
            return (self.case_id, f"round-{self.round}")
        return (self.case_id, self.type)


@lru_cache(maxsize=1)
def _sample_story() -> dict[str, Any]:
    return json.loads((SAMPLE_DIR / "story.json").read_text("utf-8"))


def story_of(client: Client) -> dict[str, Any] | None:
    """The demo script of this business, if it is a copy of the sample."""
    if not client.is_sample or client.sample_of != read_manifest()["business"]["id"]:
        return None
    return _sample_story()


def real_taps(session: Session, client_id: int, as_of: date) -> list[Tap]:
    """Recorded actions filed on or before `as_of`, in the order they happened."""
    stmt = (
        select(AuditEvent)
        .where(
            AuditEvent.client_id == client_id,
            AuditEvent.event_type == AuditEventType.ACTION_RECORDED,
        )
        .order_by(AuditEvent.id)
    )
    out = []
    for e in session.exec(stmt):
        p = e.payload
        if p["on"] > as_of.isoformat():
            continue
        out.append(
            Tap(
                type=p["type"],
                by=p["by"],
                on=date.fromisoformat(p["on"]),
                time=p["time"],
                case_id=p.get("case_id"),
                round=p.get("round"),
                data=p.get("data", {}),
                key=f"a-{e.id}",
            )
        )
    return out


def taps(session: Session, client: Client, as_of: date) -> list[Tap]:
    """Real taps, plus the sample story's assumed ones that no real tap replaces."""
    real = real_taps(session, client.id, as_of)
    story = story_of(client)
    if story is None:
        return real
    covered = {t.thread for t in real}
    assumed = []
    for n, s in enumerate(story["taps"]):
        if s["shown_from"] > as_of.isoformat():
            continue
        tap = Tap(
            type=s["type"],
            by=s["by"],
            on=date.fromisoformat(s["on"]),
            case_id=s["case_id"],
            round=s.get("round"),
            data={k: s[k] for k in ("choice",) if k in s},
            assumed=True,
            key=f"story-{n}",
        )
        if tap.thread not in covered:
            assumed.append(tap)
    return sorted(assumed + real, key=lambda t: t.on)
