"""`just lyzr-sync`: make the Lyzr agents match our registry and prompt library, which stay the
source of truth. One Lyzr agent for each registry agent that asks a model. `--check` changes
nothing and fails if Lyzr has drifted. Never deletes.

Endpoints (docs.lyzr.ai/enterprise/api/agents, read 11 Dec 2026): GET and POST /v3/agents/,
PUT /v3/agents/{id}.
"""

import argparse
import os
import sys
from collections.abc import Mapping
from dataclasses import dataclass
from hashlib import sha256
from typing import Any

import httpx

from app.agents.prompts import Prompt, load_library
from app.agents.registry import AgentSpec, Registry, load_registry
from app.audit.chain import canonical_json
from app.runtime import lyzr
from app.runtime.local import DATA_RULE

AGENTS_PATH = "/v3/agents/"
NAME_PREFIX = "LedgerGuard "


@dataclass
class Change:
    agent_id: str
    action: str  # "create" | "update" | "same"
    lyzr_id: str | None
    payload: dict[str, Any]


def model_prompts(agent: AgentSpec, library: Mapping[str, Prompt]) -> list[Prompt]:
    return [
        library[p] for p in agent.prompts
        if library[p].uses_model and not library[p].reads_document
    ]  # fmt: skip


def payload_for(
    agent: AgentSpec, prompts: list[Prompt], version: int, env: Mapping[str, str]
) -> dict[str, Any]:
    tasks = "\n".join(f"- {p.id} v{p.version}: {p.purpose}" for p in prompts)
    body = {
        "name": NAME_PREFIX + agent.name,
        "agent_role": f"{agent.name}, an agent of LedgerGuard, a bookkeeping assistant.",
        "agent_goal": agent.job,
        "agent_instructions": (
            "Each message carries its own instructions and the JSON schema of the answer. "
            f"Follow them and answer with that JSON only.\n{DATA_RULE}\nYour tasks:\n{tasks}"
        ),
        "provider_id": env.get("LYZR_PROVIDER_ID") or lyzr.PROVIDER_ID,
        "model": env.get("LYZR_MODEL") or lyzr.MODEL,
        "llm_credential_id": env.get("LYZR_LLM_CREDENTIAL_ID") or lyzr.CREDENTIAL_ID,
        "temperature": 0,
        "top_p": 1,
        "features": [],
        "tools": [],
        "store_messages": False,
    }
    # Covers every setting above and the exact text of every prompt.
    fingerprint = sha256(
        canonical_json({**body, "prompts": [p.sha256 for p in prompts]}).encode()
    ).hexdigest()
    body["description"] = (
        f"Managed by LedgerGuard (just lyzr-sync). Do not edit here. "
        f"registry v{version} fingerprint sha256:{fingerprint}"
    )
    return body


def _id_of(agent: Mapping[str, Any]) -> str | None:
    return agent.get("_id") or agent.get("agent_id") or agent.get("id")


def plan(
    client: httpx.Client,
    env: Mapping[str, str],
    registry: Registry | None = None,
    library: Mapping[str, Prompt] | None = None,
) -> list[Change]:
    registry, library = registry or load_registry(), library or load_library()
    response = client.get(AGENTS_PATH)
    response.raise_for_status()
    listed = response.json()
    if not isinstance(listed, list):
        raise RuntimeError("Lyzr's agent list is not a list; its API may have changed")
    existing = {a.get("name"): a for a in listed}
    changes = []
    for agent in registry.agents.values():
        prompts = model_prompts(agent, library)
        if not prompts:
            continue
        body = payload_for(agent, prompts, registry.version, env)
        found = existing.get(body["name"])
        if found is None:
            changes.append(Change(agent.id, "create", None, body))
        else:
            same = found.get("description") == body["description"]
            changes.append(Change(agent.id, "same" if same else "update", _id_of(found), body))
    return changes


def apply(client: httpx.Client, changes: list[Change]) -> None:
    for change in changes:
        if change.action == "create":
            response = client.post(AGENTS_PATH, json=change.payload)
            response.raise_for_status()
            change.lyzr_id = response.json()["agent_id"]
        elif change.action == "update":
            response = client.put(f"{AGENTS_PATH}{change.lyzr_id}", json=change.payload)
            response.raise_for_status()


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--check", action="store_true", help="change nothing; fail on drift")
    args = parser.parse_args()
    key = os.environ.get("LYZR_API_KEY")
    if not key:
        print("LYZR_API_KEY is not set (see .env.example)")
        return 1
    with httpx.Client(base_url=lyzr.BASE_URL, headers={"x-api-key": key}, timeout=60) as client:
        try:
            changes = plan(client, os.environ)
            if not args.check:
                apply(client, changes)
        except httpx.HTTPStatusError as exc:  # the body says what Lyzr disliked
            print(f"Lyzr answered HTTP {exc.response.status_code}: {exc.response.text[:400]}")
            return 1
    for change in changes:
        done = "would " if args.check and change.action != "same" else ""
        print(f"{change.agent_id}: {done}{change.action}")
    if args.check:
        return int(any(c.action != "same" for c in changes))
    print("\nSet these where the API runs, with AGENT_RUNTIME=lyzr:")
    for change in changes:
        print(f"{lyzr.agent_id_var(change.agent_id)}={change.lyzr_id}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
