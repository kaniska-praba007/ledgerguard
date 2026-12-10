"""Which business an id in the story API means. A sample business exists as numbered copies
(`sri-murugan-run-3`); the plain id (`sri-murugan`) means the newest one. A retired copy is refused,
though its rows stay: audit history is never deleted."""

from sqlmodel import Session, select

from app.db.models import Client


def find_business(session: Session, business_id: str) -> Client | None:
    exact = session.exec(select(Client).where(Client.slug == business_id)).first()
    if exact is not None:
        return None if exact.retired_at else exact
    newest = (
        select(Client)
        .where(Client.sample_of == business_id, Client.retired_at.is_(None))
        .order_by(Client.copy_no.desc())
    )
    return session.exec(newest).first()
