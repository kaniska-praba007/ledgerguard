"""The agent registry: who does what, as versioned config (agents.v<N>.yaml,
schemas/agent_registry.schema.json). Loaded like rule packs: validated at startup, and a bad file
stops the app. The newest version is the one in force; its number goes on every Decision Card."""

import json
import re
from collections.abc import Mapping
from dataclasses import dataclass
from functools import cache
from hashlib import sha256
from pathlib import Path

import yaml
from jsonschema import Draft202012Validator

from app.agents.policy import ACTION_LEVEL, within
from app.agents.prompts import load_library
from app.agents.tools import TOOLS
from app.rules.packs import REPO_ROOT

HERE = Path(__file__).parent
SCHEMA_PATH = REPO_ROOT / "schemas" / "agent_registry.schema.json"
VERSION_KEY = "agents.registry"  # how the registry version appears among a card's pack versions


class RegistryError(Exception):
    def __init__(self, problems: list[str]) -> None:
        super().__init__("; ".join(problems))
        self.problems = problems


@dataclass(frozen=True)
class AgentSpec:
    id: str
    name: str
    job: str
    card_agent: str
    max_level: str
    tools: tuple[str, ...]
    actions: tuple[str, ...]
    prompts: tuple[str, ...]


@dataclass(frozen=True)
class Registry:
    version: int
    sha256: str
    agents: Mapping[str, AgentSpec]

    def agent(self, agent_id: str) -> AgentSpec:
        return self.agents[agent_id]


def _agent_problems(a: AgentSpec, library) -> list[str]:
    found = []
    for tool in a.tools:
        if tool not in TOOLS:
            found.append(f"{a.id}: unknown tool {tool}")
        elif not within(TOOLS[tool], a.max_level):
            found.append(f"{a.id}: tool {tool} is {TOOLS[tool]}, above the agent's {a.max_level}")
    for action in a.actions:
        if action not in ACTION_LEVEL:
            found.append(f"{a.id}: unknown action {action}")
        elif not within(ACTION_LEVEL[action], a.max_level):
            found.append(f"{a.id}: action {action} is above the agent's {a.max_level}")
    if "NO_ACTION" not in a.actions:
        found.append(f"{a.id}: NO_ACTION must be allowed (the kill switch uses it)")
    for prompt in a.prompts:
        if prompt not in library:
            found.append(f"{a.id}: unknown prompt {prompt}")
        elif library[prompt].agent != a.id:
            found.append(f"{a.id}: prompt {prompt} belongs to {library[prompt].agent}")
    return found


@cache
def load_registry(folder: Path = HERE) -> Registry:
    validator = Draft202012Validator(json.loads(SCHEMA_PATH.read_text("utf-8")))
    files = {}
    for path in folder.glob("agents.v*.yaml"):
        match = re.fullmatch(r"agents\.v(\d+)\.yaml", path.name)
        if match:
            files[int(match.group(1))] = path
    if not files or sorted(files) != list(range(1, len(files) + 1)):
        raise RegistryError([f"registry versions must run 1..N, found {sorted(files)}"])
    version = max(files)
    text = files[version].read_text("utf-8")
    raw = yaml.safe_load(text)
    problems = [f"{e.json_path}: {e.message}" for e in validator.iter_errors(raw)]
    if problems:
        raise RegistryError(problems)
    if raw["version"] != version:
        problems.append("version must equal the one in the file name")
    library = load_library()
    agents: dict[str, AgentSpec] = {}
    for a in raw["agents"]:
        spec = AgentSpec(
            id=a["id"], name=a["name"], job=a["job"], card_agent=a["card_agent"],
            max_level=a["max_level"], tools=tuple(a["tools"]), actions=tuple(a["actions"]),
            prompts=tuple(a["prompts"]),
        )  # fmt: skip
        if spec.id in agents:
            problems.append(f"agent {spec.id} is listed twice")
        agents[spec.id] = spec
        problems += _agent_problems(spec, library)
    unlisted = set(library) - {p for a in agents.values() for p in a.prompts}
    if unlisted:
        problems.append(f"prompts no agent lists: {sorted(unlisted)}")
    if problems:
        raise RegistryError(problems)
    return Registry(version, sha256(text.encode("utf-8")).hexdigest(), agents)
