"""In-memory sliding-hour rate limit for the two calls that cost storage or model quota.

The API has no authentication, so this only caps how fast a stranger can use it up. The counters
live in this process: a restart or spin-down resets them, and they are not shared between
instances. Each call is counted against its client_id AND its caller IP; either one can refuse it.
"""

import logging
import math
import os
import threading
import time
from collections import deque
from collections.abc import Callable
from dataclasses import dataclass

from fastapi import HTTPException, Request

log = logging.getLogger(__name__)

WINDOW_SECONDS = 3600
DEFAULT_PER_HOUR = 30
SWEEP_ABOVE = 1000  # drop expired keys once there are this many


@dataclass(frozen=True)
class Limit:
    env_var: str
    noun: str


UPLOADS = Limit("RATE_LIMIT_UPLOADS_PER_HOUR", "uploads")
PROCESSING = Limit("RATE_LIMIT_PROCESS_PER_HOUR", "processing runs")
SUPPLIER_REPLIES = Limit("RATE_LIMIT_SUPPLIER_PER_HOUR", "supplier replies")
DEMO_RESETS = Limit("RATE_LIMIT_RESETS_PER_HOUR", "demo resets")
ASKS = Limit("RATE_LIMIT_ASK_PER_HOUR", "questions")
SPEECH = Limit("RATE_LIMIT_SPEECH_PER_HOUR", "voice requests")
LINK_CODES = Limit("RATE_LIMIT_LINK_CODES_PER_HOUR", "chat link codes")


def per_hour(limit: Limit) -> int:
    return int(os.environ.get(limit.env_var) or DEFAULT_PER_HOUR)


def client_ip(request: Request) -> str:
    """The caller's address. On Render (which sets RENDER) the socket peer is a proxy, and the
    edge writes the real address into CF-Connecting-IP. X-Forwarded-For is never read: a caller
    can put anything in it. Elsewhere no header is trusted."""
    if os.environ.get("RENDER"):
        for header in ("cf-connecting-ip", "true-client-ip"):
            value = request.headers.get(header, "").strip()
            if value:
                return value
    return request.client.host if request.client else "unknown"


class RateLimiter:
    def __init__(self, clock: Callable[[], float] = time.monotonic) -> None:
        self.clock = clock
        self._hits: dict[tuple[str, str], deque[float]] = {}
        self._lock = threading.Lock()

    def reset(self) -> None:
        with self._lock:
            self._hits.clear()

    def _live(self, key: tuple[str, str], now: float) -> deque[float]:
        hits = self._hits.setdefault(key, deque())
        while hits and hits[0] <= now - WINDOW_SECONDS:
            hits.popleft()
        return hits

    def acquire(
        self,
        request: Request | None,
        limit: Limit,
        client_id: int,
        cost: int = 1,
        who: str | None = None,
    ) -> Callable[[], None]:
        """Count `cost` units, or raise 429 and count nothing. Returns a function that gives them
        back, for a call that turns out to do no work. `who` counts by that name (a person)
        instead of by client_id. Without a request (a chat message, whose address is the chat
        service's) it counts by `who` and by client_id."""
        maximum = per_hour(limit)
        ip = client_ip(request) if request else None
        second = f"ip:{ip}" if ip else f"client:{client_id}"
        keys = [(limit.env_var, who or f"client:{client_id}"), (limit.env_var, second)]
        with self._lock:
            now = self.clock()
            if len(self._hits) > SWEEP_ABOVE:
                for key in list(self._hits):
                    if not self._live(key, now):
                        del self._hits[key]
            wait = 0.0
            for key in keys:
                hits = self._live(key, now)
                over = len(hits) + cost - maximum
                if over > 0:  # free again once the `over`-th oldest hit leaves the window
                    free_at = hits[over - 1] if over <= len(hits) else now
                    wait = max(wait, free_at + WINDOW_SECONDS - now)
            if wait:
                log.warning("429 %s: client_id=%s ip=%s", limit.noun, client_id, ip)
                raise _too_many(limit, maximum, cost, wait)
            for key in keys:
                self._hits[key].extend([now] * cost)

        def give_back() -> None:
            with self._lock:
                for key in keys:
                    hits = self._hits.get(key)
                    for _ in range(cost):
                        if hits and now in hits:
                            hits.remove(now)

        return give_back


def _too_many(limit: Limit, maximum: int, cost: int, wait: float) -> HTTPException:
    seconds = math.ceil(wait)
    if cost > maximum:
        advice = f"Send at most {maximum} at a time."
    else:
        minutes = math.ceil(seconds / 60)
        advice = f"Please try again in about {minutes} minute{'s' if minutes != 1 else ''}."
    return HTTPException(
        status_code=429,
        detail=f"This demo allows {maximum} {limit.noun} per hour. {advice}",
        headers={"Retry-After": str(seconds)},
    )


limiter = RateLimiter()
