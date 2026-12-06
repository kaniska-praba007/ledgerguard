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
    "passport_documents",
    "extractions",
    "rule_results",
    "passports",
    "decision_cards",
    "audit_events",
    "approvals",
    "gstr2b_snapshots",
    "gstr2b_records",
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
            text("INSERT INTO clients (name, default_filing_frequency) VALUES ('c','unknown')")
        )
        c.execute(
            text(
                "INSERT INTO documents (client_id, sha256, mime, size, original_filename, content,"
                " channel, uploaded_at) SELECT id, repeat('a',64), 'image/jpeg', 1, 'f',"
                " decode('00', 'hex'), 'web', now() FROM clients"
            )
        )
    for stmt in ("UPDATE documents SET original_filename='x'", "DELETE FROM documents"):
        with pytest.raises(DBAPIError, match="append-only"), eng.begin() as c:
            c.execute(text(stmt))
