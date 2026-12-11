"""Build the Decision Card of a monthly-loop step. Used by LocalRuntime and by the orchestrator's
template fallback. The verifier flags, chain hash and timestamp are set by the orchestrator."""

from datetime import UTC, datetime
from typing import Any

from app.agents.card import iso_z
from app.agents.policy import level_of
from app.agents.verifier import CHECKS
from app.runtime.port import AgentStepRequest


def build_card(
    request: AgentStepRequest,
    *,
    model_name: str,
    runtime: str,
    fallback: bool,
    action: str | None = None,
    extra_claims: tuple[str, ...] = (),
    raw_output_ref: str | None = None,
) -> dict[str, Any]:
    task, prompt = request.task, request.prompt
    action = action or task.action
    level = level_of(action)
    evidence = sorted(task.evidence)
    claims = [{"text": text, "cites": list(cites)} for text, cites in task.claims]
    claims += [{"text": text, "cites": evidence[:1]} for text in extra_claims]
    proposed: dict[str, Any] = {"type": action}
    if task.params is not None and action == task.action:
        proposed["params"] = dict(task.params)
    model: dict[str, Any] = {
        "name": model_name,
        "prompt_version": prompt.id,
        "prompt_sha256": prompt.sha256,
        "temperature": 0,
        "runtime": runtime,
        "fallback": fallback,
    }
    if raw_output_ref:
        model["raw_output_ref"] = raw_output_ref
    return {
        "decision_id": request.decision_id,
        "passport_id": task.passport_id,
        "ts": iso_z(datetime.now(UTC)),
        "agent": request.agent.card_agent,
        "autonomy_level": level,
        "inputs": {
            "evidence_ids": evidence,
            "rule_pack_versions": dict(request.pack_versions),
            "snapshot_as_of": {"as_of": request.as_of.isoformat()},
        },
        "tools_called": list(request.tools.calls),
        "proposed_action": proposed,
        "rationale": {"claims": claims},
        # what a model read out of someone's message is not a rule result
        "confidence": "UNCERTAIN" if prompt.reads_claims else "RULE_VERIFIED",
        "verifier": dict.fromkeys(CHECKS, False),
        "approval": {"required": level == "L2", "by": None, "at": None},
        "model": model,
        "prev_hash": None,
        "hash": "",
    }
