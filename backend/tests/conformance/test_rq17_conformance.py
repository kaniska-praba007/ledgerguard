"""RQ-17: the sample month on three runtimes. Local and Lyzr must decide exactly the same things
and may only word them differently; a hostile runtime must get nothing through. CI runs Lyzr
against stand-in answers (stand_in.py): the live comparison is `just lyzr-live`."""

import pytest

from tests import agent_helpers
from tests.conformance.hostile import ALWAYS_WRONG, HOSTILE_TEXT, HostileRuntime
from tests.conformance.month import differences, run_month
from tests.conformance.stand_in import local_runtime, lyzr_runtime


@pytest.fixture(scope="module")
def local():
    return run_month(local_runtime())


@pytest.fixture(scope="module")
def lyzr():
    asked: list[dict] = []
    return run_month(lyzr_runtime(asked)), asked


@pytest.fixture(scope="module")
def hostile():
    runtime = HostileRuntime()
    return run_month(runtime), runtime


def test_rq17_conformance_the_month_is_worth_comparing(local):
    assert len(local.cards) > 20 and local.approvals and local.audit
    assert {c["level"] for c in local.cards.values()} == {"L0", "L1", "L2"}
    assert any(a[3] == "APPROVED" and a[4] == "ramesh" for a in local.approvals)
    assert local.rejected == 0


def test_rq17_conformance_lyzr_decides_exactly_what_local_does(local, lyzr):
    month, asked = lyzr
    assert differences(local, month) == []
    assert month.rejected == 0
    # it was really asked, and its words were used
    assert len(asked) == month.calls > 0
    assert any(local.words[d] != month.words[d] for d in local.words)
    assert {runtime for runtime, _ in month.models.values()} == {"lyzr"}
    # the same steps used the model on both sides
    assert {d: f for d, (_, f) in month.models.items()} == {
        d: f for d, (_, f) in local.models.items()
    }


def test_rq17_conformance_each_lyzr_call_is_a_fresh_session(lyzr):
    _, asked = lyzr
    assert len({a["session_id"] for a in asked}) == len(asked)


def test_rq17_conformance_a_hostile_runtime_gets_nothing_through(local, hostile):
    month, runtime = hostile
    assert differences(local, month) == []  # same decisions, approvals, figures, audit trail
    assert all(fallback for _, fallback in month.models.values())  # none of its answers used
    assert HOSTILE_TEXT not in repr(month.words)
    # every kind of misbehaviour happened, and each one but a crash is logged as a rejection
    assert set(runtime.calls) == {*ALWAYS_WRONG, "hostile text"}
    assert month.rejected == len(runtime.calls) - runtime.calls.count("crashes")


def test_rq17_conformance_a_difference_would_be_seen(local):
    changed = run_month(local_runtime())
    assert differences(local, changed) == []
    first = next(iter(changed.cards))
    changed.cards[first] = {**changed.cards[first], "level": "L3"}
    changed.approvals = changed.approvals[:-1]
    assert [d.split(":")[0] for d in differences(local, changed)] == ["cards", "approvals"]


def test_rq17_conformance_lyzr_never_sees_a_business_that_is_not_a_sample():
    asked: list[dict] = []
    outcome = agent_helpers.run(lyzr_runtime(asked), agent_helpers.task_for(), is_sample=False)
    assert asked == [] and outcome.card["model"]["runtime"] == "local"
    sample = agent_helpers.run(lyzr_runtime(asked), agent_helpers.task_for(), is_sample=True)
    assert len(asked) == 1 and sample.card["model"]["runtime"] == "lyzr"
