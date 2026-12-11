"""The test that makes the frontend swap safe: for each of the six demo dates, the snapshot the
API serves equals the one the frontend mock builds (tests/fixtures/mock_v3).

Every difference is listed in this file with its reason. Anything not listed fails.

- Compared exactly: asOf, dataWindow, calendar, passportId, latestCapture, business, people,
  month, caFlags, close.
- The mock's items must all be there and equal (the backend has more of R2 §9.2): suppliers,
  bills, uploads.
- cases: every field the screens read, and each event's date, kind, person, time and evidence.
- plan, feed, proposals: matched on what the screens read, not on ids.
- English text for the CA's log (note, summary, why, findings, caNotes, source) must be there but
  is not compared word for word.
"""

import json
from collections import Counter
from pathlib import Path

import pytest
from fastapi.testclient import TestClient

from app.api.story_routes import get_loop_runtime
from app.db.session import get_session
from app.main import app
from app.passports.sample import load_sample
from app.runtime.catch_up import DEMO_MODE_ENV
from app.runtime.local import LocalRuntime
from tests.rule_helpers import PACKS

FIXTURES = Path(__file__).parent / "fixtures" / "mock_v3"
MOCK = {
    p.stem.removeprefix("snapshot-"): json.loads(p.read_text("utf-8"))
    for p in sorted(FIXTURES.glob("snapshot-*.json"))
}
DATES = sorted(MOCK)
OWNER = {"X-Person-Id": "ramesh"}

EXACT = (
    "asOf",
    "dataWindow",
    "calendar",
    "passportId",
    "latestCapture",
    "business",
    "people",
    "month",
    "caFlags",
    "close",
)
UPLOAD_FIELDS = ("id", "kind", "period", "at", "by", "badge", "fileName", "roadmap")
CASE_TEXT = ("events", "caNotes", "source")


# ---------------------------------------------------------------- the agreed differences
# Each entry: (the first demo date it shows on, what it is, why). "mock" lines are in the mock
# only; "ours" lines are in the API only.


def _feed(at, kind, case, actor):
    return (at, kind, case, actor)


FEED_ONLY_MOCK = [
    # The sample's bills are loaded, not read by a model, so no reading is replayed.
    _feed("2026-12-09", "bill_read", None, "DOCUMENT"),
    # All sample bills are received on 30 Nov, so the rate case is reported by the 8th's check;
    # the mock dates it with Karthik's photo on the 9th.
    _feed("2026-12-09", "mismatch_found", "rate-hosur-004", "EXCEPTION"),
    # The second reminder is drafted when the cut-off is missed (11 Dec), where its proposal is
    # in the mock too; the mock's feed line for it is dated 9 Jan.
    _feed("2027-01-09", "message_drafted", "case-0457", "RESOLUTION"),
]
FEED_ONLY_OURS = [
    _feed("2026-12-08", "mismatch_found", "rate-hosur-004", "EXCEPTION"),
    # A-045's request for a corrected bill (S2 PR 5b); the mock's chase run does not draft it.
    # A-117 gets its draft only after the bookkeeper answers, which nobody has in this story.
    _feed("2026-12-09", "message_drafted", "rate-hosur-004", "RESOLUTION"),
    _feed("2026-12-11", "message_drafted", "case-0457", "RESOLUTION"),
    # The 14th also records that bill 0457 is carried (a stage change on the case).
    _feed("2026-12-14", "figures_updated", "case-0457", "WATCHER"),
    # The learning pair, two bills only the backend's sample has (S-212 and S-231, nil-rated, so
    # no figure moves): the government list writes them T-212 and T-231, so the Matcher asks. The
    # story has nobody answering; in the demo, confirming the first and accepting the rule makes
    # the second match by itself.
    _feed("2026-12-14", "mismatch_found", None, "EXCEPTION"),
    _feed("2027-01-14", "mismatch_found", None, "EXCEPTION"),
    # The 20th: the owner's month summary and the CA's note, which the mock's feed leaves out.
    _feed("2026-12-20", "figures_updated", None, "WATCHER"),
    _feed("2026-12-20", "message_drafted", "case-0457", "WATCHER"),
]
# The mock marks every agent line L0 except drafts. The backend says what the step really was:
# opening or moving a case is an internal write (L1), and suggesting an IMS action needs the
# owner's OK (L2). Levels allowed where the mock says L0:
HIGHER_LEVELS = {"L0", "L1", "L2"}
# Proposals as (kind, caseId, date).
PROPOSALS_ONLY_MOCK = [
    # The mock offers the tiles rule beside the question. The backend offers it only once someone
    # answers "shop floor", which nobody has in this story.
    ("remember_rule", None, "2026-12-14"),
]
PROPOSALS_ONLY_OURS = [
    ("confirm_reading", None, "2026-12-08"),  # A-117: the bookkeeper checks the GSTIN first
    ("send_chase", "rate-hosur-004", "2026-12-09"),  # A-045's corrected-bill request
    ("confirm_match", None, "2026-12-14"),  # the learning pair: is T-212 bill S-212?
    ("confirm_match", None, "2027-01-14"),  # and T-231 bill S-231?
]
# The mock asks the tiles question about A-117. It belongs to the ₹3,600 shop-floor tiles bill
# (sms-007), the one with the CA's question; A-117 is only the wrong-GSTIN case.
TILES_BILL = {"hosur-007": "sms-007"}
# The mock's plan has no line for the 11th (the cut-off check was added in PR 4.0).
EXTRA_RUNS = {"cutoff_check"}
# The mock has the tiles rule proposed from the start; the backend's rules appear when a person's
# answer proposes them.
LEARNED_RULES_PENDING = True


def _expected(entries, day, date_of):
    return Counter(e for e in entries if date_of(e) <= day)


# ---------------------------------------------------------------- reading the API


@pytest.fixture
def api(session, monkeypatch):
    monkeypatch.setenv(DEMO_MODE_ENV, "1")
    load_sample(session, PACKS)
    session.commit()
    app.dependency_overrides[get_session] = lambda: session
    app.dependency_overrides[get_loop_runtime] = lambda: LocalRuntime()
    yield TestClient(app)
    app.dependency_overrides.clear()


def snapshot(api, day):
    response = api.get(f"/api/businesses/sri-murugan/snapshot?as_of={day}", headers=OWNER)
    assert response.status_code == 200, response.text
    return response.json()


# ---------------------------------------------------------------- the comparison


def _by_id(items):
    return {x["id"]: x for x in items}


def _events(case):
    return [
        (e["at"], e["kind"], e.get("by"), e.get("time"), e.get("evidenceRef"))
        for e in case.get("events", [])
    ]


def check_cases(ours, mock):
    ours_by, mock_by = _by_id(ours), _by_id(mock)
    assert set(ours_by) == set(mock_by)
    for ref, theirs in mock_by.items():
        mine = ours_by[ref]
        for key, value in theirs.items():
            if key in CASE_TEXT:
                continue
            if key == "rulePack":
                value = {k: v for k, v in value.items() if k != "citation"}
                assert {k: mine[key][k] for k in value} == value, (ref, key)
                assert mine[key]["citation"]
            else:
                assert mine.get(key) == value, (ref, key)
        extra = set(mine) - set(theirs) - {*CASE_TEXT, "passportClosed"}
        assert not extra, (ref, extra)
        if "events" in theirs:
            assert _events(mine) == _events(theirs), ref
        assert all(e["note"] for e in mine.get("events", []))
        if "caNotes" in theirs:
            assert mine["caNotes"] and all(mine["caNotes"])


def check_feed(ours, mock, day):
    def key(item):
        return (item["at"], item["kind"], item.get("caseId"), item["actor"]["id"])

    mine, theirs = Counter(map(key, ours)), Counter(map(key, mock))
    date_of = lambda e: e[0]  # noqa: E731
    # the 9 Jan draft line only exists in the mock once the story reaches 14 Jan
    assert theirs - mine == _expected(FEED_ONLY_MOCK, day, date_of), "only in the mock"
    assert mine - theirs == _expected(FEED_ONLY_OURS, day, date_of), "only in the API"
    levels = {key(i): i.get("level") for i in ours}
    for item in mock:
        if key(item) not in levels:
            continue
        if item["level"] == "L0":
            assert levels[key(item)] in HIGHER_LEVELS, key(item)
        else:
            assert levels[key(item)] == item["level"], key(item)
    assert all(i["summary"] for i in ours)


def check_proposals(ours, mock, day):
    def key(p):
        return (p["kind"], p.get("caseId"), p["at"])

    mine = {key(p): p for p in ours}
    theirs = {key(p): p for p in mock}
    assert len(mine) == len(ours) and len(theirs) == len(mock)
    date_of = lambda e: e[2]  # noqa: E731
    assert Counter(set(theirs) - set(mine)) == _expected(PROPOSALS_ONLY_MOCK, day, date_of)
    assert Counter(set(mine) - set(theirs)) == _expected(PROPOSALS_ONLY_OURS, day, date_of)
    for k in set(mine) & set(theirs):
        a, b = mine[k], theirs[k]
        assert (a["approverRoles"], a["status"], a.get("decided"), a["agent"]) == (
            b["approverRoles"],
            b["status"],
            b.get("decided"),
            b["agent"],
        ), k
        assert (a.get("draft") or {}).get("lang") == (b.get("draft") or {}).get("lang"), k
        if "draft" in b:
            assert a["draft"]["text"] and a["draft"]["factLine"]
        asked = b.get("question")
        if asked and asked["field"] == "use":
            asked = {**asked, "billId": TILES_BILL[asked["billId"]]}
        assert a.get("question") == asked, k
        assert a["why"]


def check_plan(ours, mock):
    def line(p):
        return (p["runKind"], p["dueOn"], p["status"], p.get("ranOn"))

    assert [line(p) for p in ours if p["runKind"] not in EXTRA_RUNS] == [line(p) for p in mock]
    assert all(p["summary"] for p in ours)


@pytest.mark.parametrize("day", DATES)
def test_s2_snapshot_matches_mock(api, day):
    ours, mock = snapshot(api, day), MOCK[day]
    assert set(ours) == set(mock)
    for key in EXACT:
        assert ours[key] == mock[key], key
    for key in ("suppliers", "bills"):
        mine = _by_id(ours[key])
        for item in mock[key]:
            assert mine[item["id"]] == item, (key, item["id"])
    mine = _by_id(ours["uploads"])
    for item in mock["uploads"]:
        got = mine[item["id"]]
        assert {k: got.get(k) for k in UPLOAD_FIELDS} == {k: item.get(k) for k in UPLOAD_FIELDS}, (
            item["id"]
        )
        assert bool(got.get("findings")) or not item.get("findings")
    # the only uploads the mock doesn't list are the sales side
    extra = set(mine) - {u["id"] for u in mock["uploads"]}
    assert {mine[i]["kind"] for i in extra} <= {"SALES_REGISTER", "GSTR_1"}
    check_cases(ours["cases"], mock["cases"])
    check_plan(ours["plan"], mock["plan"])
    check_feed(ours["feed"], mock["feed"], day)
    check_proposals(ours["proposals"], mock["proposals"], day)
    if LEARNED_RULES_PENDING:
        assert ours["learnedRules"] == []


def test_s2_snapshot_all_six_demo_dates_are_covered():
    assert DATES == [
        "2026-12-09",
        "2026-12-10",
        "2026-12-11",
        "2026-12-14",
        "2026-12-20",
        "2027-01-14",
    ]


def test_s2_snapshot_is_the_same_stepping_back_and_forth(api):
    """Later runs are hidden, not deleted, and nothing runs twice."""
    first = snapshot(api, "2026-12-10")
    last = snapshot(api, "2027-01-14")
    assert snapshot(api, "2026-12-10") == first
    assert snapshot(api, "2027-01-14") == last
