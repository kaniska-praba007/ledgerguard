"""Passport display ids (LG-0001 format). On Postgres they come from the `passport_ref_seq`
sequence via `lg_next_passport_ref()`, so concurrent inserts cannot collide. The ref is also the
audit chain_id, so it must exist before the passport's first audit event."""

from sqlalchemy import text
from sqlmodel import Session, select

from app.db.models import Passport


def format_passport_ref(n: int) -> str:
    """LG-0001 ... LG-9999, then LG-10000 (never truncated)."""
    return f"LG-{n:04d}"


def next_passport_ref(session: Session) -> str:
    if session.get_bind().dialect.name == "postgresql":
        return session.execute(text("SELECT lg_next_passport_ref()")).scalar_one()
    # SQLite (unit tests only; single writer): max numeric suffix + 1
    refs = session.exec(select(Passport.ref)).all()
    return format_passport_ref(max((int(r.removeprefix("LG-")) for r in refs), default=0) + 1)
