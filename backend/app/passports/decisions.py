"""What a person said, recorded as audit events with who and when (non-negotiable 2): the CA's
answer to a CA flag, and the owner's answer about a record with no bill. Each is read back "as of"
a business date, so the latest answer up to that date counts. Nothing here files or changes an
amount, and no screen calls it yet (S2 PR 5 adds the buttons)."""

from datetime import date
from typing import Any

from sqlmodel import Session, select

from app.audit.chain import append_event
from app.db.enums import ActorType, AuditEventType, PassportType, Role
from app.db.models import AuditEvent, CaFlag, Passport, User

OWNER_ANSWERS = ("reject", "pending", "mine")


class NotAllowed(Exception):
    """This person cannot give this answer."""


def ca_flag_chain_id(flag_id: int) -> str:
    return f"caflag:{flag_id}"


def _require(user: User, role: Role, client_id: int) -> None:
    if user.client_id != client_id or user.role != role:
        raise NotAllowed(f"only the business's {role.value.lower()} can record this")


def record_ca_decision(
    session: Session, flag: CaFlag, user: User, option: str, note: str, on: date
) -> AuditEvent:
    _require(user, Role.ACCOUNTANT, flag.client_id)
    if option not in {o["id"] for o in flag.options}:
        raise ValueError(f"{option!r} is not an option of {flag.external_ref}")
    return append_event(
        session,
        chain_id=ca_flag_chain_id(flag.id),
        client_id=flag.client_id,
        event_type=AuditEventType.CA_DECIDED,
        actor_type=ActorType.USER,
        actor_id=str(user.id),
        payload={"flag": flag.external_ref, "option": option, "note": note, "on": on},
    )


def record_owner_answer(
    session: Session, passport: Passport, user: User, answer: str, on: date
) -> AuditEvent:
    _require(user, Role.OWNER, passport.client_id)
    if passport.type != PassportType.UNKNOWN_IN_2B:
        raise ValueError("this case is not about a record with no bill")
    if answer not in OWNER_ANSWERS:
        raise ValueError(f"the answer must be one of {', '.join(OWNER_ANSWERS)}")
    return append_event(
        session,
        chain_id=passport.ref,
        client_id=passport.client_id,
        event_type=AuditEventType.OWNER_ANSWERED,
        actor_type=ActorType.USER,
        actor_id=str(user.id),
        payload={"answer": answer, "on": on},
    )


def _latest(
    session: Session, chain_id: str, event_type: AuditEventType, as_of: date
) -> dict[str, Any] | None:
    stmt = (
        select(AuditEvent)
        .where(AuditEvent.chain_id == chain_id, AuditEvent.event_type == event_type.value)
        .order_by(AuditEvent.seq)
    )
    found = None
    for event in session.exec(stmt):
        if event.payload["on"] <= as_of.isoformat():
            found = {**event.payload, "by": event.actor_id}
    return found


def ca_decision(session: Session, flag: CaFlag, as_of: date) -> dict[str, Any] | None:
    """{option, note, on, by (user id)} as of that date."""
    return _latest(session, ca_flag_chain_id(flag.id), AuditEventType.CA_DECIDED, as_of)


def owner_answer(session: Session, passport: Passport, as_of: date) -> str | None:
    found = _latest(session, passport.ref, AuditEventType.OWNER_ANSWERED, as_of)
    return found["answer"] if found else None
