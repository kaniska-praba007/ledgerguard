"""The demo's date stepper (decision D7): a snapshot read of a sample business in DEMO_MODE runs
the agent steps due up to its date, each once, through app.runtime.catch_up. The store is the
`agent_runs` table, which `run_up_to` already writes once per step."""

from datetime import date
from typing import Any

from fastapi import Request
from sqlmodel import Session

from app.agents.budget import AgentSettings
from app.agents.loop import due_runs, has_run, run_up_to
from app.db.models import Client
from app.ratelimit import limiter
from app.rules.packs import PackRegistry
from app.runtime.catch_up import BusinessRef, StepKey, catch_up_allowed, catch_up_on_read
from app.runtime.port import AgentRuntime


def catch_up(
    request: Request | None,
    session: Session,
    client: Client,
    up_to: date,
    packs: PackRegistry,
    runtime: AgentRuntime,
    who: str | None = None,
) -> bool:
    """True if any step ran just now. `who`: the person asking from a chat, where there is no
    request to take an address from."""
    ref = BusinessRef(client.id, client.is_sample)
    if not catch_up_allowed(ref):
        return False
    due = {
        StepKey(d.period, f"{d.kind}|{d.trigger_ref}", d.due_on.isoformat()): d
        for d in due_runs(session, client, up_to, packs)
    }
    client_id = client.id

    class Runs:
        def get(self, _client_id: int, key: StepKey) -> dict[str, Any] | None:
            return {} if has_run(session, client_id, due[key], up_to) else None

        def put(self, _client_id: int, key: StepKey, result: dict[str, Any]) -> None:
            """`run_up_to` has already stored the run."""

    def run(key: StepKey) -> dict[str, Any]:
        run_up_to(
            session,
            session.get(Client, client_id),
            due[key].due_on,
            packs,
            AgentSettings.from_env(),
            runtime,
        )
        return {}

    done = catch_up_on_read(
        request, ref, list(due), Runs(), run, limiter, as_of=up_to.isoformat(), who=who
    )
    return bool(done and done.ran)
