"""Who may run the monthly loop's steps, and the demo's catch-up on snapshot reads (S2 plan,
decision D7, 10 Dec 2026).

1. Real businesses: steps run only through the token-protected endpoints (`AGENT_RUN_TOKEN`).
   A snapshot read never runs anything for them.
2. Sample businesses in DEMO_MODE: a snapshot read for `as_of` may run the steps due up to that
   date with no token, so the browser's date stepper works without the secret.
3. Each step runs at most once per sample-business copy. Its stored result is replayed on every
   later read, so the demo is identical every time (idempotent). A step's key is
   (copy id, period, run kind); the store must refuse a second insert for the same key.
4. Steps actually run by a read count against the existing PROCESSING rate limit (per client and
   per IP), all of them in one count before any runs: over the limit, nothing runs (429).
   Replays are not runs and cost nothing.
5. A read shows only the steps due on or before its `as_of`. Stepping back hides later results
   without deleting them, so stepping forward again replays them.

The store is a port: PR 4 backs it with the `agent_runs` table (unique per client, period, kind).
"""

import hmac
import os
from collections.abc import Callable, Sequence
from dataclasses import dataclass
from typing import Any, Protocol

from fastapi import Request

from app.ratelimit import PROCESSING, RateLimiter

DEMO_MODE_ENV = "DEMO_MODE"
RUN_TOKEN_ENV = "AGENT_RUN_TOKEN"


def demo_mode() -> bool:
    return os.environ.get(DEMO_MODE_ENV, "").strip().lower() in {"1", "true", "yes", "on"}


def token_ok(given: str | None) -> bool:
    """True only when the server has a token and `given` equals it (constant-time compare)."""
    expected = os.environ.get(RUN_TOKEN_ENV, "")
    return bool(expected) and bool(given) and hmac.compare_digest(given or "", expected)


@dataclass(frozen=True)
class BusinessRef:
    client_id: int  # the copy's own client row (each demo reset makes a new one)
    is_sample: bool


@dataclass(frozen=True)
class StepKey:
    period: str  # yyyy-mm
    run_kind: str  # app.db.enums.RunKind value
    due_on: str  # yyyy-mm-dd; steps run in this order


class StepStore(Protocol):
    def get(self, client_id: int, key: StepKey) -> dict[str, Any] | None: ...

    def put(self, client_id: int, key: StepKey, result: dict[str, Any]) -> None:
        """Insert once. A second put for the same (client_id, key) must raise."""
        ...


def catch_up_allowed(business: BusinessRef) -> bool:
    """A snapshot read may run due steps without the token: sample businesses in DEMO_MODE only."""
    return business.is_sample and demo_mode()


@dataclass
class CatchUpResult:
    ran: list[StepKey]
    replayed: list[StepKey]
    results: list[dict[str, Any]]  # in due order, stored results for every due step


def catch_up_on_read(
    request: Request | None,
    business: BusinessRef,
    due: Sequence[StepKey],
    store: StepStore,
    run_step: Callable[[StepKey], dict[str, Any]],
    limiter: RateLimiter,
    *,
    as_of: str | None = None,
    who: str | None = None,
) -> CatchUpResult | None:
    """Run (once) or replay the steps due up to the read's `as_of` (yyyy-mm-dd); steps in `due`
    that fall after it are neither run nor returned. Returns None, and runs nothing, when
    catch-up isn't allowed for this business (real businesses, or no DEMO_MODE)."""
    if not catch_up_allowed(business):
        return None
    if as_of is not None:
        due = [k for k in due if k.due_on <= as_of]
    ordered = sorted(due, key=lambda k: (k.due_on, k.period, k.run_kind))
    stored = {k: store.get(business.client_id, k) for k in ordered}
    pending = [k for k in ordered if stored[k] is None]
    if pending:  # one count for all of them; a 429 here means nothing ran
        limiter.acquire(request, PROCESSING, business.client_id, cost=len(pending), who=who)
    for key in pending:
        result = run_step(key)
        store.put(business.client_id, key, result)
        stored[key] = result
    replayed = [k for k in ordered if k not in pending]
    return CatchUpResult(
        ran=pending,
        replayed=replayed,
        results=[stored[k] for k in ordered],  # type: ignore[misc]
    )
