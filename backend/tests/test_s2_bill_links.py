"""The signed link to an uploaded bill's image. All data is synthetic."""

from datetime import date

import pytest
from fastapi.testclient import TestClient
from sqlalchemy import create_engine, update
from sqlalchemy.pool import StaticPool
from sqlmodel import Session, SQLModel

from app import logsafe
from app.db.models import Client, Document
from app.db.session import get_session
from app.main import app
from app.passports import bill_links
from app.passports.sample import load_sample
from app.passports.snapshot import build_snapshot
from tests.rule_helpers import PACKS

NOW = 1_800_000_000.0


@pytest.fixture
def world(monkeypatch):
    monkeypatch.setenv("SUPPLIER_LINK_SECRET", "test-link-secret")
    monkeypatch.setenv("PUBLIC_API_URL", "https://api.example/")
    monkeypatch.delenv("RENDER_EXTERNAL_URL", raising=False)
    monkeypatch.setattr(bill_links.time, "time", lambda: NOW)
    engine = create_engine(
        "sqlite://", connect_args={"check_same_thread": False}, poolclass=StaticPool
    )
    SQLModel.metadata.create_all(engine)
    with Session(engine) as session:
        client = load_sample(session, PACKS)
        session.commit()

        def override():
            with Session(engine) as s:
                yield s

        app.dependency_overrides[get_session] = override
        yield TestClient(app), session, session.get(Client, client.id)
    app.dependency_overrides.clear()
    engine.dispose()


def uploaded_image_url(session: Session, client: Client) -> str:
    """The sample's bills are web pages; mark them uploaded, as a user's own bill is."""
    # plain SQL, only to set the test up: the app never edits a document
    mine = update(Document).where(Document.client_id == client.id)
    session.execute(mine.values(badge="USER_UPLOADED"))
    session.commit()
    return build_snapshot(session, client, date(2026, 12, 9), PACKS).bills[0].image_url


def test_k5_snapshot_link_loads_the_original_without_a_header(world):
    http, session, client = world
    url = uploaded_image_url(session, client)
    assert url.startswith("https://api.example/bill-images/")
    response = http.get(url.removeprefix("https://api.example"))
    assert response.status_code == 200
    document = session.get(Document, int(url.rsplit("/", 1)[1].split(".")[0]))
    assert response.headers["X-Document-SHA256"] == document.sha256


def test_k5_a_changed_link_loads_nothing(world):
    http, session, client = world
    token = uploaded_image_url(session, client).rsplit("/", 1)[1]
    document, expires, signature = token.split(".")
    for forged in (
        f"{int(document) + 1}.{expires}.{signature}",  # another bill
        f"{document}.{int(expires) + 900}.{signature}",  # a later expiry
        f"{document}.{expires}.{'0' * 32}",
        "nonsense",
    ):
        assert http.get(f"/bill-images/{forged}").status_code == 404, forged


def test_k5_a_link_stops_working_when_it_expires(world, monkeypatch):
    http, session, client = world
    token = uploaded_image_url(session, client).rsplit("/", 1)[1]
    expires = int(token.split(".")[1])
    assert bill_links.STEP_SECONDS < expires - NOW <= 2 * bill_links.STEP_SECONDS
    monkeypatch.setattr(bill_links.time, "time", lambda: float(expires))
    assert http.get(f"/bill-images/{token}").status_code == 410


def test_k5_without_a_secret_no_link_is_made_or_accepted(world, monkeypatch):
    http, session, client = world
    token = uploaded_image_url(session, client).rsplit("/", 1)[1]
    monkeypatch.delenv("SUPPLIER_LINK_SECRET")
    assert uploaded_image_url(session, client).endswith("/file")
    assert http.get(f"/bill-images/{token}").status_code == 503


def test_k6_the_access_log_does_not_keep_the_link():
    assert logsafe.redact("GET /bill-images/7.1800.abc HTTP/1.1") == (
        "GET /bill-images/<redacted> HTTP/1.1"
    )
