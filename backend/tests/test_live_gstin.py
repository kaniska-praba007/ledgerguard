"""Opt-in smoke test with ONE REAL call to the GSTIN provider: `just gstin-live`. Skipped
everywhere else, CI included. It prints the source and outcome, never the GSTIN or what came
back."""

import os

import pytest

from app.gstin_verify.settings import providers_from_env
from app.gstin_verify.synthetic import synthetic_gstins

pytestmark = pytest.mark.live


def test_one_real_gstin_lookup():
    if os.environ.get("GSTIN_LIVE_TEST") != "1":
        pytest.skip("set GSTIN_LIVE_TEST=1 (just gstin-live) to call the provider")
    gstin = (os.environ.get("GSTIN_SMOKE_GSTIN") or "").strip().upper()
    providers = providers_from_env()
    if not providers or not gstin:
        pytest.skip("needs GSTIN_PROVIDER, its keys and GSTIN_SMOKE_GSTIN in .env")
    provider = providers[0]  # one call only: the first in line
    if provider.source == "live" and gstin in synthetic_gstins():
        pytest.fail("GSTIN_SMOKE_GSTIN is one of our synthetic ones; those are never sent live")
    found = provider.lookup(gstin)
    print(f"source={provider.source} outcome={'found' if found else 'not_found'}")
