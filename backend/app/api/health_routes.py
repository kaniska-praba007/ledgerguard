"""GET /health/deep: what is running, and whether it can reach what it needs (docs/runbook.md).

Public, so it holds names, versions and yes/no only: no URL, key, id or error text. `/health`
stays separate and touches nothing, because Render and CI call it with no database.
"""

import os
import threading
import time
from collections.abc import Callable
from typing import Annotated

from alembic.runtime.migration import MigrationContext
from alembic.script import ScriptDirectory
from fastapi import APIRouter, Depends, Response
from sqlalchemy import text

from app.agents.budget import AgentSettings
from app.agents.registry import load_registry
from app.api.access import SessionDep
from app.api.models.health import DeepHealth, MigrationHealth, ModelHealth
from app.api.routes import PacksDep
from app.gstin_verify.settings import providers_from_env
from app.runtime.catch_up import demo_mode
from app.scripts.migrate import alembic_config

PROBE_TIMEOUT_SECONDS = 5
PROBE_KEEP_SECONDS = 60  # a public route must not become a way to hammer the model provider

router = APIRouter()

_probe_lock = threading.Lock()
_probed: tuple[float, str, bool] | None = None  # (when, model, reachable)


def _gemini_reachable(key: str, model: str) -> bool:
    """Looks the model up. No tokens are used."""
    from google import genai
    from google.genai import types

    options = types.HttpOptions(timeout=PROBE_TIMEOUT_SECONDS * 1000)
    genai.Client(api_key=key, http_options=options).models.get(model=model)
    return True


def get_model_probe() -> Callable[[str, str], bool]:
    """Tests override this; CI never makes a live call."""
    return _gemini_reachable


ProbeDep = Annotated[Callable[[str, str], bool], Depends(get_model_probe)]


def _model(probe: Callable[[str, str], bool], paused: bool) -> ModelHealth:
    global _probed
    key, model = os.environ.get("GEMINI_API_KEY"), os.environ.get("GEMINI_MODEL_EXTRACT")
    if not key or not model:
        return ModelHealth(configured=False, reachable=None)
    if paused:  # the kill switch means no calls at all
        return ModelHealth(configured=True, reachable=None)
    with _probe_lock:
        if (
            _probed is None
            or _probed[1] != model
            or time.monotonic() - _probed[0] > (PROBE_KEEP_SECONDS)
        ):
            try:
                reachable = probe(key, model)
            except Exception:  # the message could hold the key or a URL
                reachable = False
            _probed = (time.monotonic(), model, reachable)
        return ModelHealth(configured=True, reachable=_probed[2])


def forget_probe() -> None:
    global _probed
    _probed = None


def _gstin_mode() -> str:
    """off: nothing is sent anywhere. test: only a test service. live: a live service is set up
    (sample businesses are still never sent to it)."""
    sources = {p.source for p in providers_from_env()}
    return "live" if "live" in sources else "test" if sources else "off"


def _runtime_name() -> str:
    return "lyzr" if os.environ.get("AGENT_RUNTIME", "").strip().lower() == "lyzr" else "local"


@router.get("/health/deep", response_model=DeepHealth, tags=["health"])
def deep_health(
    response: Response, session: SessionDep, packs: PacksDep, probe: ProbeDep
) -> DeepHealth:
    """503 when the database cannot be reached or its schema is behind the code."""
    head = ScriptDirectory.from_config(alembic_config()).get_current_head()
    database, current = False, None
    try:
        session.execute(text("SELECT 1"))
        database = True
        current = MigrationContext.configure(session.connection()).get_current_revision()
    except Exception:  # the message would hold the address
        session.rollback()
    paused = AgentSettings.from_env().kill_switch
    ok = database and current == head
    response.status_code = 200 if ok else 503
    return DeepHealth(
        status="ok" if ok else "degraded",
        database=database,
        migrations=MigrationHealth(database=current, code=head, at_head=current == head),
        kill_switch=paused,
        demo_mode=demo_mode(),
        runtime=_runtime_name(),
        rule_packs={p: packs.versions(p)[-1].version for p in packs.ids()},
        agent_registry=load_registry().version,
        gstin_lookup=_gstin_mode(),
        model=_model(probe, paused),
    )
