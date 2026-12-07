"""The Decision Card verifier (NS-32, docs/14 §5-7). Runs before anything changes, in this order:

1. schema valid (JSON Schema and the Pydantic mirror)
2. action in the allowed set for the agent, and autonomy respected (L2 needs an approval slot)
3. every cited ID exists (`doc:<id>`, `field:<name>`, `rule:<RULE_ID>`, checked against the run)
4. every number in a claim recomputes: it appears in a cited rule result or cited field value
5. the banned-phrase linter (`gst.banned_phrases`) passes

It stops at the first failing check; later flags stay False (not verified). A rejected card is
never stored and changes no state. The verifier sets the five `verifier` flags on the card.
"""

import json
import re
from collections.abc import Mapping
from dataclasses import dataclass, field
from decimal import Decimal, InvalidOperation
from functools import cache
from pathlib import Path
from typing import Any

from jsonschema import Draft202012Validator
from pydantic import ValidationError

from app.api.models.decision_card import DecisionCardOut
from app.db.enums import ActionType, Agent, AutonomyLevel
from app.rules.base import RuleOutcome, value_of

SCHEMA_PATH = Path(__file__).resolve().parents[3] / "schemas" / "decision_card.schema.json"

# Actions each agent may propose (the state machine rejects the rest). Nothing here is L2 for the
# document agent: it only reads, classifies, extracts and proposes.
ALLOWED_ACTIONS: dict[str, frozenset[str]] = {
    Agent.DOCUMENT.value: frozenset(
        a.value
        for a in (
            ActionType.OPEN_PASSPORT,
            ActionType.ASK_OWNER,
            ActionType.REQUEST_RETAKE,
            ActionType.NO_ACTION,
            ActionType.ABSTAIN,
        )
    ),
}

NUMBER = re.compile(r"\d+(?:,\d{2,3})*(?:\.\d+)?")
CHECKS = (
    "schema_ok",
    "action_in_allowed_set",
    "citations_valid",
    "arithmetic_recomputed",
    "linter_ok",
)


@dataclass
class VerifyContext:
    document_id: int
    fields: Mapping[str, Any]  # extraction fields; empty when nothing was extracted
    outcomes: list[RuleOutcome]
    banned_phrases: list[str]
    classification: str | None = None  # doc type, citable as `doc:<id>` evidence


@dataclass
class Report:
    flags: dict[str, bool] = field(default_factory=lambda: dict.fromkeys(CHECKS, False))
    problems: list[str] = field(default_factory=list)

    @property
    def ok(self) -> bool:
        return all(self.flags.values())

    @property
    def failed(self) -> str | None:
        return next((c for c in CHECKS if not self.flags[c]), None)


@cache
def _validator() -> Draft202012Validator:
    return Draft202012Validator(json.loads(SCHEMA_PATH.read_text("utf-8")))


def _check_schema(card: Mapping[str, Any]) -> list[str]:
    problems = [
        f"{'/'.join(map(str, e.absolute_path)) or '<card>'}: {e.message}"
        for e in _validator().iter_errors(card)
    ]
    if not problems:
        try:
            DecisionCardOut.model_validate(card)
        except ValidationError as exc:
            problems = [f"model: {err['loc']}: {err['msg']}" for err in exc.errors()]
    return problems


def _check_action(card: Mapping[str, Any]) -> list[str]:
    agent, action = card["agent"], card["proposed_action"]["type"]
    allowed = ALLOWED_ACTIONS.get(agent, frozenset())
    problems = []
    if action not in allowed:
        problems.append(f"action {action} is not allowed for the {agent} agent")
    level, needs = card["autonomy_level"], card["approval"]["required"]
    if level == AutonomyLevel.L2.value and not needs:
        problems.append("an L2 action must require approval")
    if level == AutonomyLevel.L2.value and agent == Agent.DOCUMENT.value:
        problems.append("the document agent has no L2 actions")
    return problems


def _cite_exists(cite: str, ctx: VerifyContext) -> bool:
    kind, _, key = cite.partition(":")
    if kind == "doc":
        return key == str(ctx.document_id)
    if kind == "field":
        return key in ctx.fields
    if kind == "rule":
        return any(o.rule_id == key for o in ctx.outcomes)
    return False


def _cites(card: Mapping[str, Any]) -> list[str]:
    cited = list(card["inputs"]["evidence_ids"])
    for c in (card.get("rationale") or {}).get("claims") or []:
        cited += c["cites"]
    for h in card.get("hypotheses") or []:
        cited += [*h["supports"], *h["against"]]
    return cited


def _numbers(text: str) -> set[Decimal]:
    out = set()
    for tok in NUMBER.findall(text):
        try:
            out.add(Decimal(tok.replace(",", "")))
        except InvalidOperation:  # pragma: no cover - the pattern only matches numbers
            continue
    return out


def _supported_numbers(cites: list[str], ctx: VerifyContext) -> set[Decimal]:
    nums: set[Decimal] = set()
    for cite in cites:
        kind, _, key = cite.partition(":")
        if kind == "rule":
            for o in ctx.outcomes:
                if o.rule_id == key:
                    blob = " ".join(
                        [o.message, o.expected or "", o.actual or "",
                         json.dumps(o.evidence_refs, default=str)]
                    )  # fmt: skip
                    nums |= _numbers(blob)
        elif kind == "field":
            v = value_of(ctx.fields.get(key))
            nums |= _numbers(v if isinstance(v, str) else json.dumps(v, default=str))
        elif kind == "doc":
            nums.add(Decimal(key))
    return nums


def _check_numbers(card: Mapping[str, Any], ctx: VerifyContext) -> list[str]:
    problems = []
    for c in (card.get("rationale") or {}).get("claims") or []:
        unsupported = _numbers(c["text"]) - _supported_numbers(c["cites"], ctx)
        if unsupported:
            shown = ", ".join(sorted(format(n, "f") for n in unsupported))
            problems.append(f"claim has numbers no cited result supports ({shown}): {c['text']!r}")
    return problems


def _texts(card: Mapping[str, Any]) -> list[str]:
    out = [c["text"] for c in (card.get("rationale") or {}).get("claims") or []]
    out += [h["cause"] for h in card.get("hypotheses") or []]

    def walk(o: Any) -> None:
        if isinstance(o, str):
            out.append(o)
        elif isinstance(o, Mapping):
            for v in o.values():
                walk(v)
        elif isinstance(o, list | tuple):
            for v in o:
                walk(v)

    walk(card["proposed_action"].get("params"))
    return out


def _check_linter(card: Mapping[str, Any], ctx: VerifyContext) -> list[str]:
    banned = [p.lower() for p in ctx.banned_phrases]
    return [
        f"banned phrase {p!r} in: {t!r}"
        for t in _texts(card)
        for p in banned
        if p in t.lower()
    ]  # fmt: skip


def verify_card(card: Mapping[str, Any], ctx: VerifyContext) -> Report:
    report = Report()
    steps = (
        ("schema_ok", lambda: _check_schema(card)),
        ("action_in_allowed_set", lambda: _check_action(card)),
        ("citations_valid", lambda: [
            f"cited ID does not exist: {c}" for c in _cites(card) if not _cite_exists(c, ctx)
        ]),
        ("arithmetic_recomputed", lambda: _check_numbers(card, ctx)),
        ("linter_ok", lambda: _check_linter(card, ctx)),
    )  # fmt: skip
    for name, check in steps:
        problems = check()
        if problems:
            report.problems += problems
            return report  # first failure stops the run; later flags stay False
        report.flags[name] = True
    return report
