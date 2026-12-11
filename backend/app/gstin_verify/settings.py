"""GSTIN lookup settings from the environment (.env.example). Off by default: without
GSTIN_PROVIDER nothing is ever sent anywhere."""

import os
from dataclasses import dataclass

import httpx

from app.gstin_verify.live import LiveProvider
from app.gstin_verify.port import GstinProvider
from app.gstin_verify.sandbox import SandboxProvider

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


def provider_from_env(client: httpx.Client | None = None) -> GstinProvider | None:
    """None: offline, or the chosen provider is missing a key or address."""
    mode = GstinSettings.from_env().mode
    env = os.environ.get
    if mode == "sandbox":
        key, secret = env("GSTIN_SANDBOX_API_KEY"), env("GSTIN_SANDBOX_API_SECRET")
        if key and secret:
            return SandboxProvider(key, secret, client or _client())
    if mode == "live":
        url, key = env("GSTIN_PROVIDER_URL"), env("GSTIN_PROVIDER_KEY")
        if url and key:
            return LiveProvider(url, key, client or _client())
    return None


def _client() -> httpx.Client:
    return httpx.Client(timeout=TIMEOUT_SECONDS)
