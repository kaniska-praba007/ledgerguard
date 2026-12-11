"""The prompt library. Two kinds of file live here, both versioned and never edited once released:

- `<id>.md`: the document agent's prompts (`load_prompt`).
- `<id>.yaml`: the monthly loop's prompts (`load_library`, schemas/prompt.schema.json), each with
  its input and output schemas, a deterministic fallback per language and eval cases.

A changed prompt gets a new id; the id and the file's hash are stored on every Decision Card.
"""

import json
import string
from collections.abc import Mapping
from dataclasses import dataclass
from functools import cache
from hashlib import sha256
from pathlib import Path
from typing import Any

import yaml
from jsonschema import Draft202012Validator
from jsonschema.exceptions import SchemaError

from app.rules.packs import REPO_ROOT

HERE = Path(__file__).parent
SCHEMA_PATH = REPO_ROOT / "schemas" / "prompt.schema.json"


@cache
def load_prompt(prompt_id: str) -> str:
    return (HERE / f"{prompt_id}.md").read_text("utf-8")


class PromptError(Exception):
    def __init__(self, problems: list[str]) -> None:
        super().__init__("; ".join(problems))
        self.problems = problems


@dataclass(frozen=True)
class Prompt:
    id: str
    version: int
    purpose: str
    agent: str
    uses_model: bool
    system: str
    user: str
    input_schema: Mapping[str, Any]
    output_schema: Mapping[str, Any]
    languages: tuple[str, ...]
    examples: tuple[Mapping[str, Any], ...]
    fallback: Mapping[str, Mapping[str, str]]
    eval_cases: tuple[Mapping[str, Any], ...]
    sha256: str

    @property
    def reads_claims(self) -> bool:
        """True for a reader (structured claims) rather than a writer (a text)."""
        return "claims" in self.output_schema.get("properties", {})


def _placeholders(text: str) -> set[str]:
    return {name for _, name, _, _ in string.Formatter().parse(text) if name}


def _problems(path: Path, raw: Any, validator: Draft202012Validator) -> list[str]:
    where = path.name
    found = [f"{where}: {e.json_path}: {e.message}" for e in validator.iter_errors(raw)]
    if found:
        return found
    if raw["id"] != path.stem:
        found.append(f"{where}: id must equal the file name")
    if raw["version"] != int(raw["id"].rsplit("-", 1)[1]):
        found.append(f"{where}: version must equal the number ending the id")
    for key in ("input_schema", "output_schema"):
        try:
            Draft202012Validator.check_schema(raw[key])
        except SchemaError as exc:
            found.append(f"{where}: {key}: {exc.message}")
    missing = set(raw["languages"]) - set(raw["fallback"])
    if missing:
        found.append(f"{where}: no fallback for {sorted(missing)}")
    known = set(raw["input_schema"].get("required", []))
    for lang, entry in raw["fallback"].items():
        unknown = _placeholders(entry["text"] + entry.get("fact_line", "")) - known
        if unknown:
            found.append(f"{where}: fallback {lang} uses inputs not required: {sorted(unknown)}")
    return found


@cache
def load_library(folder: Path = HERE) -> Mapping[str, Prompt]:
    """Every *.yaml prompt, validated and hashed. One bad file raises, which stops startup."""
    validator = Draft202012Validator(json.loads(SCHEMA_PATH.read_text("utf-8")))
    library: dict[str, Prompt] = {}
    problems: list[str] = []
    for path in sorted(folder.glob("*.yaml")):
        raw = yaml.safe_load(path.read_text("utf-8"))
        bad = _problems(path, raw, validator)
        if bad:
            problems += bad
            continue
        canonical = json.dumps(raw, sort_keys=True, separators=(",", ":"), ensure_ascii=False)
        library[raw["id"]] = Prompt(
            id=raw["id"], version=raw["version"], purpose=raw["purpose"], agent=raw["agent"],
            uses_model=raw["uses_model"], system=raw.get("system", ""), user=raw.get("user", ""),
            input_schema=raw["input_schema"], output_schema=raw["output_schema"],
            languages=tuple(raw["languages"]), examples=tuple(raw["examples"]),
            fallback=raw["fallback"], eval_cases=tuple(raw["eval_cases"]),
            sha256=sha256(canonical.encode("utf-8")).hexdigest(),
        )  # fmt: skip
    if problems:
        raise PromptError(problems)
    return library
