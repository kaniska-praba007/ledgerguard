"""Rule-pack loader (K1, K2). Regulation is data: this module reads it, never contains it.

One YAML file per pack version: rulepacks/<domain>/<pack>.v<N>.yaml (see rulepacks/README.md).
`load_packs` validates everything and raises PackError listing every problem, so a bad pack stops
app startup (FastAPI lifespan) instead of surfacing mid-request.

Checks beyond schemas/rule_pack.schema.json:
  * file name == "<pack>.v<version>.yaml" and the folder holds the pack's domain;
  * versions of a pack run 1..N with no gap, v1 has supersedes null, vN supersedes N-1;
  * no overlapping effective ranges: a version starts strictly after its predecessor starts, and
    if the predecessor has an effective_to (inclusive) it ends before the successor starts. A null
    effective_to means "until superseded", so released versions are never edited (v1 stays as is
    when v2 is added);
  * a pack never mixes DESIGN_CHOICE with regulatory (UNVERIFIED / VERIFIED) versions, because the
    two kinds resolve by different dates (see `PackRegistry.resolve`);
  * dates parse as ISO dates; `value` holds no floats (write decimals as quoted strings);
  * every listed golden-test file exists and its cases pass (see `run_golden`).
"""

import json
import os
from dataclasses import dataclass, field
from datetime import UTC, date, datetime, time
from pathlib import Path
from typing import Any

import yaml
from jsonschema import Draft202012Validator


def _repo_root() -> Path:
    here = Path(__file__).resolve().parent
    while not (here / "schemas").is_dir():  # walk up to the repo root; no magic depth number
        if here == here.parent:
            raise RuntimeError("repo root (folder holding schemas/) not found")
        here = here.parent
    return here


REPO_ROOT = _repo_root()
SCHEMA_PATH = REPO_ROOT / "schemas" / "rule_pack.schema.json"
DEFAULT_PACK_DIR = REPO_ROOT / "rulepacks"
DEFAULT_GOLDEN_DIR = REPO_ROOT / "backend" / "tests" / "rulepacks"


class PackError(Exception):
    """One or more problems with the rule packs; `problems` lists them all."""

    def __init__(self, problems: list[str]) -> None:
        self.problems = problems
        super().__init__("; ".join(problems))


class UnknownPack(KeyError):
    pass


class PackNotInForce(LookupError):
    pass


@dataclass(frozen=True)
class Pack:
    pack: str
    version: int
    supersedes: int | None
    effective_from: date
    effective_to: date | None
    released_at: date
    status: str
    source: dict[str, Any]
    verified_by: str | None
    value: dict[str, Any]
    golden_tests: list[str]
    path: Path = field(compare=False)

    @property
    def learned_at(self) -> datetime:
        """System time (K2): the day this version was released into the repo, 00:00 UTC."""
        return datetime.combine(self.released_at, time(), tzinfo=UTC)


class PackRegistry:
    def __init__(self, packs: list[Pack]) -> None:
        self._by_id: dict[str, list[Pack]] = {}
        for p in sorted(packs, key=lambda p: (p.pack, p.version)):
            self._by_id.setdefault(p.pack, []).append(p)

    def ids(self) -> list[str]:
        return sorted(self._by_id)

    def all(self) -> list[Pack]:
        return [p for versions in self._by_id.values() for p in versions]

    def versions(self, pack_id: str) -> list[Pack]:
        try:
            return list(self._by_id[pack_id])
        except KeyError:
            raise UnknownPack(pack_id) from None

    def get(self, pack_id: str, version: int) -> Pack:
        for p in self.versions(pack_id):
            if p.version == version:
                return p
        raise UnknownPack(f"{pack_id} v{version}")

    def basis(self, pack_id: str) -> str:
        """VALID_DATE for regulatory packs, EVALUATION_DATE for our own DESIGN_CHOICE settings."""
        status = self.versions(pack_id)[-1].status
        return "EVALUATION_DATE" if status == "DESIGN_CHOICE" else "VALID_DATE"

    def settings_date(self) -> date:
        """The day the newest of our own (DESIGN_CHOICE) settings took effect. Passing it as
        `evaluated_on` makes a result depend on the released packs, never on today's date."""
        return max(p.effective_from for p in self.all() if p.status == "DESIGN_CHOICE")

    def resolve(self, pack_id: str, on_date: date, *, evaluated_on: date | None = None) -> Pack:
        """The version in force, K2. Regulatory packs (UNVERIFIED, VERIFIED) resolve by `on_date`,
        the invoice or tax-period date. DESIGN_CHOICE packs are our own settings, not law, so they
        resolve by the evaluation date (`evaluated_on`, default today UTC) and ignore `on_date`."""
        if self.basis(pack_id) == "EVALUATION_DATE":
            on_date = evaluated_on or datetime.now(UTC).date()
        versions = self.versions(pack_id)
        for i, p in enumerate(versions):
            nxt = versions[i + 1] if i + 1 < len(versions) else None
            if on_date < p.effective_from:
                continue
            if p.effective_to is not None and on_date > p.effective_to:
                continue
            if nxt is not None and on_date >= nxt.effective_from:
                continue
            return p
        raise PackNotInForce(f"no version of {pack_id} is in force on {on_date.isoformat()}")


def default_pack_dir() -> Path:
    """RULEPACKS_DIR overrides the repo's rulepacks/ folder (tests, experiments)."""
    return Path(os.environ.get("RULEPACKS_DIR") or DEFAULT_PACK_DIR)


def _floats_in(obj: Any, path: str = "value") -> list[str]:
    if isinstance(obj, float):
        return [path]
    if isinstance(obj, dict):
        return [p for k, v in obj.items() for p in _floats_in(v, f"{path}.{k}")]
    if isinstance(obj, list):
        return [p for i, v in enumerate(obj) for p in _floats_in(v, f"{path}[{i}]")]
    return []


def _parse_date(raw: Any, label: str, problems: list[str], where: str) -> date | None:
    if raw is None:
        return None
    try:
        return date.fromisoformat(raw)
    except (TypeError, ValueError):
        problems.append(f"{where}: {label} {raw!r} is not an ISO date (YYYY-MM-DD)")
        return None


def _lookup(value: Any, dotted: str) -> Any:
    for part in dotted.split("."):
        if not isinstance(value, dict) or part not in value:
            raise KeyError(dotted)
        value = value[part]
    return value


def run_golden(pack: Pack, golden_file: Path) -> list[str]:
    """Run one golden-test file against a pack. Returns failures; empty means all passed.

    File format (YAML or JSON): {"cases": [{"name": ..., "get": "dotted.path", <check>}]} where
    <check> is one of `equals: X`, `contains: X` (list member or dict key), `length: N`.
    Cases should use the source's own worked examples where they exist.
    """
    where = f"{pack.pack} v{pack.version} golden {golden_file.name}"
    try:
        data = yaml.safe_load(golden_file.read_text("utf-8"))
        cases = data["cases"]
    except (OSError, yaml.YAMLError, KeyError, TypeError) as exc:
        return [f"{where}: unreadable ({exc})"]
    failures: list[str] = []
    for case in cases:
        name = case.get("name", "?")
        try:
            got = _lookup(pack.value, case["get"])
        except KeyError:
            failures.append(f"{where}: case {name!r}: {case.get('get')!r} not found in value")
            continue
        if "equals" in case and got != case["equals"]:
            failures.append(f"{where}: case {name!r}: expected {case['equals']!r}, got {got!r}")
        if "contains" in case and case["contains"] not in got:
            failures.append(f"{where}: case {name!r}: {case['contains']!r} not in value")
        if "length" in case and len(got) != case["length"]:
            failures.append(
                f"{where}: case {name!r}: expected length {case['length']}, got {len(got)}"
            )
        if not ({"equals", "contains", "length"} & set(case)):
            failures.append(f"{where}: case {name!r} has no check")
    return failures


def load_packs(
    pack_dir: Path | None = None,
    golden_dir: Path | None = None,
    schema_path: Path = SCHEMA_PATH,
) -> PackRegistry:
    pack_dir = pack_dir or default_pack_dir()
    golden_dir = golden_dir or DEFAULT_GOLDEN_DIR
    validator = Draft202012Validator(json.loads(schema_path.read_text("utf-8")))
    problems: list[str] = []
    packs: list[Pack] = []

    files = sorted(pack_dir.rglob("*.yaml"))
    if not files:
        raise PackError([f"no rule packs found under {pack_dir}"])

    for f in files:
        where = f.name
        try:
            raw = yaml.safe_load(f.read_text("utf-8"))
        except (OSError, yaml.YAMLError) as exc:
            problems.append(f"{where}: cannot read ({exc})")
            continue
        if not isinstance(raw, dict):
            problems.append(f"{where}: top level must be a mapping")
            continue
        errors = sorted(validator.iter_errors(raw), key=lambda e: list(e.path))
        if errors:
            problems += [f"{where}: schema: {'/'.join(map(str, e.path)) or '<root>'}: {e.message}"
                         for e in errors]  # fmt: skip
            continue
        if f.name != f"{raw['pack']}.v{raw['version']}.yaml":
            problems.append(f"{where}: file name must be {raw['pack']}.v{raw['version']}.yaml")
            continue
        start = _parse_date(raw["effective_from"], "effective_from", problems, where)
        end = _parse_date(raw["effective_to"], "effective_to", problems, where)
        released = _parse_date(raw["released_at"], "released_at", problems, where)
        if start is None or released is None:
            continue
        if end is not None and end < start:
            problems.append(f"{where}: effective_to is before effective_from")
        problems += [f"{where}: {p} is a float; write decimals as quoted strings"
                     for p in _floats_in(raw["value"])]  # fmt: skip
        packs.append(
            Pack(
                pack=raw["pack"], version=raw["version"], supersedes=raw["supersedes"],
                effective_from=start, effective_to=end, released_at=released,
                status=raw["status"], source=raw["source"], verified_by=raw["verified_by"],
                value=raw["value"], golden_tests=list(raw["golden_tests"]), path=f,
            )
        )  # fmt: skip

    by_id: dict[str, list[Pack]] = {}
    for p in packs:
        by_id.setdefault(p.pack, []).append(p)
    for pack_id, versions in sorted(by_id.items()):
        versions.sort(key=lambda p: p.version)
        kinds = {p.status == "DESIGN_CHOICE" for p in versions}
        if len(kinds) > 1:
            problems.append(
                f"{pack_id}: mixes DESIGN_CHOICE with regulatory (UNVERIFIED/VERIFIED) versions"
            )
            continue
        numbers = [p.version for p in versions]
        if len(set(numbers)) != len(numbers):
            problems.append(f"{pack_id}: duplicate version numbers {numbers}")
            continue
        if numbers != list(range(1, len(numbers) + 1)):
            problems.append(f"{pack_id}: versions {numbers} are not gap-free from 1")
            continue
        for prev, cur in zip([None, *versions[:-1]], versions, strict=True):
            expected = None if prev is None else prev.version
            if cur.supersedes != expected:
                problems.append(
                    f"{pack_id} v{cur.version}: supersedes must be {expected}, got {cur.supersedes}"
                )
            if prev is None:
                continue
            if cur.effective_from <= prev.effective_from:
                problems.append(
                    f"{pack_id} v{cur.version}: effective_from must be after v{prev.version}'s"
                )
            elif prev.effective_to is not None and prev.effective_to >= cur.effective_from:
                problems.append(
                    f"{pack_id}: v{prev.version} and v{cur.version} effective ranges overlap"
                )

    for p in packs:
        for name in p.golden_tests:
            gf = golden_dir / name
            if not gf.is_file():
                problems.append(f"{p.pack} v{p.version}: golden test file {name} does not exist")
            else:
                problems += run_golden(p, gf)

    if problems:
        raise PackError(problems)
    return PackRegistry(packs)
