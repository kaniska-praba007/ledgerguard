from datetime import date

from fastapi import FastAPI
from fastapi.testclient import TestClient
from sqlmodel import Session, SQLModel, create_engine, select

from app.db.enums import DocType, RuleStatus
from app.db.models import Client, User
from app.main import add_cors, app
from app.rules.base import RuleContext
from app.rules.gstin import check_gstin
from app.rules.packs import load_packs
from app.scripts import seed


def test_rq01_seed_is_idempotent_and_prints_ids_not_the_url(tmp_path, monkeypatch, capsys):
    url = f"sqlite:///{tmp_path / 'seed.db'}"
    eng = create_engine(url)
    SQLModel.metadata.create_all(eng)
    monkeypatch.setenv("SEED_TEST_URL", url)

    assert seed.main(["SEED_TEST_URL"]) == 0
    first = capsys.readouterr().out
    assert seed.main(["SEED_TEST_URL"]) == 0
    assert capsys.readouterr().out == first
    assert "client id" in first and url not in first

    with Session(eng) as s:
        client = s.exec(select(Client)).one()
        users = s.exec(select(User)).all()
        assert sorted(u.role for u in users) == ["ACCOUNTANT", "OWNER", "STAFF"]
        assert {u.client_id for u in users} == {client.id}
        assert "synthetic" in client.name and client.state_code == "29"
        assert client.gstin.startswith("29")
    eng.dispose()

    fields = {"supplier_gstin": {"value": client.gstin, "confidence": 1.0, "uncertain": False}}
    ctx = RuleContext(fields, DocType.INVOICE.value, load_packs(), date.today())
    assert [o.status for o in check_gstin(ctx)] == [RuleStatus.PASS, RuleStatus.PASS]


def test_rq01_seed_reports_a_missing_variable(monkeypatch, capsys):
    monkeypatch.delenv("SEED_TEST_URL", raising=False)
    assert seed.main(["SEED_TEST_URL"]) == 2
    assert "SEED_TEST_URL is not set" in capsys.readouterr().out


def _preflight(target: FastAPI, origin: str) -> str | None:
    r = TestClient(target).options(
        "/health", headers={"Origin": origin, "Access-Control-Request-Method": "POST"}
    )
    return r.headers.get("access-control-allow-origin")


def test_rq01_cors_allows_only_the_configured_origins(monkeypatch):
    monkeypatch.setenv("CORS_ALLOWED_ORIGINS", "https://a.example, https://b.example/")
    target = FastAPI()
    add_cors(target)
    assert _preflight(target, "https://a.example") == "https://a.example"
    assert _preflight(target, "https://b.example") == "https://b.example"
    assert _preflight(target, "http://localhost:3000") is None


def test_rq01_cors_defaults_to_localhost(monkeypatch):
    for value in (None, ""):
        if value is None:
            monkeypatch.delenv("CORS_ALLOWED_ORIGINS", raising=False)
        else:
            monkeypatch.setenv("CORS_ALLOWED_ORIGINS", value)
        target = FastAPI()
        add_cors(target)
        assert _preflight(target, "http://localhost:3000") == "http://localhost:3000"
        assert _preflight(target, "https://other.example") is None
    assert any(m.cls.__name__ == "CORSMiddleware" for m in app.user_middleware)


def test_rq01_cors_allows_only_matching_preview_regex(monkeypatch):
    monkeypatch.setenv("CORS_ALLOWED_ORIGINS", "https://ledgerguard-ai.vercel.app")
    monkeypatch.setenv(
        "CORS_ALLOWED_ORIGIN_REGEX",
        r"^https://ledgerguard-ai-[a-z0-9-]+\.vercel\.app$",
    )
    target = FastAPI()
    add_cors(target)
    preview = "https://ledgerguard-ai-abc123-team.vercel.app"
    branch_alias = "https://ledgerguard-ai-git-feat-80-f01-live-swap-team.vercel.app"
    assert _preflight(target, preview) == preview
    assert _preflight(target, branch_alias) == branch_alias
    assert _preflight(target, "https://ledgerguard-ai.vercel.app") == "https://ledgerguard-ai.vercel.app"
    assert _preflight(target, "https://other-app-abc123.vercel.app") is None
    assert _preflight(target, "https://ledgerguard-ai.evil.vercel.app") is None
