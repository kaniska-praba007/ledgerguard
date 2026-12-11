"""`just audit-tamper [chain seq]`: for the tamper demo (docs/runbook.md). Edits one audit event
behind the application's back, the way someone with database access might, so that
`just verify-audit` can be seen to catch it.

It refuses anything but a SQLite file: a shared database is never tampered with. (Postgres also
has triggers that reject the edit.)
"""

import json
import os
import sys

from sqlalchemy import create_engine, text
from sqlalchemy.engine import Engine, make_url


def tamper(engine: Engine, chain_id: str | None = None, seq: int | None = None) -> tuple[str, int]:
    """Add a field to one event's payload, leaving its hash as it was. Without a chain: the
    second event of the longest chain."""
    if engine.dialect.name != "sqlite":
        raise ValueError("only a throwaway SQLite database may be tampered with")
    with engine.begin() as conn:
        if chain_id is None:
            longest = text(
                "SELECT chain_id FROM audit_events GROUP BY chain_id "
                "ORDER BY COUNT(*) DESC, chain_id LIMIT 1"
            )
            chain_id, seq = conn.execute(longest).scalar_one(), 2
        where = {"chain": chain_id, "seq": seq}
        found = conn.execute(
            text("SELECT payload FROM audit_events WHERE chain_id = :chain AND seq = :seq"), where
        ).scalar_one_or_none()
        if found is None:
            raise ValueError(f"no event {seq} in chain {chain_id}")
        payload = {**json.loads(found), "edited_by_hand": True}
        conn.execute(
            text("UPDATE audit_events SET payload = :p WHERE chain_id = :chain AND seq = :seq"),
            {**where, "p": json.dumps(payload)},
        )
    return chain_id, seq


def main() -> int:
    args = sys.argv[1:]
    raw = os.environ.get("DATABASE_URL")
    if not raw or make_url(raw).get_backend_name() != "sqlite":
        print("Refused: DATABASE_URL must be a throwaway SQLite file (see docs/runbook.md)")
        return 2
    if len(args) not in (0, 2):
        print("usage: just audit-tamper [chain seq]")
        return 2
    try:
        chain, seq = tamper(create_engine(raw), *((args[0], int(args[1])) if args else ()))
    except ValueError as exc:
        print(exc)
        return 2
    print(f"edited event {seq} of chain {chain}")
    print(f"now run: just verify-audit    and open /api/audit/verify?chain={chain}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
