"""`just demo-load` (demo database, .env.demo) and `just demo-load-dev` (dev database, .env):
apply migrations, then load a fresh copy of the sample business in one transaction.

All data is SYNTHETIC. Prints the copy's id and its four numbers, never the database URL.
"""

import os
import sys
from datetime import date

from alembic.config import Config
from sqlalchemy import create_engine, pool
from sqlalchemy.engine import make_url
from sqlmodel import Session

from alembic import command
from app.passports.month import build_month
from app.passports.sample import load_sample, read_manifest
from app.rules.packs import REPO_ROOT, load_packs

BACKEND = REPO_ROOT / "backend"
SHOWN_AS_OF = date(2026, 12, 14)  # the day the sample's November GSTR-2B arrives


def main() -> int:
    # A piped Windows console is cp1252, which cannot print the rupee sign.
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")
    raw = os.environ.get("DATABASE_URL")
    if not raw:
        print("DATABASE_URL is not set")
        return 2
    url = make_url(raw)
    postgres = url.get_backend_name() == "postgresql"
    try:
        config = Config(str(BACKEND / "alembic.ini"))
        config.set_main_option("script_location", str(BACKEND / "alembic"))
        command.upgrade(config, "head")
        engine = create_engine(
            url,
            poolclass=pool.NullPool,
            connect_args={"connect_timeout": 60, "prepare_threshold": None} if postgres else {},
        )
        packs = load_packs()
        with Session(engine) as session:
            client = load_sample(session, packs)
            period = read_manifest()["period"]
            month = build_month(session, client, period, SHOWN_AS_OF, packs)
            slug = client.slug
            session.commit()
    except Exception as exc:
        lines = str(exc).splitlines()
        message = lines[0] if lines else ""
        if url.password:
            message = message.replace(url.password, "***")
        print(f"FAILED, nothing was loaded: {type(exc).__name__}: {message}")
        return 1
    print(f"loaded {slug} (synthetic data); the id 'sri-murugan' now means this copy")
    print(f"{period} as of {SHOWN_AS_OF}:")
    for label, figure in (
        ("tax collected", month.tax_collected),
        ("credit confirmed", month.credit_confirmed),
        ("stuck", month.stuck),
        ("cash to pay", month.to_pay),
        ("cash if fixed", month.to_pay_if_fixed),
    ):
        print(f"  {label:<17} ₹{figure.value:>10,.2f}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
