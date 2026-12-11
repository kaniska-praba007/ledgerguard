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
    reg = _two_versions(tmp_path, status="UNVERIFIED")
    assert reg.basis("gst.example") == "VALID_DATE"
    assert reg.resolve("gst.example", date(2020, 1, 1)).version == 1
    assert reg.resolve("gst.example", date(2026, 12, 5)).version == 1
    assert reg.resolve("gst.example", date(2026, 12, 6)).version == 2
    assert reg.resolve("gst.example", date(2030, 1, 1)).version == 2
    with pytest.raises(PackNotInForce):
        reg.resolve("gst.example", date(2017, 6, 30))
    with pytest.raises(UnknownPack):
        reg.resolve("gst.nope", date(2020, 1, 1))


def _two_versions(tmp_path, status):
    _write(tmp_path, _pack(status=status))
    _write(tmp_path, _pack(status=status, version=2, supersedes=1, effective_from="2026-12-06"))
    return _load(tmp_path)


def test_k2_regulatory_pack_ignores_evaluation_date(tmp_path):
    reg = _two_versions(tmp_path, "UNVERIFIED")
    # invoice dated before v2, evaluated after v2 came into force: still v1
    got = reg.resolve("gst.example", date(2026, 11, 5), evaluated_on=date(2027, 1, 1))
    assert got.version == 1


def test_k2_design_choice_pack_resolves_by_evaluation_date(tmp_path):
    reg = _two_versions(tmp_path, status="DESIGN_CHOICE")
    assert reg.basis("gst.example") == "EVALUATION_DATE"
    old_invoice = date(2026, 11, 5)
    assert reg.resolve("gst.example", old_invoice, evaluated_on=date(2026, 12, 5)).version == 1
    assert reg.resolve("gst.example", old_invoice, evaluated_on=date(2026, 12, 6)).version == 2
    assert reg.resolve("gst.example", old_invoice).version == 2  # default: today (UTC)
    # the invoice date does not matter for our own settings
    assert reg.resolve("gst.example", date(2001, 1, 1), evaluated_on=date(2026, 12, 6)).version == 2


def test_k1_pack_mixing_design_choice_and_regulatory_fails(tmp_path):
    _write(tmp_path, _pack(status="DESIGN_CHOICE"))
    _write(
        tmp_path, _pack(status="UNVERIFIED", version=2, supersedes=1, effective_from="2026-12-06")
    )
    _expect(tmp_path, "mixes DESIGN_CHOICE with regulatory")


def test_k2_resolve_respects_effective_to_gap(tmp_path):
    _write(tmp_path, _pack(status="UNVERIFIED", effective_to="2020-12-31"))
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
# Lowercase snake_case strings are extraction field names and dict keys (the contract with lane A),
# not regulation. Upper-case names that merely identify an algorithm this code implements or a
# part defined by a pack are listed explicitly, so a state name or code can never slip through.
FIELD_NAME = re.compile(r"^[a-z][a-z0-9_]*$")
IMPLEMENTED_NAMES = {"LUHN_MOD_36", "STATE_CODE", "ALWAYS"}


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
            if FIELD_NAME.match(v) or v in IMPLEMENTED_NAMES:
                continue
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
    # field names pass, but a state name that is also upper snake does not
    src2 = 'a = "supplier_gstin"\nb = "KARNATAKA"\n'
    found2 = find_constants(src2, {"supplier_gstin", "KARNATAKA"})
    assert len(found2) == 1 and "KARNATAKA" in found2[0]


def test_k1_all_starter_packs_load_with_expected_status():
    reg = load_packs()
    status = {pid: reg.versions(pid)[-1].status for pid in reg.ids()}
    assert status == {
        "gst.banned_phrases": "DESIGN_CHOICE",
        "gst.credit_utilisation": "UNVERIFIED",
        "gst.financial_year": "UNVERIFIED",
        "gst.gstin_format": "UNVERIFIED",
        "gst.invoice_required_fields": "UNVERIFIED",
        "gst.state_codes": "UNVERIFIED",
        "gst.tax_rates_demo": "UNVERIFIED",
        "gst.timing_windows": "UNVERIFIED",
        "gst.tolerances": "DESIGN_CHOICE",
        "ops.agent_budget": "DESIGN_CHOICE",
        "ops.approver_matrix": "DESIGN_CHOICE",
        "ops.ask": "DESIGN_CHOICE",
        "ops.ca_routing": "UNVERIFIED",
        "ops.learning": "DESIGN_CHOICE",
        "ops.agent_schedule": "DESIGN_CHOICE",
        "ops.draft_checks": "DESIGN_CHOICE",
        "ops.gstin_verification": "DESIGN_CHOICE",
    }
    assert all(p.verified_by is None for p in reg.all())  # nothing is CA-verified yet


def test_k1_fetched_packs_record_url_date_and_sha256():
    reg = load_packs()
    for pid in ("gst.state_codes", "gst.gstin_format", "gst.invoice_required_fields",
                "gst.timing_windows"):  # fmt: skip
        p = reg.get(pid, 1)
        assert p.source["url"].startswith("https://"), pid
        assert re.fullmatch(r"[0-9a-f]{64}", p.source["sha256"]), pid
        assert p.source["fetched_at"] == "2026-12-06", pid
        assert p.golden_tests, f"{pid} has no golden tests"
    # official hosts only
    hosts = ("gst.gov.in", "cbic-gst.gov.in", "cbic.gov.in", "tutorial.gst.gov.in")
    for p in reg.all():
        if p.source["url"]:
            assert p.source["url"].split("/")[2].endswith(hosts), p.pack


def test_k1_unfetchable_values_stay_labelled_stubs():
    reg = load_packs()
    rates = reg.get("gst.tax_rates_demo", 1)
    assert rates.value == {"stub": True, "hsn_rates": {}}
    assert rates.source["sha256"] is None and "STUB" in rates.source["citation"]
    gstin = reg.get("gst.gstin_format", 1).value
    assert gstin["character_sets"]["status"] == "STUB"


def test_k2_tolerances_v2_adds_field_confidence_min_and_v1_is_unchanged():
    reg = load_packs()
    v1, v2 = reg.get("gst.tolerances", 1), reg.get("gst.tolerances", 2)
    assert "field_confidence_min" not in v1.value
    assert v2.supersedes == 1 and v2.status == "DESIGN_CHOICE"
    assert v2.value == {**v1.value, "field_confidence_min": "0.80"}
    # DESIGN_CHOICE: resolved by evaluation date, so a November invoice evaluated today gets v2
    assert reg.basis("gst.tolerances") == "EVALUATION_DATE"
    nov_invoice = date(2026, 11, 5)
    assert reg.resolve("gst.tolerances", nov_invoice, evaluated_on=date(2026, 12, 5)).version == 1
    assert reg.resolve("gst.tolerances", nov_invoice, evaluated_on=date(2026, 12, 6)).version == 2
    # regulatory packs resolve by the invoice date
    assert reg.basis("gst.timing_windows") == "VALID_DATE"


def _pack_driven_check(payload: str, algo: dict) -> str:
    """Luhn mod N from the pack's own parameters (what the PR-2 rule will do)."""
    alphabet, base = algo["alphabet"], algo["base"]
    weights = algo["weights_from_right_of_payload"]
    total = 0
    for i, ch in enumerate(reversed(payload)):
        product = alphabet.index(ch) * weights[i % len(weights)]
        total += product // base + product % base
    return alphabet[(base - total % base) % base]


def _stdnum_style_checksum(number: str, alphabet: str) -> int:
    """The formulation documented in python-stdnum's luhn.checksum (secondary source)."""
    n = len(alphabet)
    values = tuple(alphabet.index(c) for c in reversed(number))
    return (sum(values[::2]) + sum(sum(divmod(v * 2, n)) for v in values[1::2])) % n


def test_k1_gstin_checksum_pack_describes_a_computable_named_algorithm():
    algo = load_packs().get("gst.gstin_format", 1).value["checksum_algorithm"]
    assert algo["algorithm"] == "LUHN_MOD_36" and algo["status"] == "UNVERIFIED"
    assert algo["verification"]["status"] == "NOT_VERIFIED"  # nothing checked against real GSTINs
    assert "SECONDARY" in algo["secondary_source"]["label"]
    assert all(h.startswith("https://") for h in algo["secondary_source"]["urls"])
    assert len(algo["synthetic_examples"]) >= 3
    for ex in algo["synthetic_examples"]:
        assert len(ex["payload"]) == algo["payload_length"]
        assert "SYNTHETIC" in ex["note"]
        # two independent formulations agree with the pack's recorded check character
        assert _pack_driven_check(ex["payload"], algo) == ex["check_character"]
        full = ex["payload"] + ex["check_character"]
        assert _stdnum_style_checksum(full, algo["alphabet"]) == 0
        bad = (
            ex["payload"]
            + algo["alphabet"][(algo["alphabet"].index(ex["check_character"]) + 1) % algo["base"]]
        )
        assert _stdnum_style_checksum(bad, algo["alphabet"]) != 0
