import os
from collections.abc import Iterator
from functools import lru_cache

from sqlalchemy import Engine, create_engine
from sqlalchemy.engine import make_url
from sqlmodel import Session


@lru_cache
def get_engine() -> Engine:
    url = os.environ.get("DATABASE_URL")
    if not url:
        raise RuntimeError("DATABASE_URL is not set (see .env.example)")
    if make_url(url).get_backend_name() != "postgresql":
        return create_engine(url, hide_parameters=True)  # SQLite tests
    return create_engine(
        url,
        hide_parameters=True,  # an SQL error must not print a bill's fields into the log
        pool_pre_ping=True,  # Neon suspends idle computes; drop dead pooled connections
        pool_size=5,
        max_overflow=5,
        connect_args={
            "prepare_threshold": None,  # no server-side prepared statements (pooled endpoints)
            "connect_timeout": 30,  # cold start of a suspended Neon compute
        },
    )


def get_session() -> Iterator[Session]:
    with Session(get_engine()) as session:
        yield session
