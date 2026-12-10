from pathlib import Path

import pytest
from alembic.autogenerate import compare_metadata
from alembic.config import Config
from alembic.migration import MigrationContext
from sqlalchemy import create_engine, inspect, text
from sqlalchemy.exc import DBAPIError
from sqlmodel import SQLModel

import app.db.models  # noqa: F401
from alembic import command

BACKEND = Path(__file__).resolve().parents[1]

EXPECTED_TABLES = {
    "clients",
    "users",
    "documents",
    "document_fingerprints",
    "passport_documents",
    "extractions",
    "rule_results",
    "passports",
    "decision_cards",
    "audit_events",
    "approvals",
    "suppliers",
    "import_batches",
    "return_records",
    "sales_records",
    "matches",
    "originals",
    "ca_flags",
}


def _upgrade(url: str):
    cfg = Config(str(BACKEND / "alembic.ini"))
    cfg.set_main_option("script_location", str(BACKEND / "alembic"))
    cfg.set_main_option("sqlalchemy.url", url)
    command.upgrade(cfg, "head")
    return cfg


def test_rq03_migration_creates_all_tables_and_matches_models(tmp_path, monkeypatch):
    url = f"sqlite:///{tmp_path / 'm.db'}"
    monkeypatch.setenv("DATABASE_URL", url)
    _upgrade(url)
    eng = create_engine(url)
    assert EXPECTED_TABLES <= set(inspect(eng).get_table_names())
    with eng.connect() as conn:
        diff = compare_metadata(MigrationContext.configure(conn), SQLModel.metadata)
    assert diff == [], f"models and migration drifted: {diff}"


def test_rq01_document_trigger_blocks_update_and_delete(pg_url, monkeypatch):
    monkeypatch.setenv("DATABASE_URL", pg_url)
    eng = create_engine(pg_url)
    with eng.begin() as c:
        c.execute(text("DROP SCHEMA public CASCADE; CREATE SCHEMA public"))
    _upgrade(pg_url)
    with eng.begin() as c:
        c.execute(
            text("INSERT INTO clients (name, default_filing_frequency) VALUES ('c','UNKNOWN')")
        )
        c.execute(
            text(
                "INSERT INTO documents (client_id, sha256, mime, size, original_filename,"
                " storage_backend, storage_key, content, channel, uploaded_at)"
                " SELECT id, repeat('a',64), 'image/jpeg', 1, 'f', 'POSTGRES', repeat('a',64),"
                " decode('00', 'hex'), 'web', now() FROM clients"
            )
        )
    for stmt in (
        "UPDATE documents SET original_filename='x'",
        "DELETE FROM documents",
        "TRUNCATE documents CASCADE",
    ):
        with pytest.raises(DBAPIError, match="append-only"), eng.begin() as c:
            c.execute(text(stmt))
    with eng.begin() as c:  # new append-only tables carry the same triggers
        c.execute(
            text(
                "INSERT INTO document_fingerprints (document_id, kind, value, computed_at)"
                " SELECT id, 'PERCEPTUAL_HASH', 'ff', now() FROM documents"
            )
        )
        c.execute(
            text(
                "INSERT INTO decision_cards (decision_id, agent, card, verifier_ok, created_at)"
                " VALUES ('dc-1', 'DOCUMENT', '{}', false, now())"
            )
        )
    for stmt in (
        "UPDATE document_fingerprints SET value='x'",
        "DELETE FROM document_fingerprints",
        "UPDATE decision_cards SET verifier_ok = true",
        "DELETE FROM decision_cards",
    ):
        with pytest.raises(DBAPIError, match="append-only"), eng.begin() as c:
            c.execute(text(stmt))


def test_k6_postgres_passport_ref_sequence(pg_url, monkeypatch):
    monkeypatch.setenv("DATABASE_URL", pg_url)
    eng = create_engine(pg_url)
    with eng.begin() as c:
        c.execute(text("DROP SCHEMA public CASCADE; CREATE SCHEMA public"))
    _upgrade(pg_url)
    with eng.begin() as c:
        refs = [c.execute(text("SELECT lg_next_passport_ref()")).scalar_one() for _ in range(2)]
        assert refs == ["LG-0001", "LG-0002"]
        c.execute(text("SELECT setval('passport_ref_seq', 9998)"))
        refs = [c.execute(text("SELECT lg_next_passport_ref()")).scalar_one() for _ in range(3)]
        assert refs == ["LG-9999", "LG-10000", "LG-10001"]  # never truncated to 4 digits
        c.execute(
            text("INSERT INTO clients (name, default_filing_frequency) VALUES ('c','UNKNOWN')")
        )
        ref = c.execute(
            text(
                "INSERT INTO passports (client_id, type, state, version, attempt_count, opened_at)"
                " SELECT id, 'TIMING', 'OPEN', 1, 0, now() FROM clients RETURNING ref"
            )
        ).scalar_one()
        assert ref == "LG-10002"  # column default uses the same sequence


def _check_constraints(eng):
    insp = inspect(eng)
    found = {}
    for table in insp.get_table_names():
        for ck in insp.get_check_constraints(table):
            found[(table, ck["name"])] = " ".join(ck["sqltext"].split())
    return found


def test_rq03_check_constraints_in_migration_match_models(tmp_path, monkeypatch):
    """Enum CHECKs are generated from app.db.enums on both sides; this catches any drift."""
    url = f"sqlite:///{tmp_path / 'ck.db'}"
    monkeypatch.setenv("DATABASE_URL", url)
    _upgrade(url)
    migrated = _check_constraints(create_engine(url))
    model_eng = create_engine("sqlite://")
    SQLModel.metadata.create_all(model_eng)
    from_models = _check_constraints(model_eng)
    assert migrated == from_models
    assert ("passports", "ck_closed_reason_closedreason") in migrated
    assert ("documents", "ck_documents_postgres_has_content") in migrated
