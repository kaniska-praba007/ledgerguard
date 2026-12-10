"""S2 PR 1: the story contract (docs/plans/S1-mock-v3.md §5; S2 plan §2).

The mock's own snapshots (exported read-only from web/ for each demo date into
tests/fixtures/mock_v3/) must parse and serialise back byte-for-byte, and every interface in
web/src/lib/story/types.ts must match its Pydantic mirror field by field, so the frontend can swap
its mock source for the API with no screen change.
"""

import json
import re
from pathlib import Path

import pytest
from fastapi.testclient import TestClient
from pydantic import TypeAdapter, ValidationError

from app.api.models import story as m
from app.main import app
from app.runtime.catch_up import RUN_TOKEN_ENV
from app.runtime.local import LocalRuntime
from app.runtime.port import AgentRuntime, WatcherRequest

ROOT = Path(__file__).resolve().parents[2]
TYPES_TS = ROOT / "web" / "src" / "lib" / "story" / "types.ts"
FIXTURES = Path(__file__).parent / "fixtures" / "mock_v3"
DEMO_DATES = ["2026-12-09", "2026-12-10", "2026-12-11", "2026-12-14", "2026-12-20", "2027-01-14"]

ACTIONS = TypeAdapter(m.Action)
CASES = TypeAdapter(m.Case)


def _fixture(day: str) -> dict:
    return json.loads((FIXTURES / f"snapshot-{day}.json").read_text("utf-8"))


# ---------- The mock's snapshots round-trip ----------


@pytest.mark.parametrize("day", DEMO_DATES)
def test_s2_contract_mock_snapshot_roundtrips(day):
    raw = _fixture(day)
    snap = m.StorySnapshot.model_validate(raw)
    assert json.loads(snap.model_dump_json()) == raw


def test_s2_contract_nullable_kept_optional_omitted():
    raw = _fixture("2026-12-09")
    raw["latestCapture"], raw["close"] = None, None
    out = m.StorySnapshot.model_validate(raw).model_dump(mode="json")
    assert out["latestCapture"] is None and out["close"] is None  # TS: X | null, always present
    chase = next(c for c in out["cases"] if c["kind"] == "supplier_chase")
    assert "fixedOn" not in chase and "verifiedOn" not in chase  # TS: x?, omitted when unset
    assert "plan" not in out and "feed" not in out  # additions are optional


def test_s2_contract_rejects_float_money_and_unknown_keys():
    raw = _fixture("2026-12-14")
    bad = json.loads(json.dumps(raw))
    bad["month"]["toPay"] = 31600.0
    with pytest.raises(ValidationError):
        m.StorySnapshot.model_validate(bad)
    bad = json.loads(json.dumps(raw))
    bad["month"]["toPay"] = "31600"  # two decimal places, always
    with pytest.raises(ValidationError):
        m.StorySnapshot.model_validate(bad)
    bad = json.loads(json.dumps(raw))
    bad["month"]["surprise"] = "1.00"
    with pytest.raises(ValidationError):
        m.StorySnapshot.model_validate(bad)


def test_s2_contract_case_union_by_kind():
    raw = _fixture("2026-12-10")
    kinds = {type(CASES.validate_python(c)).__name__ for c in raw["cases"]}
    assert kinds == {"ChaseCase", "UnknownRecordCase", "RateCase"}
    with pytest.raises(ValidationError):
        CASES.validate_python({**raw["cases"][0], "kind": "value_mismatch"})


# ---------- types.ts and the Pydantic mirror agree field by field ----------

INTERFACE = re.compile(r"export interface (\w+)(?:<\w+>)? \{(.*?)\n\}", re.S)
FIELD = re.compile(r"^  (\w+)(\??):", re.M)

MIRRORS = {
    "Sourced": m.Sourced[int],
    "Business": m.Business,
    "Person": m.Person,
    "Supplier": m.Supplier,
    "BillLine": m.BillLine,
    "Bill": m.Bill,
    "MonthFigures": m.MonthFigures,
    "CalendarMark": m.CalendarMark,
    "MonthCalendar": m.MonthCalendar,
    "CaseEvent": m.CaseEvent,
    "ChaseCase": m.ChaseCase,
    "UnknownRecordCase": m.UnknownRecordCase,
    "RateCase": m.RateCase,
    "CaFlag": m.CaFlag,
    "UploadRecord": m.UploadRecord,
    "MonthClose": m.MonthClose,
    "Capture": m.Capture,
    "StorySnapshot": m.StorySnapshot,
}

# The S2 additions (plan §2.3), all optional. Anything else extra on the backend side is drift.
ADDED = {
    "CaseEvent": {"decisionId"},
    "ChaseCase": {"passportClosed"},
    "UnknownRecordCase": {"events"},
    "RateCase": {"events"},
    "CaFlag": {"decision"},
    "UploadRecord": {"sha256"},
    "StorySnapshot": {"plan", "feed", "proposals", "learnedRules"},
}


def _ts_interfaces() -> dict[str, dict[str, bool]]:
    """{interface: {field: optional}} from types.ts (read-only)."""
    text = TYPES_TS.read_text("utf-8")
    return {
        name: {f: bool(q) for f, q in FIELD.findall(body)} for name, body in INTERFACE.findall(text)
    }


def _model_fields(model) -> dict[str, bool]:
    return {(i.alias or n): not i.is_required() for n, i in model.model_fields.items()}


@pytest.mark.parametrize("name", sorted(MIRRORS))
def test_s2_contract_matches_types_ts(name):
    if not TYPES_TS.exists():
        pytest.skip("web/ not checked out")
    ts = _ts_interfaces()[name]
    py = _model_fields(MIRRORS[name])
    added = ADDED.get(name, set())
    assert set(py) - set(ts) == added, "backend-only fields must be listed as S2 additions"
    assert set(ts) <= set(py), "every types.ts field has a mirror"
    for field, optional in ts.items():
        assert py[field] == optional, f"{name}.{field}: optional in TS = {optional}"
    assert all(py[f] for f in added), "additions must be optional"


def test_s2_contract_action_types_match_types_ts():
    if not TYPES_TS.exists():
        pytest.skip("web/ not checked out")
    text = TYPES_TS.read_text("utf-8")
    ts_types = set(re.findall(r'\{ type: "(\w+)"', text))
    ours = {a.model_fields["type"].annotation.__args__[0] for a in m.Action.__args__[0].__args__}
    assert ts_types <= ours
    assert ours - ts_types == {
        "capture_corrected", "proposal_approved", "proposal_skipped",
        "rule_accepted", "rule_declined", "rule_ca_approved", "case_closed",
    }  # fmt: skip


# ---------- Actions ----------

MOCK_ACTIONS = [
    {"type": "message_opened", "caseId": "case-0457", "round": 1, "lang": "kn"},
    {"type": "message_sent", "caseId": "case-0457", "round": 1},
    {"type": "call_chosen", "caseId": "case-0457"},
    {"type": "unknown_decided", "caseId": "ims-tiles", "choice": "reject"},
    {"type": "unknown_decision_undone", "caseId": "ims-tiles"},
    {"type": "capture_confirmed", "billId": "hosur-004"},
    {"type": "deposit_confirmed", "period": "2026-11"},
    {"type": "portal_action_recorded", "caseId": "ims-tiles"},
    {"type": "ca_decided", "flagId": "p5-own-shop-tiles", "option": "temporary", "note": "Ask"},
    {"type": "signed_off", "period": "2026-11", "note": "Reviewed"},
    {"type": "proposal_approved", "proposalId": "pr-1"},
    {"type": "case_closed", "caseId": "case-0457", "note": "In the December 2B"},
]


@pytest.mark.parametrize("raw", MOCK_ACTIONS, ids=[a["type"] for a in MOCK_ACTIONS])
def test_s2_contract_action_roundtrips(raw):
    action = ACTIONS.validate_python(raw)
    assert ACTIONS.dump_python(action, mode="json") == raw


def test_s2_contract_action_rejects_l3_and_bad_shapes():
    for bad in (
        {"type": "file_return", "period": "2026-11"},  # L3 does not exist
        {"type": "chase_opened", "caseId": "case-0457", "round": 3, "lang": "kn"},
        {"type": "unknown_decided", "caseId": "ims-tiles", "choice": "accept"},
        {"type": "capture_confirmed", "billId": "hosur-004", "amount": "1.00"},
    ):
        with pytest.raises(ValidationError):
            ACTIONS.validate_python(bad)


# ---------- Routes ----------

client = TestClient(app)


def test_s2_contract_routes_in_openapi():
    paths = client.get("/openapi.json").json()["paths"]
    for path in (
        "/api/me",
        "/api/me/prefs",
        "/api/businesses/{business_id}/snapshot",
        "/api/cases/{case_id}",
        "/api/businesses/{business_id}/actions",
        "/api/businesses/{business_id}/imports",
        "/api/businesses/{business_id}/figures/{period}/trace",
        "/api/agent-runs/tick",
        "/api/businesses/{business_id}/runs",
        "/api/supplier-responses/{token}",
        "/api/businesses/{business_id}/demo/reset",
    ):
        assert path in paths


def test_s2_contract_stubs_answer_501():
    assert client.get("/api/businesses/sri-murugan/snapshot?as_of=2026-12-09").status_code == 501
    action = {"type": "call_chosen", "caseId": "case-0457"}
    assert client.post("/api/businesses/sri-murugan/actions", json=action).status_code == 501
    bad = {"type": "file_return"}
    assert client.post("/api/businesses/sri-murugan/actions", json=bad).status_code == 422


RUN_ROUTES = ["/api/agent-runs/tick", "/api/businesses/sri-murugan/runs?as_of=2026-12-14"]


@pytest.mark.parametrize("path", RUN_ROUTES)
def test_s2_run_routes_need_token(path, monkeypatch):
    monkeypatch.setenv(RUN_TOKEN_ENV, "s3cret-token")
    assert client.post(path).status_code == 401
    assert client.post(path, headers={"Authorization": "Bearer wrong"}).status_code == 401
    assert client.post(path, headers={"Authorization": "Basic s3cret-token"}).status_code == 401
    ok = client.post(path, headers={"Authorization": "Bearer s3cret-token"})
    assert ok.status_code == 501  # past the token check; implemented in PR 4


@pytest.mark.parametrize("path", RUN_ROUTES)
def test_s2_run_routes_401_when_server_has_no_token(path, monkeypatch):
    monkeypatch.delenv(RUN_TOKEN_ENV, raising=False)
    assert client.post(path, headers={"Authorization": "Bearer "}).status_code == 401
    assert client.post(path, headers={"Authorization": "Bearer anything"}).status_code == 401


# ---------- The runtime port ----------


def test_s2_port_has_watcher_and_local_runtime_conforms():
    assert hasattr(AgentRuntime, "run_watcher")
    runtime = LocalRuntime(document_agent=None)  # type: ignore[arg-type]
    for name in ("run_document", "run_exception", "run_resolution", "run_watcher"):
        assert callable(getattr(runtime, name))
    with pytest.raises(NotImplementedError):
        runtime.run_watcher(
            WatcherRequest(
                client_id=1, period="2026-11", run_kind="GOV_LIST", as_of=None, packs=None
            )  # type: ignore[arg-type]
        )
