"""`just verify-audit` and GET /api/audit/verify (K6, NS-29): a tampered event is caught at
exactly that event. Tampering is done with SQL, past the application's own refusal."""

import pytest
from fastapi.testclient import TestClient
from sqlalchemy import create_engine, text
from sqlmodel import Session, SQLModel, select

from app.api.audit_routes import AUDIT_CHECKS
from app.audit import verify
from app.audit.chain import compute_hash, event_fields, verify_all
from app.db.models import AuditEvent, Client
from app.db.session import get_session
from app.main import app
from app.passports.sample import load_sample
from app.rules.packs import load_packs
from app.scripts import audit_tamper


@pytest.fixture
def sample(session):
    load_sample(session, load_packs())
    session.commit()
    return session


@pytest.fixture
def api(sample):
    app.dependency_overrides[get_session] = lambda: sample
    yield TestClient(app)
    app.dependency_overrides.clear()


def _longest(session) -> tuple[str, int]:
    rows = session.exec(select(AuditEvent)).all()
    chains = [r.chain_id for r in rows]
    name = max(sorted(set(chains)), key=chains.count)
    assert chains.count(name) >= 3, "the test needs an event with others before and after it"
    return name, chains.count(name)


def _sql(session, statement: str, **values) -> None:
    session.exec(text(statement).bindparams(**values))
    session.commit()
    session.expire_all()


def _check(api, chain: str) -> dict:
    response = api.get("/api/audit/verify", params={"chain": chain})
    assert response.status_code == 200, response.text
    return response.json()


def test_ns29_untouched_chains_all_verify(sample, api):
    chains, events, breaks = verify_all(sample)
    assert chains > 1 and events > chains and breaks == []
    name, length = _longest(sample)
    assert _check(api, name) == {"chain": name, "ok": True, "events": length}


def test_ns29_one_tampered_event_is_caught_at_exactly_that_event(sample, api):
    name, length = _longest(sample)
    audit_tamper.tamper(sample.get_bind(), name, 2)
    sample.expire_all()
    chains, _, breaks = verify_all(sample)
    assert [(b.chain_id, b.seq, b.reason) for b in breaks] == [(name, 2, "hash_mismatch")]
    got = _check(api, name)
    assert got["ok"] is False and got["events"] == length
    assert got["firstBreak"]["seq"] == 2 and got["firstBreak"]["reason"] == "hash_mismatch"
    assert set(got["firstBreak"]) == {"seq", "eventType", "reason"}  # no payload, no hash


def test_ns29_a_rewritten_hash_is_caught_at_the_next_event(sample):
    name, _ = _longest(sample)
    audit_tamper.tamper(sample.get_bind(), name, 2)
    sample.expire_all()
    where = (AuditEvent.chain_id == name, AuditEvent.seq == 2)
    row = sample.exec(select(AuditEvent).where(*where)).one()
    forged = compute_hash(row.prev_hash, event_fields(row))
    sample.expunge_all()
    _sql(sample, "UPDATE audit_events SET hash = :h WHERE chain_id = :c AND seq = 2",
         h=forged, c=name)  # fmt: skip
    assert [(b.seq, b.reason) for b in verify_all(sample)[2]] == [(3, "previous_hash_mismatch")]


def test_ns29_a_removed_event_is_caught(sample):
    name, _ = _longest(sample)
    _sql(sample, "DELETE FROM audit_events WHERE chain_id = :c AND seq = 2", c=name)
    assert [(b.seq, b.reason) for b in verify_all(sample)[2]] == [(3, "missing_event")]


def test_ns29_a_float_slipped_into_a_payload_is_a_break_not_a_crash(sample):
    name, _ = _longest(sample)
    _sql(sample, """UPDATE audit_events SET payload = '{"x": 1.5}'
                    WHERE chain_id = :c AND seq = 1""", c=name)  # fmt: skip
    assert [(b.seq, b.reason) for b in verify_all(sample)[2]] == [(1, "hash_mismatch")]


def test_audit_api_shows_sample_businesses_only(sample, api):
    name, _ = _longest(sample)
    client = sample.exec(select(Client).where(Client.is_sample)).one()
    client.is_sample = False
    sample.add(client)
    sample.commit()
    hidden = api.get("/api/audit/verify", params={"chain": name})
    absent = api.get("/api/audit/verify", params={"chain": "LG-9999"})
    assert hidden.status_code == absent.status_code == 404
    assert hidden.json() == absent.json()  # one cannot tell them apart


def test_audit_api_is_rate_limited_even_for_chains_that_do_not_exist(api, monkeypatch):
    monkeypatch.setenv(AUDIT_CHECKS.env_var, "2")
    codes = [api.get("/api/audit/verify", params={"chain": "x"}).status_code for _ in range(3)]
    assert codes == [404, 404, 429]


def test_verify_audit_command_names_the_first_broken_link(tmp_path, monkeypatch, capsys):
    url = f"sqlite:///{(tmp_path / 'audit.db').as_posix()}"
    engine = create_engine(url)
    SQLModel.metadata.create_all(engine)
    with Session(engine) as session:
        load_sample(session, load_packs())
        session.commit()
    monkeypatch.setenv("DATABASE_URL", url)
    monkeypatch.setattr("sys.argv", ["verify"])
    assert verify.main() == 0
    assert "OK:" in capsys.readouterr().out
    chain, seq = audit_tamper.tamper(engine)
    assert verify.main() == 1
    out = capsys.readouterr().out
    assert f"BROKEN: chain {chain}, event {seq} " in out and "1 of " in out
    engine.dispose()


def test_tamper_demo_refuses_a_shared_database(monkeypatch, capsys):
    monkeypatch.setenv("DATABASE_URL", "postgresql+psycopg://u:secret@host.invalid/db")
    monkeypatch.setattr("sys.argv", ["audit_tamper"])
    assert audit_tamper.main() == 2
    assert "Refused" in capsys.readouterr().out
