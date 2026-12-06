"""Shows migration state and triggers on documents. Never prints the URL.

Usage: python -m app.scripts.db_schema_check [ENV_VAR_NAME]   (default DATABASE_URL)
"""

import os
import sys

from sqlalchemy import create_engine, pool, text
from sqlalchemy.engine import make_url

TRIGGERS_SQL = """
select t.tgname, p.proname, t.tgenabled,
       (t.tgtype & 1) <> 0 as per_row,
       (t.tgtype & 2) <> 0 as is_before,
       (t.tgtype & 8) <> 0 as on_delete,
       (t.tgtype & 16) <> 0 as on_update
from pg_trigger t
join pg_proc p on p.oid = t.tgfoid
where t.tgrelid = 'public.documents'::regclass and not t.tgisinternal
order by t.tgname
"""


def main() -> int:
    var = sys.argv[1] if len(sys.argv) > 1 else "DATABASE_URL"
    raw = os.environ.get(var)
    if not raw:
        print(f"{var} is not set (run through `just`, which loads .env)")
        return 2
    url = make_url(raw)
    engine = create_engine(url, poolclass=pool.NullPool, connect_args={"connect_timeout": 60})
    try:
        with engine.connect() as conn:
            print(f"variable        : {var}")
            if conn.execute(text("select to_regclass('public.alembic_version')")).scalar():
                revs = conn.execute(text("select version_num from alembic_version")).scalars().all()
                print(f"alembic revision: {', '.join(revs) or '(none)'}")
            else:
                print("alembic revision: alembic_version table missing")
            tables = (
                conn.execute(
                    text("select tablename from pg_tables where schemaname = 'public' order by 1")
                )
                .scalars()
                .all()
            )
            print(f"public tables   : {', '.join(tables) or '(none)'}")
            if "documents" not in tables:
                print("documents table : MISSING")
                return 1
            rows = conn.execute(text(TRIGGERS_SQL)).all()
            if not rows:
                print("triggers        : NONE on documents")
                return 1
            for name, func, enabled, per_row, before, on_delete, on_update in rows:
                print(
                    f"trigger         : {name} -> {func}() enabled={enabled} "
                    f"row_level={per_row} before={before} "
                    f"on_update={on_update} on_delete={on_delete}"
                )
    except Exception as exc:
        lines = str(exc).splitlines()
        msg = lines[0] if lines else ""
        if url.password:
            msg = msg.replace(url.password, "***")
        print(f"FAILED          : {type(exc).__name__}: {msg}")
        return 1
    print("OK")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
