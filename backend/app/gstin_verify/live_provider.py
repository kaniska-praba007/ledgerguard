"""THE ONLY FILE THAT KNOWS THE LIVE PROVIDER. To change provider, rewrite `build_request` and
`parse`; nothing else changes.

PLACEHOLDER: no provider has been chosen, so this shape is ASSUMED: a POST of {"gstin"} with the
key in `x-api-key`, answered with the GST system's own taxpayer fields under `data`. It must be
checked against the chosen provider's docs before first use. The address comes from
GSTIN_PROVIDER_URL and has no default, so nothing is called by accident.
"""

import httpx

from app.gstin_verify.port import ProviderUnavailable, Taxpayer, taxpayer_from_gstn


def build_request(client: httpx.Client, url: str, key: str, gstin: str) -> httpx.Request:
    return client.build_request("POST", url, headers={"x-api-key": key}, json={"gstin": gstin})


def parse(response: httpx.Response, gstin: str) -> Taxpayer | None:
    """None: no such GSTIN."""
    if response.status_code == 404:
        return None
    if response.status_code != 200:
        raise ProviderUnavailable(f"live provider: HTTP {response.status_code}")
    try:
        record = response.json()["data"]
    except (ValueError, KeyError, TypeError):
        raise ProviderUnavailable("live provider: unexpected answer") from None
    return taxpayer_from_gstn(record, gstin)
