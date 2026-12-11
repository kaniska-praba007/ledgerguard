"""S2 PR 9a: GSTIN providers on synthetic fixtures, and the guards in front of them. No network."""

import json
from pathlib import Path

import httpx
import pytest
from fastapi.testclient import TestClient
from sqlmodel import Session, select

from app.api.gstin_routes import get_gstin_provider
from app.api.models.gstin import GstinCheckIn
from app.db.models import GstinLookup, User
from app.db.session import get_session
from app.gstin_verify.live import LiveProvider
from app.gstin_verify.offline import check_offline
from app.gstin_verify.port import NotInTestData, ProviderUnavailable
from app.gstin_verify.sandbox import BASE_URL, SandboxProvider
from app.gstin_verify.service import check_gstin_for
from app.gstin_verify.settings import GstinSettings, provider_from_env
from app.gstin_verify.synthetic import LOOKS_LIKE, gstins_in_repo, synthetic_gstins
from app.main import app
from app.rules.gstin import FORMAT_PACK, luhn_mod_n_check_character
from app.rules.packs import REPO_ROOT
from tests.rule_helpers import PACKS
from tests.s2_helpers import OUR_GSTIN, business

FIXTURES = Path(__file__).parent / "fixtures" / "gstin"
CONSENT = "gstin-consent-1"
LIVE_URL = "https://provider.invalid/gstin"


def _unlisted(serial: int) -> str:
    """A well-formed GSTIN that is not on the synthetic list, so the live path accepts it. Put
    together at run time, so that it is written nowhere in the repo."""
    algo = PACKS.versions(FORMAT_PACK)[-1].value["checksum_algorithm"]
    payload = "33" + "ZZZZZ" + f"{serial:04d}" + "Z" + "1Z"
    return payload + luhn_mod_n_check_character(payload, algo)


def _body(name: str, gstin: str) -> dict:
    return json.loads((FIXTURES / name).read_text("utf-8").replace("{GSTIN}", gstin))


class Recorded:
    """An HTTP client that answers from fixtures and remembers what was asked."""

    def __init__(self, answer=None, status: int = 200, error: Exception | None = None) -> None:
        self.answer, self.status, self.error = answer, status, error
        self.requests: list[httpx.Request] = []
        self.client = httpx.Client(transport=httpx.MockTransport(self._handle))

    def _handle(self, request: httpx.Request) -> httpx.Response:
        if request.url.path == "/authenticate":
            return httpx.Response(200, json=_body("sandbox_auth.json", ""))
        self.requests.append(request)
        if self.error:
            raise self.error
        gstin = json.loads(request.content)["gstin"]
        body = _body(self.answer, gstin) if self.answer else {}
        return httpx.Response(self.status, json=body)


def sandbox(answer="sandbox_found.json", **kwargs) -> tuple[SandboxProvider, Recorded]:
    recorded = Recorded(answer, **kwargs)
    return SandboxProvider("test-key", "test-secret", recorded.client), recorded


def live(answer="live_found.json", **kwargs) -> tuple[LiveProvider, Recorded]:
    recorded = Recorded(answer, **kwargs)
    return LiveProvider(LIVE_URL, "provider-key", recorded.client), recorded


def ask(session, client, provider, gstin, *, consent=CONSENT, cap=10):
    person = session.exec(select(User).where(User.client_id == client.id)).first()
    body = GstinCheckIn(
        business_id=client.slug, gstin=gstin, subject="own_business", consent_id=consent
    )
    settings = GstinSettings(provider.source if provider else "offline", cap)
    return check_gstin_for(session, client, person, body, PACKS, settings, provider)


# ---------- The adapters ----------


def test_sandbox_found_is_labelled_test():
    provider, recorded = sandbox()
    found = provider.lookup(OUR_GSTIN)
    assert provider.source == "test"
    assert found.legal_name == "SYNTHETIC TRADERS PRIVATE LIMITED"
    assert found.registration_status == "Active" and found.state_name == "Tamil Nadu"
    request = recorded.requests[0]
    assert str(request.url).startswith(BASE_URL)  # never the live host
    assert request.headers["authorization"] == "synthetic-token"  # no "Bearer"


def test_sandbox_cancelled_and_no_records():
    assert sandbox("sandbox_cancelled.json")[0].lookup(OUR_GSTIN).registration_status == "Cancelled"
    assert sandbox("sandbox_no_records.json")[0].lookup(OUR_GSTIN) is None


def test_sandbox_404_means_not_in_its_test_data():
    with pytest.raises(NotInTestData):
        sandbox(None, status=404)[0].lookup(OUR_GSTIN)


@pytest.mark.parametrize("make", [sandbox, live])
@pytest.mark.parametrize(
    "kwargs",
    [
        {"status": 401},
        {"status": 429},
        {"status": 503},
        {"error": httpx.ConnectTimeout("timed out")},
        {},  # 200 with nothing usable in it
    ],
)
def test_a_provider_failure_is_unavailable_and_names_no_gstin(make, kwargs):
    provider, _ = make(None, **kwargs)
    with pytest.raises(ProviderUnavailable) as raised:
        provider.lookup(OUR_GSTIN)
    assert OUR_GSTIN not in str(raised.value)


def test_an_answer_about_another_gstin_is_refused():
    recorded = Recorded()
    recorded.client = httpx.Client(
        transport=httpx.MockTransport(
            lambda r: httpx.Response(200, json=_body("live_found.json", _unlisted(2)))
        )
    )
    with pytest.raises(ProviderUnavailable):
        LiveProvider(LIVE_URL, "k", recorded.client).lookup(_unlisted(1))


# ---------- Off unless asked for ----------


def test_nothing_is_set_up_unless_the_environment_says_so(monkeypatch):
    for name in ("GSTIN_PROVIDER", "GSTIN_LIVE_DAILY_CAP"):
        monkeypatch.delenv(name, raising=False)
    monkeypatch.setenv("GSTIN_PROVIDER_KEY", "k")
    monkeypatch.setenv("GSTIN_PROVIDER_URL", LIVE_URL)
    assert provider_from_env() is None
    assert GstinSettings.from_env() == GstinSettings("offline", 5)
    monkeypatch.setenv("GSTIN_PROVIDER", "live")
    assert provider_from_env().source == "live"
    monkeypatch.delenv("GSTIN_PROVIDER_URL")
    assert provider_from_env() is None  # no address, no call
    monkeypatch.setenv("GSTIN_PROVIDER", "lvie")
    with pytest.raises(ValueError):
        GstinSettings.from_env()


# ---------- Never send synthetic GSTINs live ----------


def test_every_synthetic_gstin_in_the_repo_is_listed():
    missing = gstins_in_repo(REPO_ROOT) - synthetic_gstins()
    assert not missing, f"run `just gstin-synthetic-list`; not listed: {sorted(missing)}"
    assert OUR_GSTIN in synthetic_gstins()
    assert not LOOKS_LIKE.search((FIXTURES / "live_found.json").read_text("utf-8"))


def test_synthetic_gstin_never_reaches_live(session):
    provider, recorded = live()
    real = business(session, sample=False)
    out = ask(session, real, provider, OUR_GSTIN)
    assert (out.source, out.reason) == ("offline", "sample_data")
    assert recorded.requests == []


def test_a_sample_business_never_reaches_live(session):
    provider, recorded = live()
    out = ask(session, business(session), provider, _unlisted(1))
    assert out.reason == "sample_data" and recorded.requests == []


def test_a_real_business_never_reaches_the_test_service(session):
    provider, recorded = sandbox()
    out = ask(session, business(session, sample=False), provider, _unlisted(1))
    assert out.reason == "offline_only" and recorded.requests == []


# ---------- Consent, cache, cap ----------


@pytest.mark.parametrize("consent", [None, "gstin-consent-0"])
def test_no_live_lookup_without_the_current_consent(session, consent):
    provider, recorded = live()
    real = business(session, sample=False)
    out = ask(session, real, provider, _unlisted(1), consent=consent)
    assert (out.source, out.reason) == ("offline", "consent_needed")
    assert out.consent_notice.id == CONSENT and "\n" not in out.consent_notice.text
    assert recorded.requests == [] and session.exec(select(GstinLookup)).all() == []


def test_a_live_lookup_records_who_agreed_and_when(session):
    provider, _ = live()
    real = business(session, sample=False)
    out = ask(session, real, provider, _unlisted(1))
    assert (out.source, out.outcome, out.cached) == ("live", "found", False)
    assert out.legal_name == "SYNTHETIC TRADERS PRIVATE LIMITED" and out.reason is None
    row = session.exec(select(GstinLookup)).one()
    assert row.consent_id == CONSENT and row.requested_by and row.checked_at
    assert row.client_id == real.id


def test_only_the_agreed_fields_are_stored():
    assert set(GstinLookup.model_fields) == {
        "id", "client_id", "gstin", "source", "subject", "outcome", "legal_name", "trade_name",
        "state_name", "registration_status", "requested_by", "consent_id", "checked_at",
    }  # fmt: skip


def test_the_cache_answers_first(session):
    provider, recorded = live()
    real = business(session, sample=False)
    ask(session, real, provider, _unlisted(1))
    again = ask(session, real, provider, _unlisted(1), consent=None, cap=0)
    assert again.cached and again.source == "live" and again.outcome == "found"
    assert len(recorded.requests) == 1


def test_a_not_found_answer_is_cached_and_a_failure_is_not(session):
    client = business(session)
    provider, recorded = sandbox("sandbox_no_records.json")
    assert ask(session, client, provider, OUR_GSTIN).outcome == "not_found"
    assert ask(session, client, provider, OUR_GSTIN).cached
    failing, calls = sandbox(None, status=503)
    other = _unlisted(3)
    for _ in range(2):
        assert ask(session, client, failing, other).reason == "provider_unavailable"
    assert len(recorded.requests) == 1 and len(calls.requests) == 2


def test_every_live_call_counts_towards_the_daily_cap(session):
    real = business(session, sample=False)
    failing, calls = live(None, status=503)
    assert ask(session, real, failing, _unlisted(1), cap=2).reason == "provider_unavailable"
    working, recorded = live()
    assert ask(session, real, working, _unlisted(2), cap=2).outcome == "found"
    assert ask(session, real, working, _unlisted(3), cap=2).reason == "daily_limit_reached"
    assert len(calls.requests) + len(recorded.requests) == 2


def test_the_daily_cap_defaults_to_five_and_zero_means_none(monkeypatch):
    monkeypatch.delenv("GSTIN_LIVE_DAILY_CAP", raising=False)
    assert GstinSettings.from_env().live_daily_cap == 5
    monkeypatch.setenv("GSTIN_LIVE_DAILY_CAP", "")
    assert GstinSettings.from_env().live_daily_cap == 5
    monkeypatch.setenv("GSTIN_LIVE_DAILY_CAP", "0")
    assert GstinSettings.from_env().live_daily_cap == 0


def test_a_cap_of_zero_means_no_live_calls(session):
    provider, recorded = live()
    out = ask(session, business(session, sample=False), provider, _unlisted(1), cap=0)
    assert out.reason == "daily_limit_reached" and recorded.requests == []


def test_a_badly_formed_gstin_is_not_sent(session):
    provider, recorded = sandbox()
    assert ask(session, business(session), provider, "33ABC").reason == "bad_format"
    assert recorded.requests == []


def test_a_wrong_check_character_is_still_looked_up(session):
    """Our check algorithm is UNVERIFIED, so the provider is the better witness."""
    wrong = OUR_GSTIN[:-1] + "B"
    assert check_offline(wrong, PACKS, PACKS.settings_date()).check_digit_ok is False
    provider, recorded = sandbox()
    out = ask(session, business(session), provider, wrong)
    assert out.source == "test" and out.check_digit_ok is False and len(recorded.requests) == 1


# ---------- Through the endpoint ----------


def test_the_endpoint_returns_the_provider_answer_labelled_test(engine):
    def override():
        with Session(engine) as s:
            yield s

    with Session(engine) as s:
        business(s)
    app.dependency_overrides[get_session] = override
    app.dependency_overrides[get_gstin_provider] = lambda: sandbox()[0]
    try:
        response = TestClient(app).post(
            "/api/gstin/check",
            json={"businessId": "sri-murugan", "gstin": OUR_GSTIN, "subject": "own_business"},
            headers={"X-Person-Id": "ramesh"},
        )
    finally:
        app.dependency_overrides.clear()
    body = response.json()
    assert response.status_code == 200, response.text
    assert body["source"] == "test" and body["tradeName"] == "Synthetic Traders"
