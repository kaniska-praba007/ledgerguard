"""Who is signed in, and what they chose. Demo sign-in only (decision D2): a person slug names a
person of the newest copy of a sample business that has them."""

from sqlmodel import Session, select

from app.audit.chain import append_event
from app.db.enums import ActorType, AuditEventType
from app.db.models import AuditEvent, Client, User


def signed_in(session: Session, person_id: str) -> tuple[Client, User] | None:
    stmt = (
        select(Client, User)
        .join(User, User.client_id == Client.id)
        .where(User.slug == person_id, Client.is_sample, Client.retired_at.is_(None))
        .order_by(Client.copy_no.desc(), Client.id.desc())
    )
    return session.exec(stmt).first()


def user_chain_id(user_id: int) -> str:
    return f"user:{user_id}"


def chosen_language(session: Session, user: User) -> str | None:
    """The language the person picked themselves (web or chat), or None if they never did."""
    stmt = (
        select(AuditEvent)
        .where(
            AuditEvent.chain_id == user_chain_id(user.id),
            AuditEvent.event_type == AuditEventType.PREFS_CHANGED,
        )
        .order_by(AuditEvent.seq.desc())
    )
    chosen = session.exec(stmt).first()
    return chosen.payload["lang"] if chosen else None


def language_of(session: Session, user: User) -> str:
    """The language the person chose, or the one their role starts with."""
    return chosen_language(session, user) or user.lang or "en"


def choose_language(session: Session, client: Client, user: User, lang: str) -> None:
    append_event(
        session,
        chain_id=user_chain_id(user.id),
        client_id=client.id,
        event_type=AuditEventType.PREFS_CHANGED,
        actor_type=ActorType.USER,
        actor_id=str(user.id),
        payload={"lang": lang},
    )
