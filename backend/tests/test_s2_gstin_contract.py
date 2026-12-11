"""S2 PR 9.0: POST /api/gstin/check, its guards and its offline answer. Synthetic GSTINs."""

import pytest
from fastapi.testclient import TestClient
from sqlmodel import Session

from app.db.models import Client
from app.db.session import get_session
from app.main import app
from tests.rule_helpers import field
from tests.s2_helpers import NANDI, OUR_GSTIN, business, store_bill

# NANDI with its last character changed, so the check character no longer matches
WRONG_DIGIT = NANDI[:-1] + ("A" if NANDI[-1] != "A" else "B")


@pytest.fixture
def api(engine):
    def override():
        with Session(engine) as s:
            yield s

    app.dependency_overrides[get_session] = override
    with Session(engine) as s:
        business(s)
        business(s, sample=False)
    yield TestClient(app, raise_server_exceptions=False)
    app.dependency_overrides.clear()


def _check(api, gstin=OUR_GSTIN, person="ramesh", business_id="sri-murugan", **body):
    return api.post(
        "/api/gstin/check",
        json={"businessId": business_id, "gstin": gstin, "subject": "own_business", **body},
        headers={"X-Person-Id": person} if person else {},
    )


def _bill(engine, gstin: str, business_id: int = 1) -> int:
    with Session(engine) as s:
        client = s.get(Client, business_id)
        return store_bill(s, client, {"supplier_gstin": field(gstin)}).id


def test_ns10_offline_check_has_state_but_no_legal_name(api):
    response = _check(api, gstin=f"  {OUR_GSTIN.lower()} ")
    assert response.status_code == 200, response.text
    body = response.json()
    assert body["gstin"] == OUR_GSTIN
    assert body["source"] == "offline" and body["outcome"] == "not_checked"
    assert body["reason"] == "offline_only" and body["cached"] is False
    assert body["formatOk"] is True and body["checkDigitOk"] is True
    assert body["stateCode"] == "33" and body["stateName"] == "TAMIL NADU"
    assert not {"legalName", "tradeName", "registrationStatus", "consentNotice"} & set(body)


def test_ns10_a_wrong_check_character_is_reported(api):
    body = _check(api, gstin=WRONG_DIGIT).json()
    assert body["formatOk"] is True and body["checkDigitOk"] is False


@pytest.mark.parametrize("gstin", ["33ABC", "33EXNLE3604R2Z!", "00EXNLE3604R2ZA"])
def test_ns10_bad_format_is_answered_not_looked_up(api, gstin):
    body = _check(api, gstin=gstin).json()
    assert body["formatOk"] is False and body["reason"] == "bad_format"
    assert "stateName" not in body


@pytest.mark.parametrize(
    ("person", "business_id", "status"),
    [
        (None, "sri-murugan", 401),
        ("nobody", "sri-murugan", 401),
        ("ramesh", "real-co", 403),  # the demo header never signs in to a real business
        ("ramesh", "no-such", 404),
    ],
)
def test_gstin_check_needs_a_signed_in_person(api, person, business_id, status):
    assert _check(api, person=person, business_id=business_id).status_code == status


def test_gstin_check_accepts_the_supplier_gstin_on_an_uploaded_bill(api, engine):
    document = _bill(engine, NANDI)
    response = _check(api, gstin=NANDI, subject="supplier_on_bill", documentId=document)
    assert response.status_code == 200, response.text


def test_gstin_check_refuses_any_other_supplier_gstin(api, engine):
    mine, theirs = _bill(engine, NANDI), _bill(engine, NANDI, business_id=2)
    supplier = {"subject": "supplier_on_bill"}
    assert _check(api, gstin=NANDI, **supplier).status_code == 422  # no bill named
    assert _check(api, gstin=WRONG_DIGIT, documentId=mine, **supplier).status_code == 422
    assert _check(api, gstin=NANDI, documentId=theirs, **supplier).status_code == 404


def test_gstin_check_is_limited_per_person(api, monkeypatch):
    monkeypatch.setenv("RATE_LIMIT_GSTIN_PER_HOUR", "2")
    monkeypatch.setenv("RENDER", "1")  # so each call can come from its own address

    def call(person, ip):
        return api.post(
            "/api/gstin/check",
            json={"businessId": "sri-murugan", "gstin": OUR_GSTIN, "subject": "own_business"},
            headers={"X-Person-Id": person, "CF-Connecting-IP": ip},
        ).status_code

    assert [call("ramesh", f"10.0.0.{n}") for n in range(3)] == [200, 200, 429]
    assert call("lakshmi", "10.0.0.9") == 200


@pytest.mark.parametrize(
    ("pincode", "matches"),
    [("635109", True), ("560001", False)],  # Hosur is in Tamil Nadu (33); Bengaluru is not
)
def test_gstin_check_compares_the_address_state(api, pincode, matches):
    got = _check(api, pincode=pincode).json()
    assert got["stateCode"] == "33" and got["addressMatches"] is matches


@pytest.mark.parametrize("body", [{}, {"pincode": "999999"}])
def test_gstin_check_says_nothing_about_an_address_it_cannot_place(api, body):
    assert "addressMatches" not in _check(api, **body).json()


@pytest.mark.parametrize("pincode", ["63510", "ABCDEF", "035109"])
def test_gstin_check_refuses_a_pincode_that_is_not_one(api, pincode):
    assert _check(api, pincode=pincode).status_code == 422


def test_gstin_check_rejects_unknown_keys(api):
    assert _check(api, surprise="x").status_code == 422


def test_gstin_check_is_in_openapi():
    spec = TestClient(app).get("/openapi.json").json()
    assert "/api/gstin/check" in spec["paths"]
    assert {"GstinCheckIn", "GstinCheckOut"} <= set(spec["components"]["schemas"])
