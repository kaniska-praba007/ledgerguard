"""The tools an agent can be given, each with the autonomy level of what it does. The registry
says which agent holds which; this module enforces it.

A runtime only ever gets the read (L0) tools of its agent, through a `Toolbox`. Writes happen
outside the runtime, after the verifier and the policy have passed the step.
"""

from collections.abc import Mapping
from hashlib import sha256

from app.audit.chain import canonical_json

TOOLS: Mapping[str, str] = {
    # read
    "read_document": "L0",
    "read_case": "L0",
    "read_cases": "L0",
    "read_records": "L0",
    "read_reply": "L0",
    "read_card": "L0",
    "read_calendar": "L0",
    "read_imports": "L0",
    "read_figures": "L0",
    # internal, reversible writes
    "open_case": "L1",
    "update_case": "L1",
    "ask_person": "L1",
    "send_reminder": "L1",
    "record_evidence": "L1",
    # leaves the app, or changes the books: only ever a proposal for a person
    "draft_message": "L2",
    "propose_ims_action": "L2",
}


# What a tool can reach: only look, change something in the app, or affect someone outside.
KINDS: Mapping[str, str] = {"L0": "read", "L1": "internal", "L2": "external"}


def kind_of(tool: str) -> str:
    return KINDS[TOOLS[tool]]


class ToolNotAllowed(Exception):
    pass


class Toolbox:
    """The read tools of one agent for one step. Every call is recorded."""

    def __init__(
        self,
        agent_id: str,
        allowed: tuple[str, ...],
        sources: Mapping[str, Mapping[str, str]],
    ) -> None:
        self.agent_id = agent_id
        self.readable = frozenset(t for t in allowed if TOOLS[t] == "L0")
        self._sources = {name: dict(values) for name, values in sources.items()}
        self.calls: list[dict[str, str]] = []

    def call(self, name: str) -> dict[str, str]:
        if name not in self.readable:
            raise ToolNotAllowed(f"the {self.agent_id} agent may not call {name}")
        result = dict(self._sources.get(name, {}))
        digest = sha256(canonical_json(result).encode("utf-8")).hexdigest()
        self.calls.append(
            {
                "tool": name,
                "args_hash": sha256(name.encode("utf-8")).hexdigest(),
                "result_ref": f"sha256:{digest}",
            }
        )
        return result
