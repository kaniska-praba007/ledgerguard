"""Which AgentRuntime runs the monthly loop: AGENT_RUNTIME=local (default) | lyzr."""

import logging
import os
from collections.abc import Mapping

from app.agents.textmodel import text_model_from_env
from app.runtime.local import LocalRuntime
from app.runtime.port import AgentRuntime

log = logging.getLogger(__name__)


def loop_runtime_from_env(env: Mapping[str, str] | None = None) -> AgentRuntime:
    env = os.environ if env is None else env
    local = LocalRuntime(model=text_model_from_env(env))
    choice = (env.get("AGENT_RUNTIME") or "local").strip().lower()
    if choice == "lyzr":
        from app.runtime.lyzr import LyzrRuntime

        return LyzrRuntime.from_env(env, elsewhere=local)
    if choice != "local":
        log.warning("AGENT_RUNTIME is neither local nor lyzr; using local")
    return local


def runtime_for(runtime: AgentRuntime, is_sample: bool) -> AgentRuntime:
    """The runtime to use for one business. A runtime marked `sample_only` (Lyzr, until its data
    retention terms are known) is swapped for its `elsewhere` runtime for any other business."""
    if getattr(runtime, "sample_only", False) and not is_sample:
        return runtime.elsewhere
    return runtime
