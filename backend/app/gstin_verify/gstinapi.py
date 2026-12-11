"""gstinapi.in, the fallback when Sandbox does not answer. Real data, labelled `live`.

Docs read 2026-12-11: https://www.gstinapi.in/docs : GET /v1/gstin/{gstin}, key in `x-api-key`,
answer {"success": true, "data": {gstin, legal_name, trade_name, status, ...}}; 404 for a GSTIN
that is not registered. What they keep of a lookup, and for how long, is not documented.
Only the names and status are kept from the answer; the address in it is dropped.
"""

import httpx

from app.gstin_verify.port import ProviderUnavailable, Taxpayer, taxpayer

BASE_URL = "https://www.gstinapi.in"


class GstinApiProvider:
    source = "live"
    service = "gstinapi.in"

    def __init__(self, key: str, client: httpx.Client) -> None:
        self._key, self._client = key, client

    def lookup(self, gstin: str) -> Taxpayer | None:
        try:
            response = self._client.get(
                f"{BASE_URL}/v1/gstin/{gstin}", headers={"x-api-key": self._key}
            )
        except httpx.HTTPError as exc:  # the message would hold the URL, so the GSTIN
            raise ProviderUnavailable(f"gstinapi: {type(exc).__name__}") from None
        if response.status_code == 404:
            return None
        if response.status_code != 200:
            raise ProviderUnavailable(f"gstinapi: HTTP {response.status_code}")
        try:
            body = response.json()
            record = body["data"] if body["success"] is True else None
        except (ValueError, KeyError, TypeError):
            record = None
        if not isinstance(record, dict):
            raise ProviderUnavailable("gstinapi: unexpected answer")
        return taxpayer(
            record, gstin, legal="legal_name", trade="trade_name", status="status", state=None
        )
