"""Which chat is which person.

A signed-in person asks for a one-time code; the chat that sends it back is theirs. Only sample
businesses can be linked while sign-in is the demo header (decision D2), and that is checked again
every time a linked chat does anything: **a chat can never see or act on a real business**.
"""

import secrets
from dataclasses import dataclass
from datetime import UTC, datetime, timedelta
from hashlib import sha256

from sqlalchemy import update
from sqlmodel import Session, select

from app.db.models import ChannelButton, ChannelChat, ChannelLink, Client, LinkCode, User
from app.passports.businesses import find_business


@dataclass(frozen=True)
class Identity:
    chat_id: str
    business_id: str
    person_id: str
    client: Client  # the current copy of the sample business
    user: User


def _digest(code: str) -> str:
    return sha256(code.encode()).hexdigest()


def new_code(
    session: Session, channel: str, business_id: str, person_id: str, ttl: timedelta
) -> tuple[str, datetime]:
    """The code is shown once; only its hash is stored. The caller commits."""
    code = secrets.token_urlsafe(24)
    expires = datetime.now(UTC) + ttl
    session.add(
        LinkCode(
            channel=channel,
            code_sha256=_digest(code),
            business_id=business_id,
            person_id=person_id,
            expires_at=expires,
        )
    )
    return code, expires


def resolve(session: Session, business_id: str, person_id: str) -> tuple[Client, User] | None:
    """The person, if the business is a sample one that is still running."""
    client = find_business(session, business_id)
    if client is None or not client.is_sample:
        return None
    stmt = select(User).where(User.client_id == client.id, User.slug == person_id)
    user = session.exec(stmt).first()
    return (client, user) if user else None


def current(session: Session, channel: str, chat_id: str) -> ChannelLink | None:
    """The chat's live link, if it has one."""
    stmt = select(ChannelLink).where(ChannelLink.channel == channel, ChannelLink.chat_id == chat_id)
    last = session.exec(stmt.order_by(ChannelLink.id.desc())).first()
    return last if last and last.event == "linked" else None


def identity(session: Session, channel: str, chat_id: str) -> Identity | None:
    link = current(session, channel, chat_id)
    if link is None:
        return None
    found = resolve(session, link.business_id, link.person_id)
    if found is None:
        return None
    return Identity(chat_id, link.business_id, link.person_id, *found)


def _forget(session: Session, channel: str, chat_id: str) -> None:
    """Drop what the chat was looking at and its buttons: they belonged to the earlier link."""
    if chat := session.get(ChannelChat, (channel, chat_id)):
        session.delete(chat)
    stmt = select(ChannelButton).where(
        ChannelButton.channel == channel, ChannelButton.chat_id == chat_id
    )
    for button in session.exec(stmt):
        session.delete(button)


def redeem(session: Session, channel: str, code: str, chat_id: str) -> Identity | None:
    """Use a code once. None: unknown, used, expired, or not a sample business. Commits."""
    now = datetime.now(UTC)
    claim = (
        update(LinkCode)
        .where(
            LinkCode.channel == channel,
            LinkCode.code_sha256 == _digest(code),
            LinkCode.used_at.is_(None),
            LinkCode.expires_at > now,
        )
        .values(used_at=now)
    )
    if session.exec(claim).rowcount != 1:  # two chats at once: one wins
        session.rollback()
        return None
    row = session.exec(select(LinkCode).where(LinkCode.code_sha256 == _digest(code))).one()
    if resolve(session, row.business_id, row.person_id) is None:
        session.commit()  # the code is spent either way
        return None
    _forget(session, channel, chat_id)
    session.add(
        ChannelLink(
            channel=channel,
            chat_id=chat_id,
            business_id=row.business_id,
            person_id=row.person_id,
            event="linked",
        )
    )
    session.commit()
    return identity(session, channel, chat_id)


def unlink(session: Session, channel: str, chat_id: str) -> bool:
    """Commits. False if the chat was not linked."""
    link = current(session, channel, chat_id)
    if link is None:
        return False
    _forget(session, channel, chat_id)
    session.add(
        ChannelLink(
            channel=channel,
            chat_id=chat_id,
            business_id=link.business_id,
            person_id=link.person_id,
            event="unlinked",
        )
    )
    session.commit()
    return True


def live(session: Session, channel: str, business_id: str) -> list[ChannelLink]:
    """The chats linked to this business now."""
    stmt = select(ChannelLink).where(ChannelLink.channel == channel).order_by(ChannelLink.id)
    latest = {row.chat_id: row for row in session.exec(stmt)}
    return [r for r in latest.values() if r.event == "linked" and r.business_id == business_id]


def of_person(
    session: Session, channel: str, business_id: str, person_id: str
) -> list[ChannelLink]:
    return [r for r in live(session, channel, business_id) if r.person_id == person_id]
