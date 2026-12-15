"""docs/permissions.md is the table of who may call what. This calls every route as every kind of
caller and compares the answer with the table. A route without a row, or a row without a route,
fails. All data is synthetic."""

import io
import re
import sqlite3
from datetime import date
from pathlib import Path

import httpx
import pytest
from alembic.script import ScriptDirectory
from fastapi.routing import APIRoute
from fastapi.testclient import TestClient
from sqlalchemy import create_engine, text
from sqlalchemy.pool import StaticPool
from sqlmodel import Session, SQLModel, select

import app.main as main_module
from app.agents.budget import AgentSettings
from app.agents.loop import run_up_to
from app.api.health_routes import get_model_probe
from app.api.routes import get_runtime
from app.api.story_routes import get_loop_runtime
from app.channels.deps import get_telegram, get_web_speech
from app.channels.telegram import SECRET_HEADER, TelegramAdapter, TelegramConfig
from app.db.models import Client, DecisionCard, Passport, User
from app.db.session import get_session
from app.main import app
from app.passports import bill_links, supplier_page
from app.passports.sample import load_sample
from app.ratelimit import limiter
from app.runtime.local import LocalRuntime
from app.scripts.migrate import alembic_config
from app.uploads import store_upload
from tests.rule_helpers import PACKS

DOC = Path(__file__).resolve().parents[2] / "docs" / "permissions.md"
COLUMNS = (
    "owner",
    "bookkeeper",
    "ca",
    "family",
    "supplier link",
    "anonymous",
    "non-sample",
    "run token",
    "webhook secret",
)
PEOPLE = {"owner": "ramesh", "bookkeeper": "lakshmi", "ca": "prakash", "family": "karthik"}
RUN_TOKEN, HOOK_SECRET = "test-run-token", "test-hook-secret"
DAY = "2026-12-09"


def _prepare(session: Session, client: Client) -> dict:
    """One business with a month run, an uploaded bill and a supplier link."""
    run_up_to(session, client, date.fromisoformat(DAY), PACKS, AgentSettings(), LocalRuntime())
    document, _ = store_upload(
        session,
        client_id=client.id,
        data=b"\xff\xd8synthetic-bill-%d" % client.id,
        filename="bill.jpg",
        mime="image/jpeg",
        received_on=date(2026, 12, 1),
    )
    session.commit()
    stmt = select(Passport).where(Passport.client_id == client.id)
    passport = session.exec(stmt.where(Passport.external_ref == "case-0457")).one()
    card = f"dc-{client.id}-2026-11-chase-20261209-1"
    assert session.get(DecisionCard, card)
    return {
        "client": client.id,
        "business": client.slug,
        "document": document.id,
        "passport": passport.ref,
        "decision": card,
        "token": supplier_page.token_for(client, passport, 1),
        "gstin": client.gstin,
        "image": bill_links.token_for(client, document.id),
    }


@pytest.fixture(scope="module")
def template():
    """(a database to copy, the ids in the sample business, the ids in the real one)."""
    with pytest.MonkeyPatch.context() as patch:
        patch.setenv("SUPPLIER_LINK_SECRET", "test-link-secret")
        raw = sqlite3.connect(":memory:", check_same_thread=False)
        engine = create_engine("sqlite://", creator=lambda: raw, poolclass=StaticPool)
        SQLModel.metadata.create_all(engine)
        head = ScriptDirectory.from_config(alembic_config()).get_current_head()
        with engine.begin() as connection:  # as a migrated database has it
            connection.execute(text("CREATE TABLE alembic_version (version_num VARCHAR(32))"))
            connection.execute(text("INSERT INTO alembic_version VALUES (:head)"), {"head": head})
        with Session(engine) as session:
            other = load_sample(session, PACKS)
            session.commit()
            real = _prepare(session, other)
            # the same data, now a real business with people of its own
            other = session.get(Client, real["client"])
            other.is_sample, other.slug, other.sample_of = False, "real-co", None
            real["business"] = "real-co"
            for user in session.exec(select(User).where(User.client_id == other.id)):
                user.slug = f"real-{user.slug}"
                session.add(user)
            session.add(other)
            session.commit()
            # the link is signed over the business's id, which just changed
            stmt = select(Passport).where(Passport.ref == real["passport"])
            real["token"] = supplier_page.token_for(other, session.exec(stmt).one(), 1)
            real["image"] = bill_links.token_for(other, real["document"])
            sample_client = load_sample(session, PACKS)
            session.commit()
            sample = _prepare(session, sample_client)
    yield raw, sample, real
    engine.dispose()


class _NoReader:
    name = "none"

    def __getattr__(self, name):
        raise RuntimeError("no model in this test")


@pytest.fixture
def world(template, monkeypatch):
    raw, sample, real = template
    for name, value in {
        "SUPPLIER_LINK_SECRET": "test-link-secret",
        "AGENT_RUN_TOKEN": RUN_TOKEN,
        "DEMO_MODE": "1",
    }.items():
        monkeypatch.setenv(name, value)
    for name in ("GEMINI_API_KEY", "GSTIN_PROVIDER"):
        monkeypatch.delenv(name, raising=False)
    telegram = TelegramAdapter(
        TelegramConfig("123:test-token", HOOK_SECRET, "test_bot"),
        httpx.Client(
            transport=httpx.MockTransport(
                lambda _: httpx.Response(200, json={"ok": True, "result": {}})
            )
        ),
    )
    engines = []

    def fresh() -> None:
        """A new copy of the database, so no call sees what an earlier one changed."""
        copy = sqlite3.connect(":memory:", check_same_thread=False)
        raw.backup(copy)
        engine = create_engine("sqlite://", creator=lambda: copy, poolclass=StaticPool)
        engines.append(engine)

        def session():
            with Session(engine) as s:
                yield s

        app.dependency_overrides[get_session] = session
        limiter.reset()

    app.dependency_overrides[get_loop_runtime] = lambda: LocalRuntime()
    app.dependency_overrides[get_runtime] = lambda: _NoReader()
    app.dependency_overrides[get_telegram] = lambda: telegram
    app.dependency_overrides[get_model_probe] = lambda: lambda key, model: True
    class _FakeWebSpeech:
        name = "fake-gemini"

        def transcribe(
            self,
            audio: bytes,
            *,
            filename: str = "voice.ogg",
            mime: str = "audio/ogg",
            lang: str = "en",
        ) -> str:
            return "How much do I pay?"

        def synthesize(
            self, text: str, *, lang: str = "en", codec: str = "wav"
        ) -> tuple[bytes, str]:
            return b"RIFF\x00\x00\x00\x00WAVEfmt ", "audio/wav"

    app.dependency_overrides[get_web_speech] = lambda: _FakeWebSpeech()
    yield TestClient(app, raise_server_exceptions=False), fresh, sample, real
    app.dependency_overrides.clear()
    for engine in engines:
        engine.dispose()


def _request(route: str, b: dict, column: str) -> dict:
    """The request each route gets, aimed at business `b`."""
    client = {"params": {"client_id": b["client"]}}
    day = {"params": {"as_of": DAY}}
    doc = f"/documents/{b['document']}"
    business = f"/api/businesses/{b['business']}"
    # only a caller who holds the link has the token
    token = b["token"] if column in ("supplier link", "non-sample") else "1.1.guess"
    # an image link comes from the business's snapshot, so only its people have one
    signed_in = column in PEOPLE or column == "non-sample"
    image = b["image"] if signed_in else b["token"] if column == "supplier link" else "1.9.guess"
    table = {
        "GET /bill-images/{token}": {"url": f"/bill-images/{image}"},
        "POST /documents": {
            **client,
            "files": [("files", ("n.jpg", io.BytesIO(b"\xff\xd8new"), "image/jpeg"))],
        },
        "GET /documents": client,
        "GET /documents/{document_id}": {"url": doc, **client},
        "GET /documents/{document_id}/file": {"url": f"{doc}/file", **client},
        "GET /documents/{document_id}/extractions": {"url": f"{doc}/extractions", **client},
        "POST /documents/{document_id}/process": {"url": f"{doc}/process", **client},
        "GET /documents/{document_id}/results": {"url": f"{doc}/results", **client},
        "GET /passports": {},
        "GET /passports/{ref}": {"url": f"/passports/{b['passport']}"},
        "GET /passports/{ref}/lineage": {"url": f"/passports/{b['passport']}/lineage"},
        "GET /passports/{ref}/approvals": {"url": f"/passports/{b['passport']}/approvals"},
        "GET /decision-cards/{decision_id}": {"url": f"/decision-cards/{b['decision']}"},
        "GET /api/me": {},
        "PUT /api/me/prefs": {"json": {"lang": "en"}},
        "GET /api/businesses/{business_id}/snapshot": {"url": f"{business}/snapshot", **day},
        "GET /api/cases/{case_id}": {"url": "/api/cases/case-0457", **day},
        "GET /api/decisions/{decision_id}": {"url": f"/api/decisions/{b['decision']}"},
        "POST /api/businesses/{business_id}/actions": {
            "url": f"{business}/actions",
            "json": {"type": "message_opened", "caseId": "case-0457", "round": 1, "lang": "en"},
            **day,
        },
        "POST /api/businesses/{business_id}/imports": {
            "url": f"{business}/imports",
            "params": {"kind": "GSTR_2B", "period": "2026-11"},
            "files": {"file": ("x.json", io.BytesIO(b"{}"), "application/json")},
        },
        "GET /api/businesses/{business_id}/figures/{period}/trace": {
            "url": f"{business}/figures/2026-11/trace",
            **day,
        },
        "GET /api/agents": {},
        "POST /api/agent-runs/tick": {},
        "POST /api/businesses/{business_id}/runs": {"url": f"{business}/runs", **day},
        "GET /api/cases/{case_id}/supplier-link": {"url": "/api/cases/case-0457/supplier-link"},
        "GET /api/supplier-responses/{token}": {"url": f"/api/supplier-responses/{token}"},
        "POST /api/supplier-responses/{token}": {
            "url": f"/api/supplier-responses/{token}",
            "json": {"choice": "added"},
            **day,
        },
        "POST /api/businesses/{business_id}/demo/reset": {"url": f"{business}/demo/reset"},
        "POST /api/gstin/check": {
            "json": {"businessId": b["business"], "gstin": b["gstin"], "subject": "own_business"}
        },
        "GET /api/me/channels": {},
        "POST /api/me/channels/telegram/link": {},
        "DELETE /api/me/channels/{channel}": {"url": "/api/me/channels/telegram"},
        "POST /api/businesses/{business_id}/ask": {
            "url": f"{business}/ask",
            "json": {"question": "How much do I have to pay?"},
            **day,
        },
        "POST /api/businesses/{business_id}/ask/stream": {
            "url": f"{business}/ask/stream",
            "json": {"question": "How much do I have to pay?"},
            **day,
        },
        "POST /api/voice/transcribe": {
            "files": {"file": ("q.ogg", io.BytesIO(b"OggS\x00\x02test"), "audio/ogg")},
        },
        "POST /api/voice/synthesize": {
            "json": {"text": "Tax to pay is ₹31,600.", "lang": "en"},
        },
        "POST /api/channels/telegram/webhook": {"json": {"update_id": 1}},
        "GET /api/audit/verify": {"params": {"chain": f"period:{b['client']}:2026-11"}},
        "GET /health": {},
        "GET /health/deep": {},
    }
    method, path = route.split(" ", 1)
    request = {"method": method, "url": path, **table[route]}
    headers = {}
    if column in PEOPLE:
        headers["X-Person-Id"] = PEOPLE[column]
    elif column == "non-sample":
        headers["X-Person-Id"] = "real-ramesh"
    elif column == "supplier link":  # the link's token, offered everywhere it could go
        headers = {"X-Person-Id": b["token"], "Authorization": f"Bearer {b['token']}"}
    elif column == "run token":
        headers["Authorization"] = f"Bearer {RUN_TOKEN}"
    elif column == "webhook secret":
        headers[SECRET_HEADER] = HOOK_SECRET
    if route == "GET /bill-images/{token}":
        headers = {}  # as a browser's <img> asks: the link is all there is
    return {**request, "headers": headers}


def app_routes() -> set[str]:
    """Every route the app serves, found from the routers so that a hidden one counts too."""
    routers = [v for k, v in vars(main_module).items() if k == "router" or k.endswith("_router")]
    found = [r for router in routers for r in router.routes]
    found += [r for r in app.routes if isinstance(r, APIRoute)]
    listed = {f"{m} {r.path}" for r in found if isinstance(r, APIRoute) for m in r.methods}
    spec = app.openapi()["paths"]
    published = {f"{m.upper()} {path}" for path, ops in spec.items() for m in ops}
    assert published <= listed, "a router is missing from this test"
    return listed


def table() -> dict[str, dict[str, str]]:
    rows = {}
    for line in DOC.read_text("utf-8").splitlines():
        cells = [c.strip() for c in line.strip().strip("|").split("|")]
        if match := re.fullmatch(r"`((?:GET|POST|PUT|DELETE) /\S*)`", cells[0]):
            rows[match[1]] = dict(zip(COLUMNS, cells[1:], strict=True))
    return rows


def answers(world, route: str) -> dict[str, str]:
    http, fresh, sample, real = world
    got = {}
    for column in COLUMNS:
        fresh()
        business = real if column == "non-sample" else sample
        got[column] = str(http.request(**_request(route, business, column)).status_code)
    return got


def test_pr11_every_route_has_a_row_and_every_row_a_route():
    assert set(table()) == app_routes()


@pytest.mark.parametrize("route", sorted(app_routes()))
def test_pr11_route_answers_each_caller_as_the_table_says(world, route):
    assert answers(world, route) == table()[route]


# Open on purpose: no business data (health, the agent list) or a yes/no on a sample chain.
OPEN = {"GET /health", "GET /health/deep", "GET /api/agents", "GET /api/audit/verify"}


def test_pr11_nothing_else_is_open_to_a_stranger_or_a_real_business():
    """Reads the table itself, so a row cannot be edited to leave a route open unnoticed."""
    served = {"200", "201", "202", "501"}
    for route, row in table().items():
        if route in OPEN:
            continue
        assert row["anonymous"] not in served, route
        assert row["non-sample"] not in served, route
