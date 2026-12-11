"""`just verify-audit`: recompute every audit chain and name the first broken link. Read-only.

Usage: python -m app.audit.verify [ENV_VAR_NAME]   (default DATABASE_URL)
Exits 0 when every chain is intact, 1 when one is broken, 2 when it could not look.
"""

import os
import sys

from sqlalchemy import create_engine, pool
from sqlalchemy.engine import make_url
from sqlalchemy.exc import SQLAlchemyError
from sqlmodel import Session

from app.audit.chain import verify_all

REASONS = {
    "hash_mismatch": "its content no longer gives its stored hash (it was edited)",
    "previous_hash_mismatch": "it does not point at the event before it (that one was rewritten)",
    "missing_event": "an event before it is missing",
}


def main() -> int:
    var = sys.argv[1] if len(sys.argv) > 1 else "DATABASE_URL"
    raw = os.environ.get(var)
    if not raw:
        print(f"{var} is not set (see .env.example)")
        return 2
    url = make_url(raw)
    postgres = url.get_backend_name() == "postgresql"
    engine = create_engine(
        url,
        poolclass=pool.NullPool,
        connect_args={"connect_timeout": 60, "prepare_threshold": None} if postgres else {},
    )
    print(f"checking {var} ({url.get_backend_name()})")
    try:
        with Session(engine) as session:
            chains, events, breaks = verify_all(session)
    except SQLAlchemyError as exc:  # the message may hold the URL: print the kind only
        print(f"could not read the audit log: {type(exc).__name__}")
        return 2
    if not breaks:
        print(f"OK: {chains} chains, {events} events, every hash recomputes")
        return 0
    first = breaks[0]
    print(f"BROKEN: chain {first.chain_id}, event {first.seq} ({first.event_type})")
    print(f"  {REASONS[first.reason]}")
    print(f"{len(breaks)} of {chains} chains broken ({events} events checked)")
    return 1


if __name__ == "__main__":
    sys.exit(main())
