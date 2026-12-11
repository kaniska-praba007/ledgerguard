"""The verifier for a monthly-loop step (NS-32). It checks the runtime's card and output against
the task as the orchestrator built it, never against anything the runtime says about itself.

Same five flags and order as the document verifier, stopping at the first failure:
1. schema_ok             the card and the output match their schemas
2. action_in_allowed_set the action the rules decided, at its level, within the agent's tools
                         and limit; an L2 card has an empty approval
3. citations_valid       every cited ID is in the task's evidence
4. arithmetic_recomputed every figure in a claim or a draft is one of the facts; a quote is
                         really in the message it quotes
5. linter_ok             no banned phrase; right language; within the length limit
"""

import json
import re
from collections.abc import Mapping
from dataclasses import dataclass
from decimal import Decimal
from typing import Any

from jsonschema import Draft202012Validator

from app.agents import draft_checks as dc
from app.agents import slots
from app.agents.policy import level_of, within
from app.agents.tools import TOOLS
from app.agents.verifier import Report, _check_schema, _cites, _numbers, _texts
from app.runtime.port import AgentStepRequest

# What a message of each kind has to say, by input name. Without this a draft could state a
# real value in place of the one that matters (the bill's date as the deadline).
MUST_STATE: Mapping[str, tuple[str, ...]] = {
    "p-chase-r1-01": ("bill_no", "bill_total", "cutoff_date"),
    "p-chase-r2-01": ("bill_no", "bill_total", "cutoff_date"),
    "p-corrected-bill-01": ("bill_no", "printed_gstin", "supplier_gstin"),
    "p-candidate-match-01": ("bill_no", "record_total"),
}


@dataclass(frozen=True)
class GuardRules:
    """Resolved from the packs before the runtime is called."""

    banned: tuple[str, ...]
    patterns: tuple[str, ...]
    max_chars: int
    min_script_share: Decimal


def _schema(card: Mapping, output: Any, req: AgentStepRequest) -> list[str]:
    if not isinstance(card, Mapping):
        return ["the card is not an object"]
    try:
        json.dumps(output, ensure_ascii=False).encode("utf-8")
    except (TypeError, ValueError):
        return ["the output cannot be stored as text"]
    if output == {"unreadable": True}:  # our runtime's mark for a reply it could not parse
        return ["the reply was not complete JSON (cut off, or not JSON at all)"]
    problems = _check_schema(card)
    problems += [
        f"output {e.json_path}: {e.message}"
        for e in Draft202012Validator(dict(req.prompt.output_schema)).iter_errors(output)
    ]
    return problems


def _action(card: Mapping, req: AgentStepRequest, action: str, runtime: str) -> list[str]:
    task, agent = req.task, req.agent
    proposed, model = card["proposed_action"], card["model"]
    level = level_of(action)
    problems = []
    if proposed["type"] != action:
        problems.append(f"the rules decided {action}, the card proposes {proposed['type']}")
    if action not in agent.actions:
        problems.append(f"{agent.id} may not propose {action}")
    if not within(level, agent.max_level):
        problems.append(f"{action} is above {agent.id}'s level {agent.max_level}")
    if card["autonomy_level"] != level:
        problems.append(f"{action} is {level}, the card says {card['autonomy_level']}")
    expected_params = dict(task.params) if task.params and action == task.action else None
    if proposed.get("params") != expected_params:
        problems.append("the card's action parameters are not the ones the rules set")
    approval = card["approval"]
    if approval["required"] != (level == "L2"):
        problems.append("approval must be required for L2 and only for L2")
    if approval.get("by") is not None or approval.get("at") is not None:
        problems.append("a new card cannot already be approved")
    for call in card.get("tools_called") or []:
        if call["tool"] not in agent.tools or TOOLS.get(call["tool"]) != "L0":
            problems.append(f"{agent.id} may not call {call['tool']}")
    for key, expected in (
        ("decision_id", req.decision_id),
        ("passport_id", task.passport_id),
        ("agent", agent.card_agent),
    ):
        if card[key] != expected:
            problems.append(f"card {key} must be {expected!r}")
    if card["inputs"]["rule_pack_versions"] != dict(req.pack_versions):
        problems.append("the card does not record the versions in force")
    for key, expected in (
        ("prompt_version", req.prompt.id),
        ("prompt_sha256", req.prompt.sha256),
        ("runtime", runtime),
    ):
        if model.get(key) != expected:
            problems.append(f"card model.{key} must be {expected!r}")
    return problems


def _quoted(quote: str, message: str) -> bool:
    """The whole message, or at least two whole words in a row from it."""
    quote, message = " ".join(quote.split()).lower(), " ".join(message.split()).lower()
    if not quote:
        return False
    if quote == message:
        return True
    return len(quote.split()) >= 2 and bool(re.search(rf"(?<!\w){re.escape(quote)}(?!\w)", message))


def _figures(card: Mapping, output: Mapping, req: AgentStepRequest, slotted: bool) -> list[str]:
    task = req.task
    problems = []
    for claim in (card.get("rationale") or {}).get("claims") or []:
        held = set()
        for cite in claim["cites"]:
            for value in task.evidence.get(cite, ()):
                held |= _numbers(value)
        unsupported = _numbers(claim["text"]) - held
        if unsupported:
            shown = ", ".join(sorted(format(n, "f") for n in unsupported))
            problems.append(f"claim has numbers no cited evidence holds ({shown})")
    if req.prompt.reads_claims:
        for item in output["claims"]:
            if not any(_quoted(item["quote"], t) for t in task.untrusted.values()):
                problems.append(f"quoted words are not in the message: {item['quote']!r}")
    elif slotted:
        text = output["text"]
        problems += slots.problems(text, task.slots, task.required_slots)
        # what is left after the slots is the model's own: names, dates in words, links
        problems += dc.fact_problems(slots.skeleton(text), task.facts, (), task.lang)
    else:
        values = {k: v for source in task.sources.values() for k, v in source.items()}
        required = (*task.required, *(values[k] for k in MUST_STATE.get(req.prompt.id, ())))
        problems += dc.fact_problems(output["text"], task.facts, required, task.lang)
    return problems


def _lint(
    card: Mapping, output: Mapping, req: AgentStepRequest, rules: GuardRules, slotted: bool
) -> list[str]:
    texts = _texts(card)
    text = ""
    if not req.prompt.reads_claims:  # a quote is the sender's words, not ours
        # what the reader will see, with the slots filled
        text = slots.fill(output["text"], req.task.slots) if slotted else output["text"]
        texts.append(text)
    problems = dc.banned_problems(texts, rules.banned)
    if not req.prompt.reads_claims:
        problems += dc.pattern_problems(text, rules.patterns, req.task.facts)
        problems += dc.script_problems(text, req.task.lang, req.task.facts, rules.min_script_share)
        if len(text) > rules.max_chars:
            problems.append(f"the text is longer than {rules.max_chars} characters")
    return problems


def verify_step(
    card: Mapping,
    output: Any,
    request: AgentStepRequest,
    rules: GuardRules,
    *,
    action: str,
    runtime: str,
    template: bool = False,
) -> Report:
    """`template`: the output is our own filled wording, so there are no slots to check."""
    slotted = bool(request.task.slots) and not template
    report = Report()
    steps = (
        ("schema_ok", lambda: _schema(card, output, request)),
        ("action_in_allowed_set", lambda: _action(card, request, action, runtime)),
        ("citations_valid", lambda: [
            f"cited ID does not exist: {c}" for c in _cites(card) if c not in request.task.evidence
        ]),
        ("arithmetic_recomputed", lambda: _figures(card, output, request, slotted)),
        ("linter_ok", lambda: _lint(card, output, request, rules, slotted)),
    )  # fmt: skip
    for name, check in steps:
        problems = check()
        if problems:
            report.problems += problems
            return report
        report.flags[name] = True
    return report
