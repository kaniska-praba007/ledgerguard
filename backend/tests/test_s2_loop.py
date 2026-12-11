"""The monthly loop on the sample business (Sri Murugan Stores, SYNTHETIC): November's month from
the 8th of December to the 14th of January, with no model key, then everything that can get in
its way."""

import json
import shutil
from dataclasses import replace
from datetime import date

import pytest
from fastapi.testclient import TestClient
from sqlmodel import Session, select

from app.agents import month_steps
from app.agents.budget import AgentSettings
from app.agents.card import hash_ok
from app.agents.loop import run_up_to, schedule, stored_runs
from app.agents.textmodel import RecordedText
from app.api.models.decision_card import DecisionCardOut
from app.api.models.story import FeedItem, Proposal
from app.audit.chain import verify_chain
from app.db.models import (
    AgentRun,
    Approval,
    AuditEvent,
    DecisionCard,
    ImportBatch,
    Passport,
)
from app.db.session import get_session
from app.main import app
from app.passports.sample import SAMPLE_DIR, load_sample
from app.rules.packs import load_packs
from app.runtime.catch_up import RUN_TOKEN_ENV
from app.runtime.local import LocalRuntime

PACKS = load_packs()
DATES = ["2026-12-08", "2026-12-09", "2026-12-10", "2026-12-11", "2026-12-14", "2026-12-20",
         "2027-01-14"]  # fmt: skip


@pytest.fixture
def business(session):
    client = load_sample(session, PACKS)
    session.commit()
    return client


def go(session, business, day, settings=None, runtime=None):
    return run_up_to(
        session,
        business,
        date.fromisoformat(day),
        PACKS,
        settings or AgentSettings(),
        runtime or LocalRuntime(),
    )


def feed_on(result):
    return [(run.kind, item) for run in result.ran for item in run.result["feed"]]


def proposals(session, business):
    return [p for r in stored_runs(session, business.id) for p in r.result["proposals"]]


def cases(session, business):
    stmt = select(Passport).where(Passport.client_id == business.id)
    return {p.external_ref: p for p in session.exec(stmt)}


def events(session, kind):
    return list(session.exec(select(AuditEvent).where(AuditEvent.event_type == kind)))


def counts(session):
    return tuple(
        len(session.exec(select(model)).all())
        for model in (AgentRun, DecisionCard, Approval, AuditEvent)
    )


# ---------- The month ----------


def test_s2_schedule_takes_the_legal_days_from_the_timing_pack():
    got = [(d.kind, d.due_on.isoformat()) for d in schedule("2026-11", PACKS)]
    assert got == [
        ("IMS_CHECK", "2026-12-08"),
        ("CHASE", "2026-12-09"),
        ("CUTOFF_CHECK", "2026-12-11"),
        ("GOV_LIST", "2026-12-14"),
        ("DEPOSIT", "2026-12-20"),
        ("CLOSURE_CHECK", "2027-01-14"),
    ]


def test_s2_loop_sample_month(session, business):
    # 8th: matched against the IMS view; what needs a look is reported
    r = go(session, business, "2026-12-08")
    lines = {(i["kind"], i.get("caseId"), i["level"]) for _, i in feed_on(r)}
    assert ("returns_matched", None, "L0") in lines
    assert ("mismatch_found", "case-0457", "L1") in lines
    assert ("mismatch_found", "rate-hosur-004", "L1") in lines
    assert any("A-117" in i["summary"] and "bookkeeper" in i["summary"] for _, i in feed_on(r))
    assert proposals(session, business) == []

    # 9th: two drafts in Kannada, both waiting for the owner
    r = go(session, business, "2026-12-09")
    assert [run.kind for run in r.ran] == ["CHASE"]
    chase, corrected = proposals(session, business)
    assert chase["kind"] == "send_chase" and chase["caseId"] == "case-0457"
    assert chase["draft"]["templateId"] == "p-chase-r1-01.kn"
    assert chase["approverRoles"] == ["owner"] and chase["status"] == "pending"
    for expected in ("0457", "₹59,000", "11-12-2026"):
        assert expected in chase["draft"]["text"]
    assert "33EXNLE3604R2ZA" in chase["draft"]["factLine"]
    assert corrected["draft"]["templateId"] == "p-corrected-bill-01.kn"
    assert "A-117" in corrected["draft"]["text"]

    # 10th: the refreshed IMS view shows a record with no bill (an import, not a date)
    r = go(session, business, "2026-12-10")
    assert [run.kind for run in r.ran] == ["IMPORT_CHECK"]
    ((_, tiles),) = feed_on(r)
    assert tiles["caseId"] == "ims-tiles" and tiles["level"] == "L2"
    assert "₹7,200" in tiles["summary"]
    assert proposals(session, business)[-1]["kind"] == "ims_action"

    # 11th: the cut-off passes; 0457 is missed and a second reminder is drafted
    r = go(session, business, "2026-12-11")
    missed, again = [i for _, i in feed_on(r)]
    assert "missed the cut-off" in missed["summary"] and "₹9,000" in missed["summary"]
    assert again["params"]["round"] == 2 and again["params"]["date"] == "2027-01-11"
    assert "11-01-2027" in proposals(session, business)[-1]["draft"]["text"]

    # 14th: the GSTR-2B makes the figures final
    r = go(session, business, "2026-12-14")
    summaries = [i["summary"] for _, i in feed_on(r)]
    assert any("final" in s and "₹31,600" in s for s in summaries)
    assert any("carried" in s and "0457" in s for s in summaries)

    # 20th: the summary and a note for the CA, informing only
    r = go(session, business, "2026-12-20")
    assert {i["level"] for _, i in feed_on(r)} == {"L0"}
    assert any("₹31,600" in i["summary"] for _, i in feed_on(r))

    # nothing has closed, and no case moved state while nobody had approved anything
    assert {p.state for p in cases(session, business).values()} == {"OPEN"}

    # 14th January: 0457 is in the December GSTR-2B: ready to sign, not closed
    r = go(session, business, "2027-01-14")
    ((_, verified),) = feed_on(r)
    assert verified["kind"] == "case_verified" and verified["caseId"] == "case-0457"
    case = cases(session, business)["case-0457"]
    assert case.state == "READY_TO_SIGN" and case.closed_by is None
    stages = [e.payload["stage"] for e in events(session, "CASE_STAGE_CHANGED")]
    assert stages == ["missed", "carried", "verified"]


def test_s2_loop_every_step_has_a_verified_card_and_the_chains_hold(session, business):
    go(session, business, "2027-01-14")
    runs = stored_runs(session, business.id)
    cards = {c.decision_id: c.card for c in session.exec(select(DecisionCard))}
    for run in runs:
        for item in run.result["feed"]:
            FeedItem.model_validate(item)  # the contract's shape
            card = cards[item["decisionId"]]
            assert card["autonomy_level"] == item["level"]
        for p in run.result["proposals"]:
            Proposal.model_validate(p)
            assert cards[p["decisionId"]]["approval"]["required"] is True
    made = {d for run in runs for d in run.decision_ids}
    assert made <= set(cards)
    for card in (cards[d] for d in made):
        assert all(card["verifier"].values())
        assert hash_ok(card, expected_prev_hash=card["prev_hash"] or "")
    assert not events(session, "CARD_REJECTED") and not events(session, "AGENT_STEP_FAILED")
    for chain in {e.chain_id for e in session.exec(select(AuditEvent))}:
        stmt = select(AuditEvent).where(AuditEvent.chain_id == chain).order_by(AuditEvent.seq)
        assert verify_chain(session.exec(stmt)) == [], chain


def test_k7_loop_proposes_but_never_approves(session, business):
    go(session, business, "2027-01-14")
    approvals = list(session.exec(select(Approval)))
    assert approvals
    assert {a.status for a in approvals} == {"PENDING"}
    assert all(a.approved_by is None and a.approved_at is None for a in approvals)
    assert not [p for p in cases(session, business).values() if p.state == "CLOSED"]


def test_s2_loop_running_a_date_again_does_nothing_new(session, business):
    for day in DATES:
        go(session, business, day)
    before = counts(session)
    for day in DATES:
        again = go(session, business, day)
        assert again.ran == []
    assert counts(session) == before


def test_s2_loop_catching_up_in_one_go_gives_the_same_month(session, business):
    go(session, business, "2027-01-14")
    at_once = [i["summary"] for r in stored_runs(session, business.id) for i in r.result["feed"]]
    other = load_sample(session, PACKS)
    session.commit()
    for day in DATES:
        go(session, other, day)
    stepped = [i["summary"] for r in stored_runs(session, other.id) for i in r.result["feed"]]
    assert at_once == stepped


def test_s2_model_down_the_month_still_runs(session, business):
    live = AgentSettings(live_draft_langs=frozenset({"en", "ta", "kn", "hi"}))
    go(session, business, "2027-01-14", live, LocalRuntime(model=RecordedText({})))
    assert cases(session, business)["case-0457"].state == "READY_TO_SIGN"
    drafts = [p["draft"]["text"] for p in proposals(session, business) if p.get("draft")]
    assert len(drafts) == 3 and all(drafts)


# ---------- Kill switch ----------


def test_s2_kill_switch_pauses_the_loop_and_it_resumes(session, business):
    off = AgentSettings(kill_switch=True)
    r = go(session, business, "2026-12-09", off)
    assert r.ran and {run.status for run in r.ran} == {"SKIPPED"}
    assert proposals(session, business) == []
    assert list(session.exec(select(Approval))) == []
    assert {i["level"] for _, i in feed_on(r)} == {"L0"}
    assert go(session, business, "2026-12-09", off).ran == []  # paused once, not every call

    back = go(session, business, "2026-12-09")
    assert {run.status for run in back.ran} == {"DONE"}
    assert [p["kind"] for p in proposals(session, business)] == ["send_chase", "send_chase"]


# ---------- Waiting for a file (NS-31) ----------


def _sample_with(tmp_path, session, change):
    """A copy of the sample whose files arrive differently."""
    root = tmp_path / "synthetic"
    shutil.copytree(SAMPLE_DIR.parent, root)
    path = root / SAMPLE_DIR.name / "manifest.json"
    manifest = json.loads(path.read_text("utf-8"))
    change(manifest)
    path.write_text(json.dumps(manifest), "utf-8")
    client = load_sample(session, PACKS, root / SAMPLE_DIR.name)
    session.commit()
    return client


def _arrives(upload_id, day):
    def change(manifest):
        next(i for i in manifest["imports"] if i["id"] == upload_id)["received_on"] = day

    return change


def test_ns31_a_late_2b_is_asked_for_and_read_when_it_arrives(session, tmp_path):
    business = _sample_with(tmp_path, session, _arrives("upload-2b-nov", "2026-12-16"))
    r = go(session, business, "2026-12-14")
    waiting = next(run for run in r.ran if run.kind == "GOV_LIST")
    assert waiting.status == "WAITING_DATA"
    (nudge,) = waiting.result["proposals"]
    assert nudge["kind"] == "upload_needed" and nudge["approverRoles"] == ["bookkeeper"]
    assert any(i["kind"] == "reminder" for i in waiting.result["feed"])  # and it shows in the feed
    assert go(session, business, "2026-12-15").ran == []

    r = go(session, business, "2026-12-16")
    done = next(run for run in r.ran if run.kind == "GOV_LIST")
    assert (done.status, done.ran_on.isoformat()) == ("DONE", "2026-12-16")


def test_ns31_without_the_next_2b_no_case_moves_on(session, tmp_path):
    business = _sample_with(tmp_path, session, _arrives("upload-2b-dec", "2027-02-20"))
    go(session, business, "2027-01-14")
    closure = [r for r in stored_runs(session, business.id) if r.kind == "CLOSURE_CHECK"]
    assert [r.status for r in closure] == ["WAITING_DATA"]
    assert cases(session, business)["case-0457"].state == "OPEN"


def test_ns31_a_stale_list_is_not_used_to_move_a_case(session, business, monkeypatch):
    real = month_steps.Ctx.__init__

    def strict(self, *args, **kwargs):
        real(self, *args, **kwargs)
        value = {**self.schedule.value, "list_stale_after_days": 0}
        self.schedule = replace(self.schedule, value=value)

    monkeypatch.setattr(month_steps.Ctx, "__init__", strict)
    go(session, business, "2026-12-11")  # the newest view is from the 10th
    cutoff = next(r for r in stored_runs(session, business.id) if r.kind == "CUTOFF_CHECK")
    assert cutoff.status == "WAITING_DATA"
    assert not events(session, "CASE_STAGE_CHANGED")


def test_ns30_an_unverified_rule_alone_cannot_make_a_case_ready_to_sign(
    session, business, monkeypatch
):
    real = month_steps.Ctx.__init__

    def unverified(self, *args, **kwargs):
        real(self, *args, **kwargs)
        self.tolerances = replace(self.tolerances, status="UNVERIFIED")

    monkeypatch.setattr(month_steps.Ctx, "__init__", unverified)
    go(session, business, "2027-01-14")
    assert cases(session, business)["case-0457"].state == "RECHECKING"


# ---------- The endpoints ----------


@pytest.fixture
def api(engine, session, business, monkeypatch):
    monkeypatch.setenv(RUN_TOKEN_ENV, "s3cret-token")

    def override():
        with Session(engine) as s:
            yield s

    monkeypatch.setitem(app.dependency_overrides, get_session, override)
    return TestClient(app, headers={"Authorization": "Bearer s3cret-token"})


def test_s2_run_as_of_date_returns_plan_items_once(api, business):
    path = f"/api/businesses/{business.slug}/runs?as_of=2026-12-09"
    first = api.post(path).json()
    assert [i["runKind"] for i in first["ran"]] == ["ims_check", "chase"]
    assert {i["status"] for i in first["ran"]} == {"done"}
    second = api.post(path).json()
    assert second["ran"] == []
    assert second["alreadyDone"] == [i["id"] for i in first["ran"]]


def test_s2_tick_answers_and_is_safe_to_repeat(api, session):
    assert api.post("/api/agent-runs/tick").status_code == 200
    before = counts(session)
    assert api.post("/api/agent-runs/tick").json()["ran"] == []
    assert counts(session) == before


def test_s2_importing_a_government_list_runs_the_checks(api, session, business):
    data = (SAMPLE_DIR / "IMS-2A-view-2026-11.sample.json").read_bytes() + b"\n"  # new bytes
    r = api.post(
        f"/api/businesses/{business.slug}/imports",
        params={"kind": "IMS_2A_VIEW", "period": "2026-11"},
        files={"file": ("again.json", data, "application/json")},
        headers={"X-Person-Id": "lakshmi"},
    )
    assert r.status_code == 200, r.text
    assert session.exec(select(ImportBatch).where(ImportBatch.client_id == business.id)).all()
    assert stored_runs(session, business.id), "the import started no run"


def test_s2_decision_cards_of_the_agent_runs_are_served_as_stored(api, session, business):
    go(session, business, "2026-12-09")
    stored = {c.decision_id: c.card for c in session.exec(select(DecisionCard))}
    assert stored
    for decision_id, card in stored.items():
        got = api.get(f"/decision-cards/{decision_id}")
        assert got.status_code == 200
        assert got.json() == card  # unchanged, so the hash can be recomputed
        DecisionCardOut.model_validate(got.json())
    assert api.get("/decision-cards/dc-none").status_code == 404


def test_k7_the_corrected_bill_draft_cannot_be_approved_or_sent(session, business):
    """A-117 has no case yet (PR 5), so its draft has nothing to record the owner's OK against."""
    go(session, business, "2027-01-14")
    drafts = [
        c.card
        for c in session.exec(select(DecisionCard))
        if c.card["model"]["prompt_version"] == "p-corrected-bill-01"
    ]
    assert drafts
    approved_against = {a.decision_id for a in session.exec(select(Approval))}
    for card in drafts:
        assert card["passport_id"] is None and card["decision_id"] not in approved_against
        assert card["approval"] == {"required": True, "by": None, "at": None}
