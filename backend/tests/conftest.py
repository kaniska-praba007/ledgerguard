import os
from collections.abc import Iterator

import pytest
from sqlalchemy import create_engine
from sqlalchemy.pool import StaticPool
from sqlmodel import Session, SQLModel

import app.db.models  # noqa: F401  (register tables)
from app.ratelimit import limiter


@pytest.fixture(autouse=True)
def _fresh_rate_limit():
    limiter.reset()  # the counters are process-wide


@pytest.fixture
def engine():
    eng = create_engine(
        "sqlite://", connect_args={"check_same_thread": False}, poolclass=StaticPool
    )
    SQLModel.metadata.create_all(eng)
    yield eng
    eng.dispose()


@pytest.fixture
def session(engine) -> Iterator[Session]:
    with Session(engine) as s:
        yield s


@pytest.fixture
def pg_url() -> str:
    """Postgres URL for trigger/migration tests; set in CI, skipped locally if absent."""
    url = os.environ.get("TEST_DATABASE_URL")
    if not url:
        pytest.skip("TEST_DATABASE_URL not set (Postgres tests run in CI)")
    return url
