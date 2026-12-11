"""`just lyzr-models`: what providers, models and LLM credentials this Lyzr account can use.

Lyzr documents no listing endpoint (docs read 11 Dec 2026), so this asks the API what it has:
its own OpenAPI description, a few likely paths, and the account's existing agents. Read-only
(GET). Only identifying fields are printed: a credential's secret values never are.
"""

import os
import sys
from typing import Any

import httpx

from app.runtime import lyzr
from app.runtime.lyzr import BASE_URL

LIKELY = (
    "/v3/providers/",
    "/v3/providers/type/llm",
    "/v3/providers/credentials/type/llm",
    "/v3/providers/credentials/",
    "/v3/models/",
    "/v3/agents/",
)
WORDS = ("provider", "credential", "model")
# Everything printed. A key not named here is never shown.
SHOWN = (
    "provider_id", "provider", "model", "models", "llm_credential_id", "credential_id", "id",
    "_id", "name", "display_name", "type", "category",
)  # fmt: skip


def safe(item: Any, depth: int = 0) -> Any:
    """Only the identifying fields, at most two levels down, strings cut short."""
    if isinstance(item, dict):
        return {k: safe(item[k], depth + 1) for k in SHOWN if k in item and depth < 3}
    if isinstance(item, list):
        return [safe(i, depth + 1) for i in item[:60]]
    return item[:80] if isinstance(item, str) else item


def get(client: httpx.Client, path: str) -> tuple[int | str, Any]:
    try:
        response = client.get(path)
    except httpx.HTTPError as exc:
        return type(exc).__name__, None
    try:
        return response.status_code, response.json()
    except ValueError:
        return response.status_code, None


def main() -> int:
    key = os.environ.get("LYZR_API_KEY")
    if not key:
        print("LYZR_API_KEY is not set (see .env.example)")
        return 1
    with httpx.Client(base_url=BASE_URL, headers={"x-api-key": key}, timeout=30) as client:
        paths = list(LIKELY)
        status, spec = get(client, "/openapi.json")
        print(f"GET /openapi.json -> {status}")
        if status == 200 and isinstance(spec, dict):
            described = sorted(
                p for p, ops in spec.get("paths", {}).items()
                if "get" in ops and any(w in p.lower() for w in WORDS)
            )  # fmt: skip
            print("GET paths it describes about providers, models, credentials:")
            for p in described:
                print(f"  {p}")
            paths += [p for p in described if "{" not in p and p not in paths]
        for path in paths:
            status, body = get(client, path)
            print(f"\nGET {path} -> {status}")
            if status != 200 or body is None:
                continue
            if isinstance(body, dict) and isinstance(body.get("message"), str):
                print(f"  {body['message'][:120]}")
                continue
            if isinstance(body, dict):
                print(f"  keys: {sorted(body)[:20]}")
                lists = [v for v in body.values() if isinstance(v, list)]
                body = lists[0] if lists else body
            shown = safe(body)
            for row in shown if isinstance(shown, list) else [shown]:
                if row:
                    print(f"  {row}")
    print(
        f"\nUsed by `just lyzr-sync` unless the environment says otherwise: Lyzr's managed "
        f"credential `{lyzr.CREDENTIAL_ID}` (provider `{lyzr.PROVIDER_ID}`, model "
        f"`{lyzr.MODEL}`), so calls are paid from your Lyzr credits."
    )
    return 0


if __name__ == "__main__":
    sys.exit(main())
