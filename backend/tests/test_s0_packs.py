import ast
import re
from datetime import UTC, date, datetime
from pathlib import Path

import pytest
import yaml
from fastapi.testclient import TestClient

from app.rules.packs import (
    DEFAULT_PACK_DIR,
    PackError,
    PackNotInForce,
    UnknownPack,
    load_packs,
)

BACKEND = Path(__file__).resolve().parents[1]
RULES_DIR = BACKEND / "app" / "rules"


def _pack(**over):
    p = {
        "pack": "gst.example", "version": 1, "supersedes": None,
        "effective_from": "2017-07-01", "effective_to": None, "released_at": "2026-12-06",
        "status": "DESIGN_CHOICE",
        "source": {"url": None, "citation": "test", "fetched_at": None, "sha256": None},
        "verified_by": None, "value": {"limit": "1.00"}, "golden_tests": [],
    }  # fmt: skip
    p.update(over)
    return p


def _write(root: Path, pack: dict, name: str | None = None) -> Path:
    name = name or f"{pack['pack']}.v{pack['version']}.yaml"
    f = root / "gst" / name
    f.parent.mkdir(parents=True, exist_ok=True)
    f.write_text(yaml.safe_dump(pack, sort_keys=False), "utf-8")
    return f


def _golden_dir(tmp_path: Path) -> Path:
    return tmp_path.with_name(tmp_path.name + "-golden")  # outside the pack dir


def _load(tmp_path: Path):
    return load_packs(tmp_path, golden_dir=_golden_dir(tmp_path))


def test_k1_existing_starter_packs_load():
    reg = load_packs()
    assert {"gst.tolerances", "gst.banned_phrases"} <= set(reg.ids())
    tol = reg.get("gst.tolerances", 1)
    assert tol.value["line_amount_inr"] == "1.00" and tol.status == "DESIGN_CHOICE"
    assert "eligible for ITC" in reg.get("gst.banned_phrases", 1).value["phrases"]


def test_k1_valid_pack_in_tmp_dir_loads(tmp_path):
    _write(tmp_path, _pack())
    assert _load(tmp_path).get("gst.example", 1).value == {"limit": "1.00"}


def _expect(tmp_path, fragment: str):
    with pytest.raises(PackError) as exc:
        _load(tmp_path)
    assert fragment in str(exc.value), str(exc.value)


def test_k1_invalid_pack_fails_startup_bad_status(tmp_path):
    _write(tmp_path, _pack(status="MAYBE"))
    _expect(tmp_path, "schema")


def test_k1_invalid_pack_fails_startup_verified_without_verified_by(tmp_path):
    _write(tmp_path, _pack(status="VERIFIED"))
    _expect(tmp_path, "verified_by")


def test_k1_invalid_pack_fails_startup_missing_field(tmp_path):
    p = _pack()
    del p["value"]
    _write(tmp_path, p)
    _expect(tmp_path, "'value' is a required property")


def test_k1_invalid_pack_fails_startup_missing_released_at(tmp_path):
    p = _pack()
    del p["released_at"]
    _write(tmp_path, p)
    _expect(tmp_path, "released_at")


def test_k1_invalid_pack_fails_startup_supersedes_gap(tmp_path):
    _write(tmp_path, _pack())
    _write(tmp_path, _pack(version=3, supersedes=2, effective_from="2026-12-06"))
    _expect(tmp_path, "not gap-free")


def test_k1_invalid_pack_fails_startup_wrong_supersedes(tmp_path):
    _write(tmp_path, _pack())
    _write(tmp_path, _pack(version=2, supersedes=None, effective_from="2026-12-06"))
    _expect(tmp_path, "supersedes must be 1")


def test_k1_invalid_pack_fails_startup_overlap(tmp_path):
    _write(tmp_path, _pack(effective_to="2026-12-31"))
    _write(tmp_path, _pack(version=2, supersedes=1, effective_from="2026-12-06"))
    _expect(tmp_path, "overlap")
    for f in (tmp_path / "gst").glob("*"):
        f.unlink()
    _write(tmp_path, _pack())
    _write(tmp_path, _pack(version=2, supersedes=1, effective_from="2017-07-01"))
    _expect(tmp_path, "effective_from must be after")


def test_k1_invalid_pack_fails_startup_file_name_mismatch(tmp_path):
    _write(tmp_path, _pack(), name="gst.other.v1.yaml")
    _expect(tmp_path, "file name must be gst.example.v1.yaml")


def test_k1_invalid_pack_fails_startup_missing_golden_file(tmp_path):
    _write(tmp_path, _pack(golden_tests=["nope.yaml"]))
    _expect(tmp_path, "golden test file nope.yaml does not exist")


def test_k1_invalid_pack_fails_startup_float_and_bad_date(tmp_path):
    _write(tmp_path, _pack(value={"rate": 0.18}))
    _expect(tmp_path, "is a float")
    (tmp_path / "gst" / "gst.example.v1.yaml").unlink()
    _write(tmp_path, _pack(effective_from="2017-13-45"))
    _expect(tmp_path, "not an ISO date")


def test_k1_unquoted_yaml_date_is_rejected(tmp_path):
    f = _write(tmp_path, _pack())
    f.write_text(f.read_text("utf-8").replace("'2017-07-01'", "2017-07-01"), "utf-8")
    _expect(tmp_path, "schema")


def test_k1_empty_pack_dir_fails(tmp_path):
    _expect(tmp_path, "no rule packs found")


def test_k1_golden_tests_are_executed(tmp_path):
    _write(tmp_path, _pack(golden_tests=["g.yaml"]))
    golden = _golden_dir(tmp_path)
    golden.mkdir()
    (golden / "g.yaml").write_text(
        yaml.safe_dump({"cases": [{"name": "limit", "get": "limit", "equals": "1.00"}]}), "utf-8"
    )
    _load(tmp_path)  # passes
    (golden / "g.yaml").write_text(
        yaml.safe_dump({"cases": [{"name": "limit", "get": "limit", "equals": "2.00"}]}), "utf-8"
    )
    _expect(tmp_path, "expected '2.00', got '1.00'")  # a failing golden case stops loading
    (golden / "g.yaml").write_text(
        yaml.safe_dump({"cases": [{"name": "x", "get": "missing", "equals": "1"}]}), "utf-8"
    )
    _expect(tmp_path, "not found in value")


def test_k1_changing_a_value_needs_no_code(tmp_path):
    f = _write(tmp_path, _pack())
    assert _load(tmp_path).get("gst.example", 1).value["limit"] == "1.00"
    f.write_text(f.read_text("utf-8").replace("1.00", "5.00"), "utf-8")
    assert _load(tmp_path).get("gst.example", 1).value["limit"] == "5.00"


def test_k2_resolve_picks_version_by_valid_date(tmp_path):
    _write(tmp_path, _pack())
    _write(tmp_path, _pack(version=2, supersedes=1, effective_from="2026-12-06"))
    reg = _load(tmp_path)
    assert reg.resolve("gst.example", date(2020, 1, 1)).version == 1
    assert reg.resolve("gst.example", date(2026, 12, 5)).version == 1
    assert reg.resolve("gst.example", date(2026, 12, 6)).version == 2
    assert reg.resolve("gst.example", date(2030, 1, 1)).version == 2
    with pytest.raises(PackNotInForce):
        reg.resolve("gst.example", date(2017, 6, 30))
    with pytest.raises(UnknownPack):
        reg.resolve("gst.nope", date(2020, 1, 1))


def test_k2_resolve_respects_effective_to_gap(tmp_path):
    _write(tmp_path, _pack(effective_to="2020-12-31"))
    reg = _load(tmp_path)
    assert reg.resolve("gst.example", date(2020, 12, 31)).version == 1  # effective_to inclusive
    with pytest.raises(PackNotInForce):
        reg.resolve("gst.example", date(2021, 1, 1))


def test_k2_learned_at_equals_released_at(tmp_path):
    _write(tmp_path, _pack(released_at="2026-12-06"))
    p = _load(tmp_path).get("gst.example", 1)
    assert p.learned_at == datetime(2026, 12, 6, 0, 0, tzinfo=UTC)


def test_k1_loader_runs_in_app_lifespan(tmp_path, monkeypatch):
    from app.main import app

    monkeypatch.setenv("RULEPACKS_DIR", str(tmp_path))  # empty dir: loader must fail startup
    with pytest.raises(PackError), TestClient(app):
        pass
    monkeypatch.setenv("RULEPACKS_DIR", str(DEFAULT_PACK_DIR))
    with TestClient(app) as client:
        assert client.get("/health").status_code == 200
        assert "gst.tolerances" in app.state.packs.ids()


# --- K1: no regulatory constants in rule code ---------------------------------------------------

RULE_ID = re.compile(r"^[A-Z][A-Z0-9_]*$")


def _leaf_strings(obj) -> set[str]:
    if isinstance(obj, dict):
        return {s for v in obj.values() for s in _leaf_strings(v)}
    if isinstance(obj, list):
        return {s for v in obj for s in _leaf_strings(v)}
    if obj is None or isinstance(obj, bool):
        return set()
    return {str(obj)}


def find_constants(source: str, pack_values: set[str]) -> list[str]:
    """Literals that must come from packs: numbers other than 0 and 1, and any string equal to a
    value held by a loaded pack. Docstrings, empty strings and RULE_ID constants are allowed."""
    tree = ast.parse(source)
    docstrings = {
        id(n.value)
        for n in ast.walk(tree)
        if isinstance(n, ast.Expr) and isinstance(n.value, ast.Constant)
    }
    found = []
    for n in ast.walk(tree):
        if not isinstance(n, ast.Constant) or id(n) in docstrings or isinstance(n.value, bool):
            continue
        v = n.value
        if isinstance(v, int | float | complex) and v not in (0, 1):
            found.append(f"line {n.lineno}: number {v!r}")
        elif isinstance(v, str) and v != "":
            if v in pack_values:
                found.append(f"line {n.lineno}: string {v!r} equals a pack value")
            elif not RULE_ID.match(v) and v.strip() in pack_values:
                found.append(f"line {n.lineno}: string {v!r} equals a pack value")
    return found


def test_k1_no_regulatory_constants_in_rule_code():
    values = {s for p in load_packs().all() for s in _leaf_strings(p.value)}
    assert values, "no pack values loaded"
    problems = []
    for f in sorted(RULES_DIR.rglob("*.py")):
        problems += [f"{f.name}: {m}" for m in find_constants(f.read_text("utf-8"), values)]
    assert not problems, "\n".join(problems)


def test_k1_constants_scanner_detects_leaks():
    values = {"1.00", "eligible for ITC", "27"}
    src = 'TOL = "1.00"\nrate = 18\nok = 1\nRULE = "GSTIN_CHECKSUM"\n"""doc"""\nx = "27"\n'
    found = find_constants(src, values)
    assert any("'1.00'" in m for m in found)
    assert any("number 18" in m for m in found)
    assert any("'27'" in m for m in found)
    assert not any("GSTIN_CHECKSUM" in m or m.endswith("number 1") for m in found)
