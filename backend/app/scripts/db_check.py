"""Connectivity check. Prints server facts and timings, never the URL or password.

Usage: python -m app.scripts.db_check [ENV_VAR_NAME]   (default DATABASE_URL)
"""

import os
import sys
import time

import psycopg
from sqlalchemy import create_engine, pool, text
from sqlalchemy.engine import make_url


def main() -> int:
    var = sys.argv[1] if len(sys.argv) > 1 else "DATABASE_URL"
    raw = os.environ.get(var)
    if not raw:
        print(f"{var} is not set (run through `just`, which loads .env)")
        return 2
    url = make_url(raw)
    print(f"variable     : {var}")
    print(f"driver       : {url.drivername}")
    print(f"connection   : {'pooled' if '-pooler' in (url.host or '') else 'direct'}")
    print(f"database     : {url.database}")
    libpq = psycopg.pq.version()
    print(f"psycopg      : {psycopg.__version__} ({psycopg.pq.__impl__}), libpq {libpq}")
    engine = create_engine(
        url,
        poolclass=pool.NullPool,
        connect_args={"connect_timeout": 60, "prepare_threshold": None},
    )
    try:
        t0 = time.perf_counter()
        with engine.connect() as conn:
            t_connect = time.perf_counter() - t0
            version = conn.execute(text("show server_version")).scalar_one()
            t1 = time.perf_counter()
            for n in range(10):
                conn.execute(text("select cast(:n as integer)"), {"n": n}).scalar_one()
            t_query = (time.perf_counter() - t1) / 10
            ssl = conn.execute(
                text("select ssl from pg_stat_ssl where pid = pg_backend_pid()")
            ).scalar()
    except Exception as exc:
        lines = str(exc).splitlines()
        msg = lines[0] if lines else ""
        if url.password:
            msg = msg.replace(url.password, "***")
        print(f"FAILED       : {type(exc).__name__}: {msg}")
        return 1
    print(f"server       : PostgreSQL {version}")
    print(f"TLS in use   : {ssl}")
    print(f"connect time : {t_connect:.2f}s")
    print(f"query avg    : {t_query * 1000:.0f} ms (10 repeats)")
    print("OK")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
