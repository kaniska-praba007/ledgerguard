"""Bring the database up to the code's schema before the API serves requests (the Docker CMD).

Everything pending runs in one transaction behind an advisory lock, so a failure changes nothing
and two starts cannot migrate at once. Exiting non-zero stops the container before uvicorn: the
host keeps the previous version serving. Prints what ran, never the database URL.

MIGRATION_DATABASE_URL (a direct connection) is used when set, otherwise DATABASE_URL. The lock
and the timeout last only for the transaction, so a pooled connection works too.
"""

import os

from alembic.config import Config
from alembic.runtime.migration import MigrationContext
from alembic.script import ScriptDirectory
from sqlalchemy import create_engine, pool, text
from sqlalchemy.engine import make_url

from alembic import command
from app.rules.packs import REPO_ROOT

BACKEND = REPO_ROOT / "backend"
LOCK_KEY = 4_815_001  # any number, as long as every start uses the same one


def say(message: str) -> None:
    print(f"migrations: {message}", flush=True)


def alembic_config() -> Config:
    config = Config(str(BACKEND / "alembic.ini"))
    config.set_main_option("script_location", str(BACKEND / "alembic"))
    return config


def main() -> int:
    raw = os.environ.get("MIGRATION_DATABASE_URL") or os.environ.get("DATABASE_URL")
    if not raw:
        say("skipped, DATABASE_URL is not set")
        return 0
    url = None
    try:
        url = make_url(raw)
        postgres = url.get_backend_name() == "postgresql"
        engine = create_engine(
            url,
            poolclass=pool.NullPool,
            # 60 s: a suspended Neon compute needs time to wake
            connect_args={"connect_timeout": 60, "prepare_threshold": None} if postgres else {},
        )
        config = alembic_config()
        script = ScriptDirectory.from_config(config)
        head = script.get_current_head()
        with engine.begin() as connection:
            if postgres:
                connection.execute(text("SET LOCAL lock_timeout = '60s'"))
                connection.execute(text(f"SELECT pg_advisory_xact_lock({LOCK_KEY})"))
            current = MigrationContext.configure(connection).get_current_revision()
            if current == head:
                say(f"database already at {head}, nothing to run")
                return 0
            if current and current not in {r.revision for r in script.walk_revisions()}:
                # A rollback to an older image: migrations only add, so the old code still works.
                say(f"database is at {current}, newer than this code ({head}); nothing to run")
                return 0
            pending = list(script.iterate_revisions(head, current or "base"))
            for revision in reversed(pending):
                say(f"running {revision.revision}: {revision.doc}")
            config.attributes["connection"] = connection
            command.upgrade(config, "head")
        say(f"done, {current or 'empty database'} -> {head}")
        return 0
    except Exception as exc:
        lines = str(exc).splitlines()
        message = lines[0] if lines else ""
        if url is not None and url.password:
            message = message.replace(url.password, "***")
        say(f"FAILED, nothing was changed: {type(exc).__name__}: {message}")
        return 1


if __name__ == "__main__":
    raise SystemExit(main())
