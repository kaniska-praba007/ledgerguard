"""A synthetic sample business with one person, for tests of the routes that take `client_id`."""

from sqlmodel import Session

from app.db.models import Client, User

TESTER = {"X-Person-Id": "tester"}


def sample_client(session: Session, name: str) -> Client:
    client = Client(name=name, is_sample=True)
    session.add(client)
    session.flush()
    session.add(User(client_id=client.id, name="Tester (synthetic)", slug="tester", role="OWNER"))
    session.flush()
    return client
