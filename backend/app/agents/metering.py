"""The kill switch and the daily limits for reading bills, so that one switch stops every model
call and every call counts toward one cap. The agents of the monthly loop are held to them by the
orchestrator; the bill reader's model client is wrapped in `MeteredClient`.

Each attempted call is written to `model_calls`, in its own transaction: a read that fails or is
rolled back still used the tokens.
"""

from collections.abc import Iterator
from contextlib import contextmanager
from contextvars import ContextVar
from dataclasses import dataclass, field
from datetime import UTC, datetime
from hashlib import sha256

from sqlalchemy import Engine
from sqlmodel import Session

from app.agents.budget import AgentSettings, RunBudget
from app.agents.document import CLASSIFY_PROMPT, ESCALATE_PROMPT, EXTRACT_PROMPT
from app.agents.llm import ModelClient, ModelResponse
from app.agents.record import usage_today
from app.db.models import ModelCallRow
from app.rules.packs import PackRegistry
from app.runtime.port import ModelCall

PROMPTS = {"classify": CLASSIFY_PROMPT, "extract": EXTRACT_PROMPT, "escalate": ESCALATE_PROMPT}
KILLED = "the kill switch is on"


class ModelPaused(Exception):
    """No model may be called now. Not a failure: the work is done later."""


def _budget(session: Session, packs: PackRegistry) -> RunBudget:
    """The day's limits. Reading one bill has no per-run limit of its own."""
    tokens, cost = usage_today(session)
    budget = RunBudget.from_packs(packs, packs.settings_date(), day_tokens=tokens, day_cost=cost)
    budget.max_steps = budget.max_tokens_per_run = budget.max_tokens_per_day
    return budget


def paused_reason(session: Session, packs: PackRegistry) -> str | None:
    """Why no bill may be read now, or None if one may."""
    settings = AgentSettings.from_env()
    if settings.kill_switch:
        return KILLED
    return _budget(session, packs).why_not(settings)


@dataclass
class Meter:
    budget: RunBudget
    calls: list[ModelCall] = field(default_factory=list)


_METER: ContextVar[Meter | None] = ContextVar("meter", default=None)


@contextmanager
def metered(bind: Engine, packs: PackRegistry) -> Iterator[Meter]:
    """Count and limit the model calls made inside."""
    with Session(bind) as session:
        meter = Meter(_budget(session, packs))
    token = _METER.set(meter)
    try:
        yield meter
    finally:
        _METER.reset(token)


class MeteredClient:
    def __init__(self, inner: ModelClient) -> None:
        self.inner = inner

    def generate(self, *, step, model, system, document, schema, user=None) -> ModelResponse:
        settings = AgentSettings.from_env()  # read each time: the switch acts at once
        if settings.kill_switch:
            raise ModelPaused(KILLED)
        meter = _METER.get()
        if meter and (reason := meter.budget.why_not(settings)):
            raise ModelPaused(reason)
        prompt = PROMPTS.get(step, step)
        call = ModelCall(
            prompt_id=prompt,
            prompt_version=int(prompt.rsplit("-", 1)[1]) if prompt in PROMPTS.values() else 0,
            provider="gemini",
            model=model,
            input_sha256=sha256(system.encode("utf-8") + document.data).hexdigest(),
            prompt_sha256=sha256(system.encode("utf-8")).hexdigest(),
            outcome="ERROR",
        )
        if meter:
            meter.calls.append(call)
        response = self.inner.generate(
            step=step, model=model, system=system, document=document, schema=schema, user=user
        )
        call.outcome = "OK"
        call.output_sha256 = sha256(response.text.encode("utf-8")).hexdigest()
        call.tokens_in, call.tokens_out = response.tokens_in, response.tokens_out
        if meter:
            meter.budget.spend(call.tokens_in, call.tokens_out, settings)
        return response


def record_reading(bind: Engine, client_id: int, document_id: int, seq: int, meter: Meter) -> None:
    if not meter.calls:
        return
    settings = AgentSettings.from_env()
    with Session(bind) as session:
        for call in meter.calls:
            session.add(
                ModelCallRow(
                    client_id=client_id,
                    period=f"{datetime.now(UTC):%Y-%m}",
                    run_kind="DOCUMENT",
                    agent_id="reader",
                    decision_id=f"doc-{document_id}-{seq}",
                    prompt_id=call.prompt_id,
                    prompt_version=call.prompt_version,
                    prompt_sha256=call.prompt_sha256,
                    provider=call.provider,
                    model=call.model,
                    input_sha256=call.input_sha256,
                    output_sha256=call.output_sha256,
                    tokens_in=call.tokens_in,
                    tokens_out=call.tokens_out,
                    cost_usd=settings.cost(call.tokens_in, call.tokens_out),
                    outcome=call.outcome,
                )
            )
        session.commit()
