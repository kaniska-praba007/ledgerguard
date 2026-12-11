"""Sandbox.co.in, the first provider asked. A `key_live` key reaches the real service and its
results are labelled `live`; any other key goes to the test service (mock data, labelled `test`).

Docs read 2026-12-11:
https://developer.sandbox.co.in/api-reference/authenticate
https://developer.sandbox.co.in/api-reference/gst/compliance/endpoints/public/search_gstin
https://developer.sandbox.co.in/guides/developer-resources/environments
The test host answers only requests that match its saved examples; anything else is a 404.
"""

import httpx

from app.gstin_verify.port import (
    NotInTestData,
    ProviderUnavailable,
    Taxpayer,
    taxpayer_from_gstn,
)

TEST_URL = "https://test-api.sandbox.co.in"
LIVE_URL = "https://api.sandbox.co.in"
LIVE_KEY_PREFIX = "key_live"
SEARCH_PATH = "/gst/compliance/public/gstin/search"
NO_RECORDS = "FO8000"


class SandboxProvider:
    service = "sandbox"

    def __init__(self, key: str, secret: str, client: httpx.Client) -> None:
        self._key, self._secret, self._client = key, secret, client
        live = key.startswith(LIVE_KEY_PREFIX)
        self.source = "live" if live else "test"
        self._base = LIVE_URL if live else TEST_URL

    def _post(self, path: str, headers: dict, body: dict | None = None) -> httpx.Response:
        try:
            return self._client.post(self._base + path, headers=headers, json=body)
        except httpx.HTTPError as exc:
            raise ProviderUnavailable(f"sandbox: {type(exc).__name__}") from None

    def _token(self) -> str:
        # Lasts 24 hours, but lookups are rare and cached, so it is not kept between them.
        response = self._post(
            "/authenticate", {"x-api-key": self._key, "x-api-secret": self._secret}
        )
        try:
            return response.raise_for_status().json()["data"]["access_token"]
        except (httpx.HTTPError, ValueError, KeyError, TypeError):
            raise ProviderUnavailable(f"sandbox sign-in: HTTP {response.status_code}") from None

    def lookup(self, gstin: str) -> Taxpayer | None:
        # The token goes in `authorization` as it is, with no "Bearer".
        headers = {"x-api-key": self._key, "authorization": self._token()}
        response = self._post(SEARCH_PATH, headers, {"gstin": gstin})
        if response.status_code == 404 and self.source == "test":
            raise NotInTestData("sandbox test data has no example for this request")
        if response.status_code != 200:
            raise ProviderUnavailable(f"sandbox search: HTTP {response.status_code}")
        try:
            data = response.json()["data"]
            if data.get("error", {}).get("error_cd") == NO_RECORDS:
                return None
            record = data["data"]
        except (ValueError, KeyError, TypeError, AttributeError):
            raise ProviderUnavailable("sandbox search: unexpected answer") from None
        return taxpayer_from_gstn(record, gstin)
