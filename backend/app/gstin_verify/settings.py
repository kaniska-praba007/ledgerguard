"""GSTIN lookup settings from the environment (.env.example). Off by default: without
GSTIN_PROVIDER nothing is ever sent anywhere.

When on, Sandbox is asked first and gstinapi.in if Sandbox does not answer; if neither does, the
check is the offline one. Whichever of them has a key is used."""

import os
from dataclasses import dataclass

import httpx

from app.gstin_verify.gstinapi import GstinApiProvider
from app.gstin_verify.port import GstinProvider
from app.gstin_verify.sandbox import SandboxProvider

# "sandbox" and "live" both switch lookups on; which service is live follows from the keys.
MODES = ("offline", "sandbox", "live")
TIMEOUT_SECONDS = 10
# Live lookups per UTC day when GSTIN_LIVE_DAILY_CAP is unset: low, because each may cost money.
DEFAULT_LIVE_DAILY_CAP = 5


@dataclass(frozen=True)
class GstinSettings:
    mode: str = "offline"
    live_daily_cap: int = DEFAULT_LIVE_DAILY_CAP  # 0 means no live calls at all

    @classmethod
    def from_env(cls) -> "GstinSettings":
        """Raises ValueError for a value it does not understand."""
        mode = (os.environ.get("GSTIN_PROVIDER") or "offline").strip().lower()
        if mode not in MODES:
            raise ValueError(f"GSTIN_PROVIDER must be one of {', '.join(MODES)}")
        cap = int(os.environ.get("GSTIN_LIVE_DAILY_CAP") or DEFAULT_LIVE_DAILY_CAP)
        return cls(mode, cap)


def providers_from_env(client: httpx.Client | None = None) -> list[GstinProvider]:
    """The providers to ask, in order. Empty: offline, or no keys."""
    if GstinSettings.from_env().mode == "offline":
        return []
    env = os.environ.get
    key = env("GSTIN_SANDBOX_API_KEY")
    if not key and (env("GSTIN_PROVIDER_KEY") or "").startswith("key_"):  # a Sandbox key
        key = env("GSTIN_PROVIDER_KEY")
    secret, fallback = env("GSTIN_SANDBOX_API_SECRET"), env("GSTIN_FALLBACK_PROVIDER_KEY")
    providers: list[GstinProvider] = []
    if key and secret:
        providers.append(SandboxProvider(key, secret, client or _client()))
    if fallback:
        providers.append(GstinApiProvider(fallback, client or _client()))
    return providers


def _client() -> httpx.Client:
    return httpx.Client(timeout=TIMEOUT_SECONDS)
