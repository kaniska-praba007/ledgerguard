"""S2 PR 6: a confirmed match proposes a numbering rule for that supplier; once a person accepts
it, it applies at L1 with Undo, is versioned per business and is named on its Decision Cards."""

from datetime import date

from pydantic import TypeAdapter
from sqlmodel import select

from app.agents.budget import AgentSettings
from app.agents.loop import run_up_to, stored_runs
from app.api.models import story as m
from app.audit.chain import verify_chain
from app.db.enums import ImportKind
from app.db.models import AuditEvent, Client, DecisionCard, LearnedRuleRow, User
from app.passports import learning
from app.passports.actions import Doer, Refused, perform
from app.passports.decisions import confirmed_matches
from app.rules import numbering
from app.runtime.local import LocalRuntime
from tests.rule_helpers import PACKS
from tests.s2_helpers import EVAL_DAY, NANDI, bill, business, gstr2b, ims_view, load, row, supplier

NOV_30, DEC_8, DEC_9, DEC_14 = (
    date(2026, 11, 30),
    date(2026, 12, 8),
    date(2026, 12, 9),
    date(2026, 12, 14),
)
RULE = f"numbering-{NANDI}"
TOLERANCES = PACKS.resolve("gst.tolerances", EVAL_DAY, evaluated_on=EVAL_DAY)


def go(session, client, day):
    run_up_to(session, client, day, PACKS, AgentSettings(), LocalRuntime())


def do(session, client, who, day, action):
    user = session.exec(select(User).where(User.client_id == client.id, User.slug == who)).one()
    doer = Doer(session, client, user, day, "10:00", PACKS, AgentSettings(), LocalRuntime())
    recorded = perform(doer, TypeAdapter(m.Action).validate_python(action))
    session.commit()
    return recorded


def refused(session, client, who, day, action) -> int:
    try:
        do(session, client, who, day, action)
    except Refused as no:
        session.rollback()
        return no.status
    raise AssertionError("the action was allowed")


def proposals(session, client, kind):
    return [
        p
        for run in stored_runs(session, client.id)
        for p in run.result["proposals"]
        if p["kind"] == kind
    ]


def applied(session, client):
    return [
        i
        for run in stored_runs(session, client.id)
        for i in run.result["feed"]
        if i["kind"] == "rule_applied"
    ]


def setup(session, numbers=("045", "046"), client=None):
    """Bills numbered A-… ; the government lists the same purchases as B-… ."""
    c = client or business(session)
    supplier(session, c, NANDI, "MONTHLY")
    docs = {n: bill(session, c, f"A-{n}", "2026-11-03", received_on=NOV_30) for n in numbers}
    load(
        session, c, ImportKind.IMS_2A_VIEW, ims_view([row(f"B-{numbers[0]}", "2026-11-03")]), DEC_8
    )
    go(session, c, DEC_8)
    return c, docs


def confirm_first(session, c):
    [asked] = proposals(session, c, "confirm_match")
    q = asked["question"]
    action = {"type": "capture_corrected", "billId": q["billId"], "field": q["field"]}
    do(session, c, "lakshmi", DEC_9, {**action, "value": "same"})


def accept(session, c):
    do(session, c, "ramesh", DEC_9, {"type": "rule_accepted", "ruleId": RULE})


def next_list(session, c, rows):
    load(session, c, ImportKind.GSTR_2B, gstr2b(rows), DEC_14)
    go(session, c, DEC_14)


def rows(*numbers, **changes):
    return [row(f"B-{n}", "2026-11-03", **changes) for n in numbers]


def test_s2_the_pattern_comes_from_the_two_numbers():
    pattern = numbering.derive("A-045", "B-045", TOLERANCES)
    assert pattern == {"bill_series": ["A"], "record_series": ["B"]}
    assert numbering.fits(pattern, "A/0099", "B-99", TOLERANCES)
    assert not numbering.fits(pattern, "C-099", "B-099", TOLERANCES)
    assert not numbering.fits(pattern, "A-099", "B-100", TOLERANCES)
    assert numbering.derive("A-045", "A-045", TOLERANCES) is None  # numbering did not differ
    assert numbering.derive("A-045", "B-046", TOLERANCES) is None  # not the same serial


def test_s2_learned_rule_proposed_from_confirmed_match(session):
    c, _ = setup(session)
    assert learning.current(session, c.id) == []
    confirm_first(session, c)
    [rule] = learning.current(session, c.id)
    assert (rule.status, rule.version, rule.accepted_by) == ("proposed", 1, None)
    assert rule.pattern == {"bill_series": ["A"], "record_series": ["B"]}
    [asked] = proposals(session, c, "remember_rule")
    assert asked["ruleId"] == RULE and asked["approverRoles"] == ["owner", "bookkeeper"]


def test_s2_a_proposed_rule_does_nothing_until_accepted(session):
    c, docs = setup(session)
    confirm_first(session, c)
    next_list(session, c, rows("045", "046"))
    assert applied(session, c) == []
    assert (docs["046"].id, "B-046") not in confirmed_matches(session, c.id, DEC_14)


def test_s2_learned_rule_applies_l1_with_undo(session):
    c, docs = setup(session)
    confirm_first(session, c)
    accept(session, c)
    [rule] = learning.current(session, c.id)
    assert rule.status == "active" and rule.accepted_on == DEC_9 and rule.accepted_by

    next_list(session, c, rows("045", "046"))
    [line] = applied(session, c)
    assert line["level"] == "L1" and line["ruleId"] == RULE
    pair = (docs["046"].id, "B-046")
    assert pair in confirmed_matches(session, c.id, DEC_14)

    undo = {"type": "step_undone", "feedId": line["id"]}
    do(session, c, "ramesh", DEC_14, undo)
    assert pair not in confirmed_matches(session, c.id, DEC_14)
    again = proposals(session, c, "confirm_match")[-1]
    assert again["status"] == "pending" and "B-046" in again["why"]
    assert refused(session, c, "ramesh", DEC_14, undo) == 409
    go(session, c, DEC_14)
    assert pair not in confirmed_matches(session, c.id, DEC_14)  # not applied a second time


def test_s2_learned_rule_in_card(session):
    c, _ = setup(session)
    confirm_first(session, c)
    accept(session, c)
    next_list(session, c, rows("045", "046"))
    [line] = applied(session, c)
    card = session.get(DecisionCard, line["decisionId"]).card
    assert card["inputs"]["rule_pack_versions"][f"learned:numbering:{NANDI}"] == 2
    assert card["autonomy_level"] == "L1"
    for chain in {e.chain_id for e in session.exec(select(AuditEvent))}:
        stmt = select(AuditEvent).where(AuditEvent.chain_id == chain).order_by(AuditEvent.seq)
        assert verify_chain(session.exec(stmt).all()) == []


def test_s2_learned_rule_never_overrides_amounts(session):
    c, docs = setup(session)
    confirm_first(session, c)
    accept(session, c)
    next_list(session, c, rows("045") + rows("046", taxable="40000.00", igst="7200.00"))
    assert applied(session, c) == []
    assert (docs["046"].id, "B-046") not in confirmed_matches(session, c.id, DEC_14)
    assert "B-046" in proposals(session, c, "confirm_match")[-1]["why"]  # a person is asked


def test_s2_learned_rule_versioned_per_business(session):
    c, _ = setup(session)
    confirm_first(session, c)
    accept(session, c)
    versions = session.exec(select(LearnedRuleRow).order_by(LearnedRuleRow.version)).all()
    assert [(v.version, v.status, v.supersedes) for v in versions] == [
        (1, "proposed", None),
        (2, "active", 1),
    ]
    other = Client(name="Another shop (synthetic)", slug="other", gstin=c.gstin, is_sample=True)
    session.add(other)
    session.flush()
    session.add(User(client_id=other.id, name="u", slug="ramesh", role="OWNER"))
    session.commit()
    setup(session, client=other)
    next_list(session, other, rows("045", "046"))
    assert learning.current(session, other.id) == [] and applied(session, other) == []


def test_s2_a_declined_rule_is_not_used_or_offered_again(session):
    c, _ = setup(session, ("045", "046", "047"))
    confirm_first(session, c)
    do(session, c, "ramesh", DEC_9, {"type": "rule_declined", "ruleId": RULE})
    next_list(session, c, rows("045", "046"))
    assert applied(session, c) == []
    q = proposals(session, c, "confirm_match")[-1]["question"]
    action = {"type": "capture_corrected", "billId": q["billId"], "field": q["field"]}
    do(session, c, "ramesh", DEC_14, {**action, "value": "same"})
    assert [r.status for r in learning.current(session, c.id)] == ["declined"]
    assert len(proposals(session, c, "remember_rule")) == 1
    accept_again = {"type": "rule_accepted", "ruleId": RULE}
    assert refused(session, c, "ramesh", DEC_14, accept_again) == 409


def test_s2_three_undos_stop_the_rule_until_someone_says_to_carry_on(session):
    numbers = ("045", "046", "047", "048")
    c, _ = setup(session, numbers)
    confirm_first(session, c)
    accept(session, c)
    next_list(session, c, rows(*numbers))
    lines = applied(session, c)
    assert len(lines) == 3
    for n, line in enumerate(lines, start=1):
        assert learning.current(session, c.id)[0].status == "active", n
        do(session, c, "ramesh", DEC_14, {"type": "step_undone", "feedId": line["id"]})
    [rule] = learning.current(session, c.id)
    assert rule.status == "proposed" and rule.accepted_by is None
    assert "stopped using it" in proposals(session, c, "remember_rule")[-1]["why"]
    do(session, c, "ramesh", DEC_14, {"type": "rule_accepted", "ruleId": RULE})
    assert learning.current(session, c.id)[0].status == "active"
