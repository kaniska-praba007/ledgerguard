"""One agent step, with every guardrail. All of it sits outside the runtime, so a different
runtime (or a broken or hostile one) cannot skip any of it:

1. kill switch, language setting and budget decide whether a model may be asked at all;
2. the runtime gets copies of the task and its agent's read tools, nothing else;
3. the verifier checks what comes back against the original task, and the card that is stored is
   then built here from that task: the runtime's card is only checked, never kept;
4. two rejections, a failed call or any error: the deterministic template is used, and the card
   says so;
5. the autonomy policy decides what the verified step may do.

Nothing here writes to the database; `app.agents.record` stores the outcome.
"""

import copy
import logging
from collections.abc import Mapping
from dataclasses import dataclass, field, replace
from datetime import date
from decimal import Decimal
from typing import Any

from jsonschema import Draft202012Validator

from app.agents.budget import AgentSettings, RunBudget
from app.agents.card import seal
from app.agents.labels import label, labelled
from app.agents.policy import EFFECT, level_of
from app.agents.prompts import Prompt, load_library
from app.agents.registry import VERSION_KEY, AgentSpec, Registry, load_registry
from app.agents.slots import fill
from app.agents.step_card import build_card
from app.agents.step_verifier import GuardRules, verify_step
from app.agents.tools import Toolbox, ToolNotAllowed
from app.agents.verifier import Report
from app.rules.packs import PackRegistry
from app.runtime.port import (
    AgentRuntime,
    AgentStep,
    AgentStepRequest,
    ExceptionRequest,
    ModelCall,
    ResolutionRequest,
    StepTask,
    WatcherRequest,
)
from app.runtime.select import runtime_for

log = logging.getLogger(__name__)

BANNED = "gst.banned_phrases"
CHECKS_PACK = "ops.draft_checks"
ATTEMPTS = 2
DISPATCH = {
    "EXCEPTION": ("run_exception", ExceptionRequest),
    "RESOLUTION": ("run_resolution", ResolutionRequest),
    "WATCHER": ("run_watcher", WatcherRequest),
}
# Why the standard wording was used. Goes on the card, so: no digits.
KILLED = "the kill switch is on"
TEMPLATE_ONLY = "this message always uses it"
LANGUAGE_OFF = "model drafts are off for this language"
UNAVAILABLE = "the model was unavailable"
REJECTED = "the model's answer failed the checks"


class TaskError(ValueError):
    """The task itself is wrong: a bug in the caller, not something a model did."""


@dataclass(frozen=True)
class Rejection:
    attempt: int
    failed_check: str
    problems: list[str]
    card_hash: str | None = None


@dataclass
class StepOutcome:
    agent_id: str
    prompt_id: str
    decision_id: str
    status: str  # "done" | "paused" | "failed"
    effect: str  # "inform" | "apply" | "propose" | "none"
    summary: str  # English feed line, written by code
    card: dict[str, Any] | None = None
    output: dict[str, Any] | None = None
    fact_line: str | None = None
    fallback_reason: str | None = None
    rejections: list[Rejection] = field(default_factory=list)
    calls: list[ModelCall] = field(default_factory=list)
    ai_written: dict[str, Any] | None = None  # the marker, when a model was asked to word it

    @property
    def level(self) -> str | None:
        return self.card["autonomy_level"] if self.card else None


def _words(action: str) -> str:
    return action.lower().replace("_", " ")


def _values(task: StepTask) -> dict[str, str]:
    return {k: v for source in task.sources.values() for k, v in source.items()}


def _check_task(task: StepTask, agent: AgentSpec, prompt: Prompt) -> None:
    if prompt.id not in agent.prompts:
        raise TaskError(f"{agent.id} does not use prompt {prompt.id}")
    if prompt.reads_document:
        raise TaskError(f"{prompt.id} reads a file; it is not a step of the monthly loop")
    if task.action not in agent.actions:
        raise TaskError(f"{agent.id} may not do {task.action}")
    readable = Toolbox(agent.id, agent.tools, {}).readable
    if set(task.sources) - readable:
        raise TaskError(f"{agent.id} cannot read {sorted(set(task.sources) - readable)}")
    errors = list(Draft202012Validator(dict(prompt.input_schema)).iter_errors(_values(task)))
    if errors:
        raise TaskError(f"{prompt.id}: {errors[0].message}")
    if not task.evidence or not task.claims:
        raise TaskError("a step needs evidence and a reason")


def _template(prompt: Prompt, task: StepTask) -> tuple[dict[str, Any], str | None]:
    """The deterministic output and fact line."""
    entry = prompt.fallback[task.lang]
    values = _values(task)
    english = prompt.fallback.get("en", {})
    fact = entry.get("fact_line") or english.get("fact_line")
    output = {"claims": []} if prompt.reads_claims else {"text": entry["text"].format_map(values)}
    return output, fact.format_map(values) if fact else None


def _fact_line(prompt: Prompt, task: StepTask) -> str | None:
    fact = prompt.fallback.get("en", {}).get("fact_line")
    return fact.format_map(_values(task)) if fact else None


def _marker(prompt: Prompt, task: StepTask, outcome: StepOutcome) -> dict[str, Any]:
    """What wrote the text and the facts it was written from (`AiWritten` in the API)."""
    call = None
    if outcome.fallback_reason is None:
        call = next((c for c in reversed(outcome.calls) if c.outcome == "OK"), None)
    ref = next(iter(task.evidence))
    return {
        "model": call.model if call else "template",
        "provider": call.provider if call else "none",
        "prompt_id": prompt.id,
        "prompt_version": prompt.version,
        "fallback": call is None,
        "facts": [
            {"ref": ref, "label": label(name, task.lang), "value": value}
            for name, value in _values(task).items()
            if name in task.slots and labelled(name)  # Ask Kaaval builds its own facts
        ],
    }


def _our_card(
    request: AgentStepRequest, theirs: Mapping, calls: list[ModelCall], box: Toolbox
) -> dict[str, Any]:
    """The card to store, built from the task. From the runtime we keep only the model's name,
    the hash of its reply and which of the agent's read tools it called."""
    reply = next((c.output_sha256 for c in reversed(calls) if c.output_sha256), None)
    card = build_card(
        request,
        model_name=theirs["model"]["name"],
        runtime=theirs["model"]["runtime"],  # the verifier has checked it
        fallback=False,
        raw_output_ref=f"sha256:{reply}" if reply else None,
    )
    allowed = Toolbox(request.agent.id, request.agent.tools, {}).readable
    card["tools_called"] = [dict(c) for c in box.calls if c.get("tool") in allowed]
    return card


def run_agent_step(
    runtime: AgentRuntime,
    task: StepTask,
    *,
    decision_id: str,
    client_id: int,
    period: str,
    run_kind: str,
    as_of: date,
    packs: PackRegistry,
    settings: AgentSettings,
    budget: RunBudget,
    registry: Registry | None = None,
    library: Mapping[str, Prompt] | None = None,
    prev_card_hash: str | None = None,
    is_sample: bool = False,
) -> StepOutcome:
    # A runtime kept to sample businesses (Lyzr) never sees anyone else's facts.
    runtime = runtime_for(runtime, is_sample)
    registry = registry or load_registry()
    library = library or load_library()
    agent = registry.agent(task.agent_id)
    prompt = library[task.prompt_id]
    if task.lang not in prompt.languages:
        task = replace(task, lang="en")
    _check_task(task, agent, prompt)

    # Resolved here, before the runtime runs, into values it never sees.
    settings_on = packs.settings_date()
    banned = packs.resolve(BANNED, as_of, evaluated_on=settings_on)
    checks = packs.resolve(CHECKS_PACK, as_of, evaluated_on=settings_on)
    rules = GuardRules(
        banned=tuple(banned.value["phrases"]),
        patterns=tuple(banned.value.get("draft_patterns", ())),
        max_chars=checks.value["max_chars"].get(prompt.id, checks.value["max_chars_default"]),
        min_script_share=Decimal(checks.value["min_script_share"]),
    )
    versions = {
        **task.pack_versions,
        banned.pack: banned.version,
        checks.pack: checks.version,
        VERSION_KEY: registry.version,
    }
    runtime_name = runtime.name
    method, request_type = DISPATCH[agent.card_agent]

    def request(of_task: StepTask) -> AgentStepRequest:
        return request_type(
            client_id=client_id,
            period=period,
            run_kind=run_kind,
            as_of=as_of,
            decision_id=decision_id,
            task=of_task,
            agent=agent,
            prompt=prompt,
            tools=Toolbox(agent.id, agent.tools, of_task.sources),
            pack_versions=dict(versions),
            max_output_tokens=budget.max_output_tokens,
        )

    paused = settings.kill_switch
    action = "NO_ACTION" if paused else task.action
    outcome = StepOutcome(agent.id, prompt.id, decision_id, "failed", "none", "")

    reason = None
    if paused:
        reason = KILLED
    elif not prompt.uses_model:
        reason = TEMPLATE_ONLY
    elif task.lang not in settings.live_draft_langs:
        reason = LANGUAGE_OFF

    accepted: tuple[AgentStep, Report] | None = None
    attempt = 0
    while reason is None and accepted is None and attempt < ATTEMPTS:
        reason = budget.why_not(settings)
        if reason:
            break
        attempt += 1
        budget.steps += 1
        # The runtime gets copies: nothing it changes reaches the checks below.
        sent = request(copy.deepcopy(task))
        sent.prompt = copy.deepcopy(prompt)
        if outcome.rejections:
            sent.retry = tuple(outcome.rejections[-1].problems)
        calls, box = sent.calls, sent.tools
        try:
            step = getattr(runtime, method)(sent)
            card, output = copy.deepcopy(step.card), copy.deepcopy(step.output)
            report = verify_step(
                card, output, request(task), rules, action=action, runtime=runtime_name
            )
        except ToolNotAllowed as exc:
            outcome.rejections.append(Rejection(attempt, "action_in_allowed_set", [str(exc)]))
            report = None
        except Exception as exc:  # a failed model call must never break the run
            log.warning("agent %s: runtime failed: %s", agent.id, type(exc).__name__)
            reason = UNAVAILABLE
            report = None
        else:
            if report.ok:
                if task.slots:
                    output = {**output, "text": fill(output["text"], task.slots)}
                accepted = AgentStep(_our_card(request(task), card, calls, box), output), report
            else:
                theirs = str(card.get("hash") or "") if isinstance(card, Mapping) else ""
                outcome.rejections.append(
                    Rejection(attempt, report.failed, report.problems, theirs)
                )
        for call in calls:
            budget.spend(max(call.tokens_in, 0), max(call.tokens_out, 0), settings)
            if accepted is None and call.outcome == "OK":
                call.outcome = "REJECTED"
        outcome.calls += calls

    if accepted is None:
        reason = reason or REJECTED
        output, _ = _template(prompt, task)
        base = request(task)
        note = (
            f"Paused: the kill switch is on. Nothing was done. The step was: {_words(task.action)}."
            if paused
            else f"Used the standard wording: {reason}."
        )
        card = build_card(
            base,
            model_name="template",
            runtime=runtime_name,
            fallback=True,
            action=action,
            extra_claims=(note,),
        )
        report = verify_step(
            card, output, base, rules, action=action, runtime=runtime_name, template=True
        )
        if not report.ok:
            log.error("agent %s: the template failed: %s", agent.id, report.problems)
            outcome.rejections.append(Rejection(0, report.failed, report.problems))
            outcome.fallback_reason = reason
            outcome.summary = f"{agent.name} couldn't finish this step; nothing was changed."
            return outcome
        accepted = AgentStep(card, output), report
        outcome.fallback_reason = reason

    step, report = accepted
    card = step.card
    card["verifier"] = dict(report.flags)
    card["prev_hash"] = prev_card_hash
    outcome.card = seal(card)
    outcome.output = step.output
    outcome.fact_line = _fact_line(prompt, task)
    if task.slots and outcome.calls:
        outcome.ai_written = _marker(prompt, task, outcome)
    outcome.status = "paused" if paused else "done"
    outcome.effect = EFFECT[level_of(action)]
    if paused:
        outcome.summary = f"{agent.name} is paused; it would have done: {_words(task.action)}."
    else:
        outcome.summary = f"{agent.name}: {_words(action)}."
        if outcome.fallback_reason not in (None, TEMPLATE_ONLY):
            outcome.summary = f"{outcome.summary[:-1]} (used the standard wording)."
    return outcome
