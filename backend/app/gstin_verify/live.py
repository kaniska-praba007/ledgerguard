"""The live adapter. What is specific to the provider is in live_provider.py."""

import httpx

from app.gstin_verify import live_provider
from app.gstin_verify.port import ProviderUnavailable, Taxpayer


class LiveProvider:
    source = "live"

    def __init__(self, url: str, key: str, client: httpx.Client) -> None:
        self._url, self._key, self._client = url, key, client

    def lookup(self, gstin: str) -> Taxpayer | None:
        request = live_provider.build_request(self._client, self._url, self._key, gstin)
        try:
            response = self._client.send(request)
        except httpx.HTTPError as exc:
            raise ProviderUnavailable(f"live provider: {type(exc).__name__}") from None
        return live_provider.parse(response, gstin)
