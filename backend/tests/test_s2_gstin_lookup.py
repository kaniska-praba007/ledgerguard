"""S2 PR 9a: GSTIN providers on synthetic fixtures, and the guards in front of them. No network."""

import json
from pathlib import Path

import httpx
import pytest
from fastapi import HTTPException
from fastapi.testclient import TestClient
from sqlmodel import Session, select

from app.api.gstin_routes import get_gstin_providers
from app.api.models.gstin import GstinCheckIn
from app.audit.chain import verify_all
from app.db.models import AuditEvent, GstinLookup, User
from app.db.session import get_session
from app.gstin_verify.gstinapi import BASE_URL as GSTINAPI_URL
from app.gstin_verify.gstinapi import GstinApiProvider
from app.gstin_verify.offline import check_offline
from app.gstin_verify.port import NotInTestData, ProviderUnavailable
from app.gstin_verify.sandbox import LIVE_URL, TEST_URL, SandboxProvider
from app.gstin_verify.service import check_gstin_for
from app.gstin_verify.settings import GstinSettings, providers_from_env
from app.gstin_verify.synthetic import LOOKS_LIKE, gstins_in_repo, synthetic_gstins
from app.main import app
from app.rules.gstin import FORMAT_PACK, luhn_mod_n_check_character
from app.rules.packs import REPO_ROOT
from tests.rule_helpers import PACKS
from tests.s2_helpers import OUR_GSTIN, business

FIXTURES = Path(__file__).parent / "fixtures" / "gstin"
CONSENT = "gstin-consent-2:gstinapi.in"
BOTH = "gstin-consent-2:sandbox+gstinapi.in"


def onboarding(session):
    """A real (not sample) business that has not saved its GSTIN yet."""
    client = business(session, sample=False)
    client.gstin = None
    session.add(client)
    session.commit()
    return client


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
        asked = request.content
        gstin = json.loads(asked)["gstin"] if asked else request.url.path.rsplit("/", 1)[1]
        body = _body(self.answer, gstin) if self.answer else {}
        return httpx.Response(self.status, json=body)


def sandbox(answer="sandbox_found.json", **kwargs) -> tuple[SandboxProvider, Recorded]:
    recorded = Recorded(answer, **kwargs)
    return SandboxProvider("test-key", "test-secret", recorded.client), recorded


def live(answer="gstinapi_found.json", **kwargs) -> tuple[GstinApiProvider, Recorded]:
    recorded = Recorded(answer, **kwargs)
    return GstinApiProvider("provider-key", recorded.client), recorded


def sandbox_live(answer="sandbox_found.json", **kwargs) -> tuple[SandboxProvider, Recorded]:
    recorded = Recorded(answer, **kwargs)
    return SandboxProvider("key_live_x", "secret", recorded.client), recorded


def ask(session, client, provider, gstin, *, consent=CONSENT, cap=10):
    providers = provider if isinstance(provider, list) else [provider] if provider else []
    person = session.exec(select(User).where(User.client_id == client.id)).first()
    body = GstinCheckIn(
        business_id=client.slug, gstin=gstin, subject="own_business", consent_id=consent
    )
    settings = GstinSettings("live" if providers else "offline", cap)
    return check_gstin_for(session, client, person, body, PACKS, settings, providers)


# ---------- The adapters ----------


def test_sandbox_found_is_labelled_test():
    provider, recorded = sandbox()
    found = provider.lookup(OUR_GSTIN)
    assert provider.source == "test"
    assert found.legal_name == "SYNTHETIC TRADERS PRIVATE LIMITED"
    assert found.registration_status == "Active" and found.state_name == "Tamil Nadu"
    request = recorded.requests[0]
    assert str(request.url).startswith(TEST_URL)  # a test key never reaches the live host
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
            lambda r: httpx.Response(200, json=_body("gstinapi_found.json", _unlisted(2)))
        )
    )
    with pytest.raises(ProviderUnavailable):
        GstinApiProvider("k", recorded.client).lookup(_unlisted(1))


# ---------- Off unless asked for ----------


KEYS = (
    "GSTIN_PROVIDER", "GSTIN_LIVE_DAILY_CAP", "GSTIN_PROVIDER_KEY", "GSTIN_SANDBOX_API_KEY",
    "GSTIN_SANDBOX_API_SECRET", "GSTIN_FALLBACK_PROVIDER_KEY",
)  # fmt: skip


def _chain() -> list[tuple[str, str]]:
    return [(type(p).__name__, p.source) for p in providers_from_env()]


def test_nothing_is_set_up_unless_the_environment_says_so(monkeypatch):
    for name in KEYS:
        monkeypatch.delenv(name, raising=False)
    monkeypatch.setenv("GSTIN_SANDBOX_API_KEY", "key_live_x")
    monkeypatch.setenv("GSTIN_SANDBOX_API_SECRET", "s")
    monkeypatch.setenv("GSTIN_FALLBACK_PROVIDER_KEY", "gak_x")
    assert providers_from_env() == []  # keys alone switch nothing on
    assert GstinSettings.from_env() == GstinSettings("offline", 5)
    monkeypatch.setenv("GSTIN_PROVIDER", "lvie")
    with pytest.raises(ValueError):
        GstinSettings.from_env()


def test_sandbox_comes_first_and_its_key_says_whether_it_is_live(monkeypatch):
    for name in KEYS:
        monkeypatch.delenv(name, raising=False)
    monkeypatch.setenv("GSTIN_PROVIDER", "sandbox")
    assert providers_from_env() == []  # no keys, no call
    monkeypatch.setenv("GSTIN_FALLBACK_PROVIDER_KEY", "gak_x")
    assert _chain() == [("GstinApiProvider", "live")]
    monkeypatch.setenv("GSTIN_SANDBOX_API_KEY", "key_test_x")
    monkeypatch.setenv("GSTIN_SANDBOX_API_SECRET", "s")
    assert _chain() == [("SandboxProvider", "test"), ("GstinApiProvider", "live")]
    monkeypatch.setenv("GSTIN_SANDBOX_API_KEY", "key_live_x")
    assert _chain() == [("SandboxProvider", "live"), ("GstinApiProvider", "live")]
    monkeypatch.delenv("GSTIN_SANDBOX_API_KEY")
    monkeypatch.setenv("GSTIN_PROVIDER_KEY", "key_live_y")  # the Sandbox key's other name
    assert _chain()[0] == ("SandboxProvider", "live")


def test_a_live_sandbox_key_uses_the_live_host():
    provider, recorded = sandbox_live()
    assert provider.lookup(_unlisted(1)).registration_status == "Active"
    assert str(recorded.requests[0].url).startswith(LIVE_URL)


def test_gstinapi_request_and_what_is_kept():
    provider, recorded = live()
    found = provider.lookup(_unlisted(1))
    request = recorded.requests[0]
    assert request.method == "GET"
    assert str(request.url) == f"{GSTINAPI_URL}/v1/gstin/{_unlisted(1)}"
    assert request.headers["x-api-key"] == "provider-key"
    assert found.legal_name == "SYNTHETIC TRADERS PRIVATE LIMITED"
    assert "ADDRESS" not in repr(found)
    assert live(None, status=404)[0].lookup(_unlisted(1)) is None


# ---------- The fallback ----------


def test_the_fallback_is_not_asked_when_sandbox_answers(session):
    first, a = sandbox_live()
    second, b = live()
    out = ask(session, onboarding(session), [first, second], _unlisted(1), consent=BOTH)
    assert (out.source, out.outcome) == ("live", "found")
    assert len(a.requests) == 1 and b.requests == []


def test_the_fallback_answers_when_sandbox_does_not_and_both_calls_count(session):
    first, a = sandbox_live(None, status=503)
    second, b = live()
    real = onboarding(session)
    out = ask(session, real, [first, second], _unlisted(1), consent=BOTH, cap=2)
    assert (out.source, out.outcome) == ("live", "found")
    assert len(a.requests) == len(b.requests) == 1
    assert (
        ask(session, real, [first, second], _unlisted(2), consent=BOTH, cap=2).reason
        == "daily_limit_reached"
    )
    again = ask(session, real, [first, second], _unlisted(1), consent=BOTH, cap=2)
    assert again.cached and len(b.requests) == 1  # the cache comes first


def test_when_neither_answers_the_check_is_offline(session):
    providers = [sandbox_live(None, status=503)[0], live(None, status=502)[0]]
    out = ask(session, onboarding(session), providers, _unlisted(1), consent=BOTH)
    assert (out.source, out.reason) == ("offline", "provider_unavailable")
    assert out.format_ok and out.state_code == "33"


def test_sample_data_is_never_passed_on_to_the_live_fallback(session):
    first, a = sandbox(None, status=404)
    second, b = live()
    out = ask(session, business(session), [first, second], OUR_GSTIN)
    assert (out.source, out.reason) == ("offline", "not_in_test_data")
    assert len(a.requests) == 1 and b.requests == []


# ---------- Consent names the service; only their own GSTINs; the audit event ----------


def _events(session) -> list[dict]:
    stmt = select(AuditEvent).where(AuditEvent.event_type == "GSTIN_CHECKED")
    return [e.payload for e in session.exec(stmt.order_by(AuditEvent.seq))]


def test_the_consent_line_names_who_will_be_asked(session):
    real = onboarding(session)
    alone = ask(session, real, live()[0], _unlisted(1), consent=None).consent_notice
    assert alone.id == CONSENT and "gstinapi.in" in alone.text and "Sandbox" not in alone.text
    chain = [sandbox_live()[0], live()[0]]
    both = ask(session, real, chain, _unlisted(1), consent=None).consent_notice
    assert both.id == BOTH
    assert "Sandbox (sandbox.co.in), or if that does not answer, gstinapi.in" in both.text
    # agreeing to Sandbox and gstinapi.in is not what was asked when only one is set up
    assert ask(session, real, live()[0], _unlisted(1), consent=BOTH).reason == "consent_needed"


def test_a_live_lookup_of_someone_elses_gstin_as_your_own_is_refused(session):
    provider, recorded = live()
    saved = business(session, sample=False)  # has saved its own GSTIN
    with pytest.raises(HTTPException) as raised:
        ask(session, saved, provider, _unlisted(1))
    assert raised.value.status_code == 422 and recorded.requests == []


def test_the_audit_event_says_which_service_answered(session):
    real = onboarding(session)
    chain = [sandbox_live(None, status=503)[0], live()[0]]
    ask(session, real, chain, _unlisted(1), consent=BOTH)
    ask(session, real, chain, _unlisted(1), consent=BOTH)  # from the cache
    ask(session, real, sandbox_live()[0], _unlisted(2), consent="gstin-consent-2:sandbox")
    ask(session, real, None, _unlisted(3))
    got = _events(session)
    assert [e["service"] for e in got] == ["gstinapi.in", "gstinapi.in", "sandbox", "offline"]
    assert [e["sent_to"] for e in got] == [["sandbox", "gstinapi.in"], [], ["sandbox"], []]
    assert [e["source"] for e in got] == ["live", "live", "live", "offline"]
    assert _unlisted(1) not in repr(got) and "SYNTHETIC TRADERS" not in repr(got)
    assert verify_all(session)[2] == []


# ---------- Never send synthetic GSTINs live ----------


def test_every_synthetic_gstin_in_the_repo_is_listed():
    missing = gstins_in_repo(REPO_ROOT) - synthetic_gstins()
    assert not missing, f"run `just gstin-synthetic-list`; not listed: {sorted(missing)}"
    assert OUR_GSTIN in synthetic_gstins()
    assert not LOOKS_LIKE.search((FIXTURES / "gstinapi_found.json").read_text("utf-8"))


def test_synthetic_gstin_never_reaches_live(session):
    provider, recorded = live()
    real = onboarding(session)
    out = ask(session, real, provider, OUR_GSTIN)
    assert (out.source, out.reason) == ("offline", "sample_data")
    assert recorded.requests == []


def test_a_sample_business_never_reaches_live(session):
    provider, recorded = live()
    out = ask(session, business(session), provider, _unlisted(1))
    assert out.reason == "sample_data" and recorded.requests == []


def test_a_real_business_never_reaches_the_test_service(session):
    provider, recorded = sandbox()
    out = ask(session, onboarding(session), provider, _unlisted(1))
    assert out.reason == "offline_only" and recorded.requests == []


# ---------- Consent, cache, cap ----------


@pytest.mark.parametrize("consent", [None, "gstin-consent-1"])
def test_no_live_lookup_without_the_current_consent(session, consent):
    provider, recorded = live()
    real = onboarding(session)
    out = ask(session, real, provider, _unlisted(1), consent=consent)
    assert (out.source, out.reason) == ("offline", "consent_needed")
    assert out.consent_notice.id == CONSENT and "\n" not in out.consent_notice.text
    assert recorded.requests == [] and session.exec(select(GstinLookup)).all() == []


def test_a_live_lookup_records_who_agreed_and_when(session):
    provider, _ = live()
    real = onboarding(session)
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
    real = onboarding(session)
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
    real = onboarding(session)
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
    out = ask(session, onboarding(session), provider, _unlisted(1), cap=0)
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
    app.dependency_overrides[get_gstin_providers] = lambda: [sandbox()[0]]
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
