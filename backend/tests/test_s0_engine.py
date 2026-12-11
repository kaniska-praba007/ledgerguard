import pytest
from sqlalchemy import create_engine as real_create_engine

from app.db import session as session_mod


@pytest.fixture
def captured(monkeypatch):
    calls: list[tuple[str, dict]] = []

    def fake(url, **kwargs):
        calls.append((str(url), kwargs))
        return real_create_engine("sqlite://")

    monkeypatch.setattr(session_mod, "create_engine", fake)
    session_mod.get_engine.cache_clear()
    yield calls
    session_mod.get_engine.cache_clear()


def test_s0_engine_options_postgres_only(captured, monkeypatch):
    monkeypatch.setenv("DATABASE_URL", "postgresql+psycopg://u:p@localhost/db")
    session_mod.get_engine()
    (_, kwargs) = captured[-1]
    assert kwargs["pool_pre_ping"] is True
    assert kwargs["pool_size"] == 5 and kwargs["max_overflow"] == 5
    assert kwargs["connect_args"] == {"prepare_threshold": None, "connect_timeout": 30}

    session_mod.get_engine.cache_clear()
    monkeypatch.setenv("DATABASE_URL", "sqlite://")
    session_mod.get_engine()
    (_, kwargs) = captured[-1]
    assert kwargs == {"hide_parameters": True}  # no Postgres options for SQLite
