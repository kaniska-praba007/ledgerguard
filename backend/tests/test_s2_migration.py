"""Migrations 0002 and 0003 (S2): upgrade with data in place, and the new triggers."""

from datetime import date

import pytest
from alembic.config import Config
from sqlalchemy import create_engine, inspect, text
from sqlalchemy.exc import DBAPIError
from sqlmodel import Session

from alembic import command
from app.agents.budget import AgentSettings
from app.agents.loop import run_up_to
from app.passports.month import build_month
from app.passports.sample import load_sample
from app.rules.packs import load_packs
from app.runtime.local import LocalRuntime
from app.scripts import migrate
from tests.test_s0_migration import BACKEND

SEED = (
    "INSERT INTO clients (id, name, default_filing_frequency) VALUES (1, 'c', 'UNKNOWN')",
    "INSERT INTO users (id, client_id, name, role) VALUES (1, 1, 'u', 'OWNER')",
    "INSERT INTO passports (id, ref, client_id, type, state, version, attempt_count, opened_at)"
    " VALUES (1, 'LG-0001', 1, 'TIMING', 'OPEN', 1, 0, CURRENT_TIMESTAMP)",
)
OLD_SNAPSHOT = (
    "INSERT INTO gstr2b_snapshots (client_id, as_of, sha256, source_filename, imported_at)"
    " VALUES (1, CURRENT_TIMESTAMP, 'x', 'f', CURRENT_TIMESTAMP)"
)


def _config(url: str) -> Config:
    cfg = Config(str(BACKEND / "alembic.ini"))
    cfg.set_main_option("script_location", str(BACKEND / "alembic"))
    cfg.set_main_option("sqlalchemy.url", url)
    return cfg


def _at_0001(url: str, monkeypatch, *extra: str):
    monkeypatch.setenv("DATABASE_URL", url)
    command.upgrade(_config(url), "0001")
    engine = create_engine(url)
    with engine.begin() as c:
        for statement in (*SEED, *extra):
            c.execute(text(statement))
    return engine


def _upgrade_keeps_rows(url: str, monkeypatch):
    engine = _at_0001(url, monkeypatch)
    command.upgrade(_config(url), "head")
    with engine.begin() as c:
        assert c.execute(text("SELECT is_sample FROM clients")).scalar_one() in (False, 0)
        assert c.execute(text("SELECT ref FROM passports")).scalar_one() == "LG-0001"
        c.execute(text("UPDATE users SET role = 'BOOKKEEPER'"))
        c.execute(text("UPDATE passports SET type = 'RATE_MISMATCH'"))
    assert "gstr2b_snapshots" not in inspect(engine).get_table_names()
    return engine


def test_s2_migration_upgrades_0001_data_and_downgrades_again(tmp_path, monkeypatch):
    url = f"sqlite:///{tmp_path / 'up.db'}"
    engine = _upgrade_keeps_rows(url, monkeypatch)
    with engine.begin() as c:  # values 0001 does not allow must go before downgrading
        c.execute(text("UPDATE users SET role = 'OWNER'"))
        c.execute(text("UPDATE passports SET type = 'TIMING'"))
    command.downgrade(_config(url), "0001")
    assert "gstr2b_snapshots" in inspect(engine).get_table_names()
    command.upgrade(_config(url), "head")


def test_s2_migration_refuses_to_drop_a_snapshot_that_exists(tmp_path, monkeypatch):
    url = f"sqlite:///{tmp_path / 'keep.db'}"
    engine = _at_0001(url, monkeypatch, OLD_SNAPSHOT)
    with pytest.raises(RuntimeError, match="gstr2b_snapshots holds rows"):
        command.upgrade(_config(url), "head")
    with engine.connect() as c:
        assert c.execute(text("SELECT count(*) FROM gstr2b_snapshots")).scalar_one() == 1


def test_s2_postgres_upgrade_and_import_tables_are_append_only(pg_url, monkeypatch):
    with create_engine(pg_url).begin() as c:
        c.execute(text("DROP SCHEMA public CASCADE; CREATE SCHEMA public"))
    engine = _upgrade_keeps_rows(pg_url, monkeypatch)
    with engine.begin() as c:
        c.execute(
            text(
                "INSERT INTO documents (id, client_id, sha256, mime, size, original_filename,"
                " storage_backend, storage_key, content, channel, uploaded_at) VALUES (1, 1,"
                " repeat('a',64), 'text/plain', 1, 'f', 'POSTGRES', 'k', decode('00','hex'),"
                " 'web', now())"
            )
        )
        c.execute(
            text(
                "INSERT INTO extractions (id, document_id, version, doc_type, fields,"
                " model_name, prompt_version, created_at)"
                " VALUES (1, 1, 1, 'INVOICE', '{}', 'm', 'p', now())"
            )
        )
        c.execute(
            text(
                "INSERT INTO import_batches (id, client_id, kind, period, as_of, received_on,"
                " sha256, original_filename, size, content, badge, record_count, findings,"
                " imported_at) VALUES (1, 1, 'GSTR_2B', '2026-11', now(), now(), repeat('b',64),"
                " 'f', 1, decode('00','hex'), 'SAMPLE', 1, '[]', now())"
            )
        )
        c.execute(
            text(
                "INSERT INTO return_records (id, batch_id, section, supplier_gstin, invoice_no,"
                " invoice_no_normalised, invoice_date, taxable, igst, cgst, sgst, cess,"
                " ims_action) VALUES (1, 1, 'B2B', 'g', '1', '1', now(), 1, 0, 0, 0, 0, 'NONE')"
            )
        )
        c.execute(
            text(
                "INSERT INTO sales_records (id, batch_id, period, taxable, igst, cgst, sgst)"
                " VALUES (1, 1, '2026-11', 1, 0, 0, 0)"
            )
        )
        c.execute(
            text(
                "INSERT INTO matches (id, client_id, return_record_id, document_id,"
                " extraction_id, tier, keys, differences, run_id, created_at)"
                " VALUES (1, 1, 1, 1, 1, 'EXACT', '{}', '{}', 'r', now())"
            )
        )
    for table in ("import_batches", "return_records", "sales_records", "matches"):
        for statement in (f"UPDATE {table} SET id = id", f"DELETE FROM {table}"):
            with pytest.raises(DBAPIError, match="append-only"), engine.begin() as c:
                c.execute(text(statement))


ORIGINAL_ROW = (
    "INSERT INTO originals (sha256, size, content, created_at)"
    " VALUES ('{sha}', 1, {byte}, CURRENT_TIMESTAMP)"
)
SHARED_DOCUMENT = (
    "INSERT INTO documents (client_id, sha256, mime, size, original_filename, storage_backend,"
    " storage_key, channel, uploaded_at, received_on) VALUES (1, '{sha}', 'text/html', 1, 'f',"
    " 'SHARED', '{sha}', 'sample', CURRENT_TIMESTAMP, '2026-11-30')"
)


def test_s2_migration_0003_adds_shared_originals_and_keeps_them(tmp_path, monkeypatch):
    url = f"sqlite:///{tmp_path / 'shared.db'}"
    engine = _upgrade_keeps_rows(url, monkeypatch)
    with engine.begin() as c:
        c.execute(text(ORIGINAL_ROW.format(sha="c" * 64, byte="x'00'")))
        c.execute(text(SHARED_DOCUMENT.format(sha="c" * 64)))  # no bytes of its own
    with pytest.raises(RuntimeError, match="originals holds rows"):
        command.downgrade(_config(url), "0002")


def test_s2_postgres_originals_are_append_only(pg_url, monkeypatch):
    with create_engine(pg_url).begin() as c:
        c.execute(text("DROP SCHEMA public CASCADE; CREATE SCHEMA public"))
    engine = _upgrade_keeps_rows(pg_url, monkeypatch)
    with engine.begin() as c:
        c.execute(text(ORIGINAL_ROW.format(sha="c" * 64, byte="decode('00','hex')")))
        c.execute(text(SHARED_DOCUMENT.format(sha="c" * 64)))
    for statement in ("UPDATE originals SET size = 2", "DELETE FROM originals"):
        with pytest.raises(DBAPIError, match="append-only"), engine.begin() as c:
            c.execute(text(statement))


def test_s2_postgres_sample_business_loads(pg_url, monkeypatch):
    with create_engine(pg_url).begin() as c:
        c.execute(text("DROP SCHEMA public CASCADE; CREATE SCHEMA public"))
    monkeypatch.setenv("DATABASE_URL", pg_url)
    command.upgrade(_config(pg_url), "head")
    packs = load_packs()
    with Session(create_engine(pg_url)) as session:
        for _ in range(2):
            client = load_sample(session, packs)
            session.commit()
        month = build_month(session, client, "2026-11", date(2026, 12, 14), packs)
    assert (month.credit_confirmed.value, month.to_pay.value) == (59000, 31600)


def test_s2_postgres_the_sample_month_runs(pg_url, monkeypatch):
    """The loop on Postgres, which checks the foreign keys that SQLite lets pass."""
    with create_engine(pg_url).begin() as c:
        c.execute(text("DROP SCHEMA public CASCADE; CREATE SCHEMA public"))
    monkeypatch.setenv("DATABASE_URL", pg_url)
    command.upgrade(_config(pg_url), "head")
    packs = load_packs()
    with Session(create_engine(pg_url)) as session:
        client = load_sample(session, packs)
        session.commit()
        args = (client, date(2027, 1, 14), packs, AgentSettings(), LocalRuntime())
        first = run_up_to(session, *args)
        assert first.ran and {r.status for r in first.ran} == {"DONE"}
        assert run_up_to(session, *args).ran == []


AGENT_RUN = (
    "INSERT INTO agent_runs (id, client_id, period, kind, trigger_ref, due_on, ran_on, runtime,"
    " status, decision_ids, result, created_at) VALUES ({id}, 1, '2026-11', 'CHASE', '',"
    " '2026-12-09', '2026-12-09', 'local', 'DONE', '[]', '{{}}', CURRENT_TIMESTAMP)"
)
MODEL_CALL = (
    "INSERT INTO model_calls (id, client_id, period, run_kind, agent_id, decision_id, prompt_id,"
    " prompt_version, prompt_sha256, provider, model, input_sha256, tokens_in, tokens_out,"
    " outcome, created_at)"
    " VALUES (1, 1, '2026-11', 'CHASE', 'chaser', 'd', 'p', 1, 's', 'x', 'm', 'h', 1, 1, 'OK',"
    " CURRENT_TIMESTAMP)"
)


def test_s2_migration_0004_a_run_happens_once_and_the_record_is_kept(tmp_path, monkeypatch):
    url = f"sqlite:///{tmp_path / 'agents.db'}"
    engine = _upgrade_keeps_rows(url, monkeypatch)
    with engine.begin() as c:
        c.execute(text(AGENT_RUN.format(id=1)))
        c.execute(text(MODEL_CALL))
    with pytest.raises(DBAPIError, match="(?i)unique"), engine.begin() as c:
        c.execute(text(AGENT_RUN.format(id=2)))
    with pytest.raises(RuntimeError, match="agent_runs holds rows"):
        command.downgrade(_config(url), "0003")


def test_s2_postgres_agent_tables_are_append_only(pg_url, monkeypatch):
    with create_engine(pg_url).begin() as c:
        c.execute(text("DROP SCHEMA public CASCADE; CREATE SCHEMA public"))
    engine = _upgrade_keeps_rows(pg_url, monkeypatch)
    with engine.begin() as c:
        c.execute(text(AGENT_RUN.format(id=1)))
        c.execute(text(MODEL_CALL))
    for table in ("agent_runs", "model_calls"):
        for statement in (f"UPDATE {table} SET id = id", f"DELETE FROM {table}"):
            with pytest.raises(DBAPIError, match="append-only"), engine.begin() as c:
                c.execute(text(statement))


def test_s2_postgres_startup_migrates_behind_a_lock(pg_url, monkeypatch, capsys):
    with create_engine(pg_url).begin() as c:
        c.execute(text("DROP SCHEMA public CASCADE; CREATE SCHEMA public"))
    engine = _at_0001(pg_url, monkeypatch)
    monkeypatch.delenv("MIGRATION_DATABASE_URL", raising=False)
    assert migrate.main() == 0
    assert "done, 0001 ->" in capsys.readouterr().out
    assert migrate.main() == 0
    assert "nothing to run" in capsys.readouterr().out
    engine.dispose()


LEARNED_RULE = (
    "INSERT INTO learned_rules (id, client_id, rule_key, version, title, scope, effect, pattern,"
    " changes_tax_outcome, status, effective_on, proposed_on, proposed_from, decision_id,"
    " created_at) VALUES (1, 1, 'numbering:g', 1, 't', 's', 'e', '{}', false, 'proposed', now(),"
    " now(), 'a-1', 'dc-1', now())"
)


def test_s2_postgres_learned_rules_are_append_only_and_need_a_person(pg_url, monkeypatch):
    with create_engine(pg_url).begin() as c:
        c.execute(text("DROP SCHEMA public CASCADE; CREATE SCHEMA public"))
    engine = _upgrade_keeps_rows(pg_url, monkeypatch)
    with engine.begin() as c:
        c.execute(text(LEARNED_RULE))
    for statement in ("UPDATE learned_rules SET version = 2", "DELETE FROM learned_rules"):
        with pytest.raises(DBAPIError, match="append-only"), engine.begin() as c:
            c.execute(text(statement))
    nobody = LEARNED_RULE.replace("(1, 1,", "(2, 1,").replace("'proposed'", "'active'")
    with pytest.raises(DBAPIError, match="ck_learned_rules_active"), engine.begin() as c:
        c.execute(text(nobody.replace("'numbering:g'", "'numbering:h'")))


def test_s3_postgres_channel_links_are_append_only(pg_url, monkeypatch):
    with create_engine(pg_url).begin() as c:
        c.execute(text("DROP SCHEMA public CASCADE; CREATE SCHEMA public"))
    engine = _upgrade_keeps_rows(pg_url, monkeypatch)
    with engine.begin() as c:
        c.execute(
            text(
                "INSERT INTO channel_links "
                "(id, channel, chat_id, business_id, person_id, event, created_at) "
                "VALUES (1, 'telegram', '1', 'sample', 'p', 'linked', CURRENT_TIMESTAMP)"
            )
        )
    for statement in ("UPDATE channel_links SET event = 'unlinked'", "DELETE FROM channel_links"):
        with pytest.raises(DBAPIError, match="append-only"), engine.begin() as c:
            c.execute(text(statement))
