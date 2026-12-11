"""Autonomy policy (K7, docs/14 §6). Code, not config and not the model, decides how far an
action may go.

L0 informs. L1 is internal and can be undone. L2 leaves the app or changes the books: the agent
may only draft it, and it needs a recorded OK (who and when). L3 (filing, ITC-eligibility
conclusions, changing an original amount) has no action, no tool and no level here.
"""

from typing import Any

from app.db.enums import ActionType, ApprovalStatus

ACTION_LEVEL: dict[str, str] = {
    ActionType.NO_ACTION.value: "L0",
    ActionType.ABSTAIN.value: "L0",
    ActionType.OPEN_PASSPORT.value: "L1",
    ActionType.ASK_OWNER.value: "L1",
    ActionType.ASK_BOOKKEEPER.value: "L1",
    ActionType.REQUEST_RETAKE.value: "L1",
    ActionType.ROUTE_TO_ACCOUNTANT.value: "L1",
    ActionType.SCHEDULE_RECHECK.value: "L1",
    ActionType.RECORD_EVIDENCE.value: "L1",
    ActionType.UPDATE_CASE_STAGE.value: "L1",
    ActionType.SEND_REMINDER.value: "L1",
    ActionType.DRAFT_SUPPLIER_QUERY.value: "L2",
    ActionType.SUGGEST_IMS_ACTION.value: "L2",
}
LEVELS = ("L0", "L1", "L2")
EFFECT = {"L0": "inform", "L1": "apply", "L2": "propose"}


class ApprovalRequired(Exception):
    pass


class Paused(Exception):
    """The kill switch is on: nothing beyond L0 happens."""


def level_of(action: str) -> str:
    return ACTION_LEVEL[action]  # an unknown action raises: it has no level, so it cannot run


def within(level: str, highest: str) -> bool:
    return LEVELS.index(level) <= LEVELS.index(highest)


def check_may_apply(
    action: str, *, kill_switch: bool, approval: Any = None, decision_id: str | None = None
) -> None:
    """Raise unless `action` may take effect now. `approval` is an `Approval` row, and it must be
    the OK for this very decision (`decision_id`), not for another case or draft."""
    level = level_of(action)
    if level == "L0":
        return
    if kill_switch:
        raise Paused(f"{action} is paused by the kill switch")
    if level == "L2" and not (
        approval is not None
        and approval.status == ApprovalStatus.APPROVED.value
        and approval.approved_by is not None
        and approval.approved_at is not None
        and approval.action_type == action
        and decision_id is not None
        and approval.decision_id == decision_id
    ):
        raise ApprovalRequired(f"{action} needs a recorded OK: who and when")
