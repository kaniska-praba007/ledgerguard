"""Who may touch a business's data, until real sign-in exists (decision D2, docs/permissions.md).

A person is chosen with the demo header `X-Person-Id`. It is accepted only for sample businesses;
every other business answers 403, whatever is sent.
"""

from typing import Annotated

from fastapi import Depends, Header, HTTPException
from sqlmodel import Session, select

from app.db.models import Client, User
from app.db.session import get_session
from app.passports.people import signed_in

SessionDep = Annotated[Session, Depends(get_session)]
SAMPLE_ONLY = "demo sign-in is accepted only for sample businesses"

PersonHeader = Annotated[
    str | None,
    Header(
        alias="X-Person-Id",
        description="Demo sign-in (decision D2): a person slug. Sample businesses only.",
    ),
]


def sample_person(session: Session, client: Client, person_id: str | None) -> User:
    """The person of this business named by the header. 410: a retired demo copy. 403: not a
    sample business. 401: the header names nobody here."""
    if client.retired_at:
        raise HTTPException(status_code=410, detail="this demo copy has been retired")
    if not client.is_sample:
        raise HTTPException(status_code=403, detail=SAMPLE_ONLY)
    user = None
    if person_id:
        stmt = select(User).where(User.client_id == client.id, User.slug == person_id)
        user = session.exec(stmt).first()
    if user is None:
        raise HTTPException(status_code=401, detail="X-Person-Id must name a person here")
    return user


def require_signed_in(session: Session, person_id: str | None) -> tuple[Client, User]:
    """For routes that name no business: the header must name a person of a sample business."""
    found = signed_in(session, person_id) if person_id else None
    if found is None:
        raise HTTPException(status_code=401, detail="X-Person-Id must name a demo person")
    return found


def signed_client(client_id: int, session: SessionDep, x_person_id: PersonHeader = None) -> Client:
    """For the routes that take `client_id`: that business, if the caller is a person of it."""
    client = session.get(Client, client_id)
    if client is None:
        raise HTTPException(status_code=404, detail="client not found")
    sample_person(session, client, x_person_id)
    return client
