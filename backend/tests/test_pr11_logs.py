"""No secret, token, GSTIN or file content may reach a log, on the happy paths or the failing ones.
Everything is captured at DEBUG. All values are synthetic markers."""

import io
import logging

import httpx
import pytest
from fastapi.testclient import TestClient
from sqlmodel import select

from app import logsafe
from app.api.gstin_routes import get_gstin_providers
from app.api.routes import get_runtime
from app.api.story_routes import get_loop_runtime
from app.channels.deps import get_telegram
from app.channels.telegram import SECRET_HEADER, TelegramAdapter, TelegramConfig
from app.db.models import Passport
from app.db.session import get_session
from app.gstin_verify.gstinapi import GstinApiProvider
from app.gstin_verify.port import ProviderUnavailable
from app.gstin_verify.sandbox import SandboxProvider
from app.main import app
from app.passports import supplier_page
from app.passports.sample import load_sample
from app.runtime.local import LocalRuntime
from tests.rule_helpers import PACKS

OWNER = {"X-Person-Id": "ramesh"}
CONTENT = "SECRET-BILL-CONTENT-7f3a"
SECRETS = {
    "SUPPLIER_LINK_SECRET": "marker-link-secret",
    "AGENT_RUN_TOKEN": "marker-run-token",
    "GEMINI_API_KEY": "marker-gemini-key",
    "GROQ_API_KEY": "marker-groq-key",
    "LYZR_API_KEY": "marker-lyzr-key",
    "GSTIN_SANDBOX_API_KEY": "key_test_marker",
    "GSTIN_SANDBOX_API_SECRET": "marker-sandbox-secret",
    "GSTIN_FALLBACK_PROVIDER_KEY": "marker-fallback-key",
    "TELEGRAM_BOT_TOKEN": "123456:marker-bot-token",
    "TELEGRAM_WEBHOOK_SECRET": "marker-hook-secret",
}


class _FailingReader:
    """Fails the way a real reader can: with the bill's text and the key in the message."""

    name = "failing"

    def __getattr__(self, name):
        raise ValueError(f"could not parse {CONTENT} with {SECRETS['GEMINI_API_KEY']}")


def _failing_http() -> httpx.Client:
    return httpx.Client(transport=httpx.MockTransport(lambda _: httpx.Response(500, text=CONTENT)))


@pytest.fixture
def world(session, monkeypatch):
    for name, value in SECRETS.items():
        monkeypatch.setenv(name, value)
    monkeypatch.setenv("DEMO_MODE", "1")
    business = load_sample(session, PACKS)
    session.commit()
    telegram = TelegramAdapter(
        TelegramConfig(
            SECRETS["TELEGRAM_BOT_TOKEN"], SECRETS["TELEGRAM_WEBHOOK_SECRET"], "test_bot"
        ),
        _failing_http(),
    )
    sandbox = SandboxProvider(
        SECRETS["GSTIN_SANDBOX_API_KEY"], SECRETS["GSTIN_SANDBOX_API_SECRET"], _failing_http()
    )
    app.dependency_overrides.update(
        {
            get_session: lambda: session,
            get_loop_runtime: lambda: LocalRuntime(),
            get_runtime: lambda: _FailingReader(),
            get_telegram: lambda: telegram,
            get_gstin_providers: lambda: [sandbox],
        }
    )
    yield TestClient(app, raise_server_exceptions=False), business
    app.dependency_overrides.clear()


def _everything(caplog, capsys) -> str:
    formatter = logging.Formatter("%(name)s %(message)s")  # includes any traceback
    out = capsys.readouterr()
    lines = [formatter.format(r) for r in caplog.records]
    # the test's own client logs the URLs it calls; the server's access log is tested below
    lines = [line for line in lines if "http://testserver" not in line]
    return "\n".join([*lines, out.out, out.err])


def test_pr11_nothing_secret_is_logged(world, session, caplog, capsys):
    http, business = world
    caplog.set_level(logging.DEBUG)
    day = {"as_of": "2026-12-09"}
    base = f"/api/businesses/{business.slug}"

    # a bill that cannot be read
    files = [("files", ("bill.jpg", io.BytesIO(CONTENT.encode()), "image/jpeg"))]
    owned = {"client_id": business.id}
    uploaded = http.post("/documents", params=owned, files=files, headers=OWNER)
    doc = uploaded.json()["items"][0]["document"]["id"]
    assert http.post(f"/documents/{doc}/process", params=owned, headers=OWNER).status_code == 202
    # a government file that is not one
    bad = {"file": ("x.json", io.BytesIO(CONTENT.encode()), "application/json")}
    kind = {"kind": "GSTR_2B", "period": "2026-11"}
    http.post(f"{base}/imports", params=kind, files=bad, headers={"X-Person-Id": "lakshmi"})
    # the month, with and without the token
    http.get(f"{base}/snapshot", params=day, headers=OWNER)
    token = {"Authorization": f"Bearer {SECRETS['AGENT_RUN_TOKEN']}"}
    assert http.post("/api/agent-runs/tick", headers=token).status_code == 200
    http.post("/api/agent-runs/tick", headers={"Authorization": "Bearer wrong"})
    # a GSTIN check whose provider is down
    check = {"businessId": business.slug, "gstin": business.gstin, "subject": "own_business"}
    assert http.post("/api/gstin/check", json=check, headers=OWNER).status_code == 200
    with pytest.raises(ProviderUnavailable):  # this provider takes the GSTIN in the URL
        GstinApiProvider(SECRETS["GSTIN_FALLBACK_PROVIDER_KEY"], _failing_http()).lookup(
            business.gstin
        )
    # the supplier's link
    stmt = select(Passport).where(Passport.external_ref == "case-0457")
    link = supplier_page.token_for(business, session.exec(stmt).one(), 1)
    assert http.get(f"/api/supplier-responses/{link}").status_code == 200
    reply = {"choice": "added", "note": CONTENT}
    sent = http.post(f"/api/supplier-responses/{link}", json=reply, params=day)
    assert sent.status_code == 200, sent.text
    # Telegram: an update the bot cannot answer, and one without the secret
    update = {"update_id": 7, "message": {"chat": {"id": 1, "type": "private"}, "text": "/help"}}
    hook = {SECRET_HEADER: SECRETS["TELEGRAM_WEBHOOK_SECRET"]}
    assert http.post("/api/channels/telegram/webhook", json=update, headers=hook).status_code == 200
    http.post("/api/channels/telegram/webhook", json=update)

    logged = _everything(caplog, capsys)
    assert "processing document" in logged, "the failure path was not reached"
    forbidden = {**SECRETS, "file content": CONTENT, "GSTIN": business.gstin, "link": link}
    leaked = [name for name, value in forbidden.items() if value in logged]
    assert not leaked, f"logged: {leaked}"


def test_pr11_the_access_log_hides_the_supplier_token_and_gstins(caplog):
    logsafe.install()
    access = logging.getLogger("uvicorn.access")
    caplog.set_level(logging.INFO, logger="uvicorn.access")
    access.addHandler(caplog.handler)
    try:
        for path in ("/api/supplier-responses/12.1.abcdef", "/x?gstin=33EXNLE3604R2ZA"):
            access.info('%s - "%s %s HTTP/%s" %d', "1.2.3.4:5", "GET", path, "1.1", 200)
    finally:
        access.removeHandler(caplog.handler)
    text = caplog.text
    assert "/supplier-responses/<redacted>" in text and "gstin=<gstin>" in text
    assert "abcdef" not in text and "33EXNLE3604R2ZA" not in text
