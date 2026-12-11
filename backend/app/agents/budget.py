"""Limits on model use. Per-run and per-day token limits come from the `ops.agent_budget` pack.
The money cap and the kill switch come from the environment, so they can be changed on the server
without a release:

AGENT_KILL_SWITCH              1 / true / on: every agent step drops to L0, no model calls
AGENT_LIVE_DRAFT_LANGS         languages the model may write in, e.g. "en". Empty: templates only
AGENT_DAILY_COST_CAP_USD       model spend per UTC day. Empty: no money cap (token limits apply)
AGENT_PRICE_INPUT_USD_PER_MTOK   price per million input tokens, from the provider's price list
AGENT_PRICE_OUTPUT_USD_PER_MTOK  price per million output tokens

We ship no prices (they would be made-up numbers). A cap without both prices cannot be enforced,
so it stops model calls rather than letting them run uncounted.

Over any limit the templates are used. That is not a failure.
"""

import os
from collections.abc import Mapping
from dataclasses import dataclass
from datetime import date
from decimal import Decimal, InvalidOperation

from app.rules.packs import PackRegistry

BUDGET_PACK = "ops.agent_budget"
MILLION = Decimal(1_000_000)
OFF = {"", "0", "false", "no", "off"}


def _money(env: Mapping[str, str], name: str) -> Decimal | None:
    raw = env.get(name, "").strip()
    if not raw:
        return None
    try:
        value = Decimal(raw)
    except InvalidOperation:
        raise ValueError(f"{name} must be a number, not {raw!r}") from None
    if not value.is_finite() or value < 0:
        raise ValueError(f"{name} must be zero or more")
    return value


@dataclass(frozen=True)
class AgentSettings:
    kill_switch: bool = False
    live_draft_langs: frozenset[str] = frozenset()
    daily_cost_cap_usd: Decimal | None = None
    price_in: Decimal | None = None  # USD per million input tokens
    price_out: Decimal | None = None

    @classmethod
    def from_env(cls, env: Mapping[str, str] | None = None) -> "AgentSettings":
        env = os.environ if env is None else env
        langs = env.get("AGENT_LIVE_DRAFT_LANGS", "").lower().split(",")
        return cls(
            # anything that is not clearly "off" turns the switch on: a typo must fail safe
            kill_switch=env.get("AGENT_KILL_SWITCH", "").strip().lower() not in OFF,
            live_draft_langs=frozenset(x.strip() for x in langs if x.strip()),
            daily_cost_cap_usd=_money(env, "AGENT_DAILY_COST_CAP_USD"),
            price_in=_money(env, "AGENT_PRICE_INPUT_USD_PER_MTOK"),
            price_out=_money(env, "AGENT_PRICE_OUTPUT_USD_PER_MTOK"),
        )

    def cost(self, tokens_in: int, tokens_out: int) -> Decimal | None:
        if self.price_in is None or self.price_out is None:
            return None
        total = (tokens_in * self.price_in + tokens_out * self.price_out) / MILLION
        return total.quantize(Decimal("0.000001"))


@dataclass
class RunBudget:
    """What one run has used, plus what the day had used when it started."""

    max_steps: int
    max_tokens_per_run: int
    max_tokens_per_day: int
    max_output_tokens: int
    steps: int = 0
    tokens: int = 0
    day_tokens: int = 0
    day_cost: Decimal = Decimal(0)

    @classmethod
    def from_packs(
        cls, packs: PackRegistry, on: date, *, day_tokens: int = 0, day_cost: Decimal = Decimal(0)
    ) -> "RunBudget":
        v = packs.resolve(BUDGET_PACK, on, evaluated_on=packs.settings_date()).value
        return cls(
            max_steps=v["max_model_steps_per_run"],
            max_tokens_per_run=v["max_tokens_per_run"],
            max_tokens_per_day=v["max_tokens_per_day"],
            max_output_tokens=v["max_output_tokens"],
            day_tokens=day_tokens,
            day_cost=day_cost,
        )

    def why_not(self, settings: AgentSettings) -> str | None:
        """Why the next model call may not happen, or None if it may."""
        if self.steps >= self.max_steps:
            return "this run has used its model steps"
        if self.tokens >= self.max_tokens_per_run:
            return "this run has used its tokens"
        if self.day_tokens >= self.max_tokens_per_day:
            return "today's token limit is reached"
        cap = settings.daily_cost_cap_usd
        if cap is not None:
            if settings.price_in is None or settings.price_out is None:
                return "a cost cap is set but model prices are not"
            if self.day_cost >= cap:
                return "today's cost cap is reached"
        return None

    def spend(self, tokens_in: int, tokens_out: int, settings: AgentSettings) -> None:
        self.tokens += tokens_in + tokens_out
        self.day_tokens += tokens_in + tokens_out
        self.day_cost += settings.cost(tokens_in, tokens_out) or Decimal(0)
