"""Seed the demo client and its three users. Idempotent: run it as often as you like.

Usage: python -m app.scripts.seed [ENV_VAR_NAME]   (default DATABASE_URL)

The client is marked as a sample business and each user gets a demo sign-in id (demo-owner,
demo-staff, demo-accountant); without that the API refuses it (403).

All data is SYNTHETIC. The demo GSTIN is invented: its check character comes from the pack's
UNVERIFIED algorithm, so "valid" only means it passes that check. Prints ids, never the URL.
"""

import os
import sys
from datetime import date

from sqlalchemy import create_engine, pool
from sqlalchemy.engine import make_url
from sqlmodel import Session, select

from app.db.enums import Role
from app.db.models import Client, User
from app.rules.gstin import ALGORITHMS, FORMAT_PACK
from app.rules.packs import PackRegistry, load_packs

CLIENT_NAME = "LedgerGuard Demo Traders (synthetic)"
STATE_CODE = "29"
GSTIN_PAYLOAD = f"{STATE_CODE}AAAAA0000A1Z"  # placeholder PAN; the check character is appended
CLIENT_SLUG = "demo-traders"
# role -> (name, demo sign-in id sent as X-Person-Id)
USERS = {
    Role.OWNER: ("Demo Owner (synthetic)", "demo-owner"),
    Role.STAFF: ("Demo Staff (synthetic)", "demo-staff"),
    Role.ACCOUNTANT: ("Demo Accountant (synthetic)", "demo-accountant"),
}


def demo_gstin(packs: PackRegistry, on: date) -> str:
    algo = packs.resolve(FORMAT_PACK, on).value["checksum_algorithm"]
    return GSTIN_PAYLOAD + ALGORITHMS[algo["algorithm"]](GSTIN_PAYLOAD, algo)


def seed(session: Session, packs: PackRegistry) -> tuple[int, dict[Role, int]]:
    """The demo client is found by GSTIN and each user by role; only what is missing is added."""
    gstin = demo_gstin(packs, date.today())
    client = session.exec(select(Client).where(Client.gstin == gstin).order_by(Client.id)).first()
    if client is None:
        client = Client(name=CLIENT_NAME, gstin=gstin, state_code=STATE_CODE)
        session.add(client)
        session.flush()
    if client.name == CLIENT_NAME:  # ours, so synthetic: the demo header may sign in to it
        client.is_sample = True
        client.slug = client.slug or CLIENT_SLUG
        session.add(client)
    ids = {}
    for role, (name, slug) in USERS.items():
        stmt = select(User).where(User.client_id == client.id, User.role == role.value)
        user = session.exec(stmt.order_by(User.id)).first()
        if user is None:
            user = User(client_id=client.id, name=name, role=role.value)
        if user.name == name:
            user.slug = user.slug or slug
        session.add(user)
        session.flush()
        ids[role] = user.id
    client_id = client.id
    session.commit()
    return client_id, ids


def main(argv: list[str] | None = None) -> int:
    args = sys.argv[1:] if argv is None else argv
    var = args[0] if args else "DATABASE_URL"
    raw = os.environ.get(var)
    if not raw:
        print(f"{var} is not set (run through `just`, which loads .env)")
        return 2
    url = make_url(raw)
    postgres = url.get_backend_name() == "postgresql"
    engine = create_engine(
        url,
        poolclass=pool.NullPool,
        connect_args={"connect_timeout": 60, "prepare_threshold": None} if postgres else {},
    )
    try:
        with Session(engine) as session:
            client_id, users = seed(session, load_packs())
    except Exception as exc:
        lines = str(exc).splitlines()
        msg = lines[0] if lines else ""
        if url.password:
            msg = msg.replace(url.password, "***")
        print(f"FAILED: {type(exc).__name__}: {msg}")
        return 1
    finally:
        engine.dispose()
    print(f"seeded via {var} (synthetic data)")
    print(f"client id     : {client_id}")
    for role, user_id in users.items():
        print(f"{role.value.lower():<14}: user id {user_id}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
