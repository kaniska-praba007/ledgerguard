"""How often does a REAL model's English fail our checks? Each prompt that words a text is run
several times on the SYNTHETIC inputs in its own prompt file, behind every guardrail, inside the
token limit and the cost cap. Nothing is read from or written to a database.

    just draft-live            (writes docs/eval/draft-live.md)
"""

import argparse
import sys
from collections import Counter
from dataclasses import dataclass, field, replace
from datetime import UTC, datetime

from app.agents.budget import AgentSettings, RunBudget
from app.agents.labels import label
from app.agents.orchestrator import UNAVAILABLE, run_agent_step
from app.agents.prompts import load_library
from app.agents.registry import load_registry
from app.agents.slots import REQUIRED
from app.agents.textmodel import TextModel, text_model_from_env
from app.rules.packs import REPO_ROOT, load_packs
from app.runtime.local import LocalRuntime
from app.runtime.port import DraftFacts, StepTask

OUT = REPO_ROOT / "docs" / "eval" / "draft-live.md"
TARGET = "under 10% of English steps fall back to the standard wording (ASSUMED target)"
ACTIONS = {
    "p-chase-r1-01": "DRAFT_SUPPLIER_QUERY",
    "p-chase-r2-01": "DRAFT_SUPPLIER_QUERY",
    "p-corrected-bill-01": "DRAFT_SUPPLIER_QUERY",
    "p-corrected-bill-02": "DRAFT_SUPPLIER_QUERY",
    "p-candidate-match-01": "ASK_OWNER",
    "p-ca-note-01": "NO_ACTION",
    "p-why-01": "NO_ACTION",
    "p-why-02": "NO_ACTION",
    "p-why-month-01": "NO_ACTION",
    "p-month-summary-02": "NO_ACTION",
    "p-ask-02": "NO_ACTION",
}
MONEY_SLOTS = ("to_pay", "pay_by", "tax_collected", "credit_confirmed", "stuck")
ASK_FACTS = {  # synthetic, shaped like app/passports/ask.py's
    "to_pay": "the tax to pay is ₹31,600",
    "pay_by": "the last day to pay it is 20 Dec 2026",
    "credit_confirmed": "the confirmed credit is ₹59,000",
    "stuck": "the credit still stuck is ₹9,000",
    "case_1": (
        "bill 0457 from Nandi Paint Distributors is not in the government list yet, "
        "with ₹9,000 at stake (waiting for the supplier)"
    ),
    "out_of_scope": "I can only answer from your business's records.",
}
QUESTIONS = (
    "How much tax do I have to pay, and by when?",
    "Which bill is stuck?",
    "How much credit is confirmed?",
    "What happened with Nandi Paint?",
    "What is the weather today?",
)


@dataclass
class Tally:
    asked: int = 0
    fell_back: int = 0
    unavailable: int = 0  # the provider did not answer: not a verdict on the words
    reasons: Counter = field(default_factory=Counter)


def task_for(prompt_id: str, turn: int) -> StepTask:
    prompt = load_library()[prompt_id]
    agent = load_registry().agent(prompt.agent)
    read = next(t for t in agent.tools if t.startswith("read_"))
    untrusted = {}
    if prompt_id == "p-ask-02":
        values = slots = ASK_FACTS
        facts = DraftFacts(bill_numbers=("0457",), names=("Nandi Paint Distributors", "Kaaval"))
        untrusted = {"question": QUESTIONS[turn % len(QUESTIONS)]}
    else:
        given = prompt.eval_cases[0]["input"]
        values = given["values"]
        facts = DraftFacts(**{k: tuple(v) for k, v in given.get("facts", {}).items()})
        slots = dict(values)
        if prompt_id == "p-month-summary-02":
            slots |= {n: f"{label(n, 'en')} {values[n]}" for n in MONEY_SLOTS}
    return StepTask(
        agent_id=agent.id,
        prompt_id=prompt_id,
        lang="en",
        action=ACTIONS[prompt_id],
        evidence={"case:synthetic": tuple(values.values())},
        sources={read: values},
        claims=(("Checked against the records.", ("case:synthetic",)),),
        facts=facts,
        untrusted=untrusted,
        slots=slots,
        required_slots=REQUIRED.get(prompt_id, ()),
    )


def measure(
    model: TextModel, settings: AgentSettings, times: int
) -> tuple[dict[str, Tally], int, str | None]:
    """(per prompt, tokens used, why it stopped early)."""
    packs = load_packs()
    today = packs.settings_date()
    runtime = LocalRuntime(model=model)
    settings = replace(settings, live_draft_langs=frozenset({"en"}))
    tallies = {p: Tally() for p in ACTIONS}
    tokens, cost = 0, 0
    for turn in range(times):
        for prompt_id, tally in tallies.items():
            budget = RunBudget.from_packs(packs, today, day_tokens=tokens)
            budget.day_cost += cost
            if settings.kill_switch:
                return tallies, tokens, "the kill switch is on"
            if reason := budget.why_not(settings):
                return tallies, tokens, reason
            outcome = run_agent_step(
                runtime,
                task_for(prompt_id, turn),
                decision_id=f"dc-draft-live-{prompt_id}-{turn}",
                client_id=0,
                period="2026-11",
                run_kind="DRAFT_LIVE",
                as_of=today,
                packs=packs,
                settings=settings,
                budget=budget,
            )
            tokens, cost = budget.day_tokens, budget.day_cost
            if outcome.fallback_reason == UNAVAILABLE:
                tally.unavailable += 1
                continue
            tally.asked += 1
            if outcome.fallback_reason:
                tally.fell_back += 1
                last = outcome.rejections[-1] if outcome.rejections else None
                tally.reasons[last.problems[0][:120] if last else outcome.fallback_reason] += 1
    return tallies, tokens, None


def _rate(fell_back: int, asked: int) -> str:
    return f"{100 * fell_back / asked:.0f}%" if asked else "not measured"


def report(tallies: dict[str, Tally], tokens: int, stopped: str | None, times: int) -> str:
    asked = sum(t.asked for t in tallies.values())
    fell = sum(t.fell_back for t in tallies.values())
    lines = [
        "# Live English drafts: how often the standard wording is used",
        "",
        f"Real model calls on synthetic inputs, {datetime.now(UTC):%Y-%m-%d}. "
        f"Each prompt up to {times} times; a step gets two attempts. Target: {TARGET}.",
        "",
        f"**Overall: {fell} of {asked} steps fell back ({_rate(fell, asked)}).** "
        f"Tokens used: {tokens}.",
        "",
        "| Prompt | Steps answered | Fell back | Rate | No answer from the provider |",
        "|---|---|---|---|---|",
    ]
    lines += [
        f"| {p} | {t.asked} | {t.fell_back} | {_rate(t.fell_back, t.asked)} | {t.unavailable} |"
        for p, t in tallies.items()
    ]
    if stopped:
        lines += ["", f"Stopped early: {stopped}."]
    why = [f"- {p}: {r} (×{n})" for p, t in tallies.items() for r, n in t.reasons.most_common(3)]
    if why:
        lines += ["", "## Why steps fell back", *why]
    return "\n".join([*lines, ""])


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--times", type=int, default=5)
    args = parser.parse_args()
    model = text_model_from_env()
    if model is None:
        print("No model is set up: set GEMINI_API_KEY and GEMINI_MODEL_TEXT (see .env.example).")
        return 1
    text = report(*measure(model, AgentSettings.from_env(), args.times), args.times)
    OUT.write_text(text, "utf-8")
    print(text)
    return 0


if __name__ == "__main__":
    sys.exit(main())
