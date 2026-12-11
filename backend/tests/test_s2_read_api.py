"""The read side of the story API (S2 PR 5a): "Why?", the signed-in person, one case, and who
may read what."""

from datetime import date

import pytest
from fastapi.testclient import TestClient
from sqlmodel import select

from app.agents.budget import AgentSettings
from app.agents.card import hash_ok
from app.agents.loop import run_up_to
from app.api.story_routes import get_loop_runtime
from app.db.models import AgentRun, Client, DecisionCard
from app.db.session import get_session
from app.main import app
from app.passports.sample import load_sample
from app.runtime.catch_up import DEMO_MODE_ENV
from app.runtime.local import LocalRuntime
from tests.rule_helpers import PACKS

OWNER = {"X-Person-Id": "ramesh"}
CA = {"X-Person-Id": "prakash"}


@pytest.fixture
def business(session) -> Client:
    client = load_sample(session, PACKS)
    session.commit()
    return client


@pytest.fixture
def api(session, business, monkeypatch):
    monkeypatch.setenv(DEMO_MODE_ENV, "1")
    app.dependency_overrides[get_session] = lambda: session
    app.dependency_overrides[get_loop_runtime] = lambda: LocalRuntime()
    yield TestClient(app)
    app.dependency_overrides.clear()


def month(session, business, day="2026-12-09"):
    run_up_to(session, business, date.fromisoformat(day), PACKS, AgentSettings(), LocalRuntime())


def chase_card(business) -> str:
    return f"dc-{business.id}-2026-11-chase-20261209-1"


def test_k5_why_joins_the_card_with_the_amount_and_message_from_the_audit_log(
    api, session, business
):
    month(session, business)
    view = api.get(f"/api/decisions/{chase_card(business)}", headers=OWNER)
    assert view.status_code == 200, view.text
    view = view.json()
    assert view["agent"] == "RESOLUTION" and view["autonomyLevel"] == "L2"
    assert view["amount"] == "9000.00"
    assert view["message"]["lang"] == "kn" and "0457" in view["message"]["text"]
    assert "33EXNLE3604R2ZA" in view["message"]["factLine"]
    assert view["model"] == {
        "name": "template",
        "promptId": "p-chase-r1-01",
        "promptVersion": 1,
        "runtime": "local",
        "fallback": True,
    }
    assert view["inputs"] == ["case-0457"] and view["verifier"] == "passed"
    # the Explainer, in the owner's language
    assert view["explanation"]["lang"] == "ta" and "0457" in view["explanation"]["text"]
    assert view["explanation"]["templateId"] == "p-why-02"
    assert view["ruleRef"].startswith("gst.timing_windows v")


def test_k5_the_explanation_is_written_once_per_language(api, session, business):
    month(session, business)
    url = f"/api/decisions/{chase_card(business)}"
    first = api.get(url, headers=OWNER).json()
    cards = len(session.exec(select(DecisionCard)).all())
    assert api.get(url, headers=OWNER).json() == first
    assert len(session.exec(select(DecisionCard)).all()) == cards
    english = api.get(url, headers=CA).json()["explanation"]
    assert english["lang"] == "en"
    assert "has not added bill 0457 to their GST filing yet" in english["text"]
    assert len(session.exec(select(DecisionCard)).all()) == cards + 1


def test_k5_decision_cards_route_serves_the_agent_runs_card_as_sealed(api, session, business):
    month(session, business)
    card = api.get(f"/decision-cards/{chase_card(business)}", headers=OWNER)
    assert card.status_code == 200
    card = card.json()
    assert hash_ok(card)
    assert card["model"]["prompt_version"] == "p-chase-r1-01"
    assert card["model"]["runtime"] == "local" and card["model"]["fallback"] is True


def test_s2_why_needs_a_person_of_that_business(api, session, business):
    month(session, business)
    url = f"/api/decisions/{chase_card(business)}"
    assert api.get(url).status_code == 401
    assert api.get(url, headers={"X-Person-Id": "nobody"}).status_code == 401
    assert api.get("/api/decisions/dc-nothing", headers=OWNER).status_code == 404


def test_s2_me_and_language_preference(api, session, business):
    assert api.get("/api/me").status_code == 401
    me = api.get("/api/me", headers=OWNER).json()
    assert me == {
        "person": {"id": "ramesh", "name": "Ramesh", "role": "owner", "lang": "ta"},
        "businessIds": ["sri-murugan"],
        "prefs": {"lang": "ta"},
        "demo": True,
    }
    assert api.put("/api/me/prefs", json={"lang": "en"}, headers=OWNER).status_code == 200
    assert api.get("/api/me", headers=OWNER).json()["prefs"] == {"lang": "en"}
    assert api.get("/api/me", headers=CA).json()["prefs"] == {"lang": "en"}


def test_s2_one_case_is_the_snapshots_case(api):
    snap = api.get("/api/businesses/sri-murugan/snapshot?as_of=2026-12-14", headers=OWNER).json()
    case = api.get("/api/cases/case-0457?as_of=2026-12-14", headers=OWNER).json()
    assert case == next(c for c in snap["cases"] if c["id"] == "case-0457")
    assert api.get("/api/cases/ims-tiles?as_of=2026-12-09", headers=OWNER).status_code == 404


def test_d7_a_snapshot_read_runs_nothing_without_demo_mode(api, session, monkeypatch):
    monkeypatch.delenv(DEMO_MODE_ENV)
    snap = api.get("/api/businesses/sri-murugan/snapshot?as_of=2026-12-14", headers=OWNER)
    assert snap.status_code == 200
    assert session.exec(select(AgentRun)).all() == []
    assert {p["status"] for p in snap.json()["plan"]} == {"due"}


def test_d2_a_real_business_refuses_the_demo_header(api, session):
    session.add(
        Client(name="Real Traders", slug="real-traders", default_filing_frequency="MONTHLY")
    )
    session.commit()
    response = api.get("/api/businesses/real-traders/snapshot", headers=OWNER)
    assert response.status_code == 403
