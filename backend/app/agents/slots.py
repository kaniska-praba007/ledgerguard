"""Named slots: the model writes the words, code writes every figure.

A model's text may say `{to_pay}`; it may not say 31,600. Before anything is filled in, the text
is refused if it holds a digit of any script (GST form names such as GSTR-2B apart), a slot we
did not offer, a brace that is not a slot, no slot at all, or lacks a slot it had to use.

Slots alone do not stop a model putting the wrong one after its own words ("tax collected:
{to_pay}"). Where nobody approves the text, code makes each slot carry its own label, so the
filled phrase says what it is wherever it lands.
"""

import json
import re
from collections.abc import Iterable, Mapping

from app.agents.draft_checks import TERMS

SLOT = re.compile(r"\{([a-z][a-z0-9_]*)\}")
# words that start our sentences and take a small letter inside one
OPENERS = frozenset({"A", "An", "Bill", "If", "It", "Its", "Next,", "So", "The", "Their"})
# What each prompt's text has to say, by slot name
REQUIRED: Mapping[str, tuple[str, ...]] = {
    "p-chase-r1-01": ("bill_no", "bill_total", "cutoff_date"),
    "p-chase-r2-01": ("bill_no", "bill_total", "cutoff_date"),
    "p-corrected-bill-01": ("bill_no", "printed_gstin", "supplier_gstin"),
    "p-corrected-bill-02": ("bill_no", "printed_rate", "rule_rate", "since_date"),
    "p-candidate-match-01": ("record_no", "record_total", "bill_no"),
    "p-ca-note-01": ("bill_no", "tax", "fix_by"),
    "p-why-01": ("bill_no",),
    "p-why-02": ("happened", "money", "next"),
    "p-why-month-01": ("task_name",),
    "p-month-summary-02": ("to_pay", "pay_by", "tax_collected", "credit_confirmed", "stuck"),
}
RULE = (
    "Write names, never values. Each fact has a name: put the name in curly braces where its "
    "value belongs, such as {bill_no}. Never write a digit yourself, in any script: every "
    "amount, date, number, rate and GSTIN is a name in braces. Use only the names given. "
    'Answer with exactly one JSON object whose only key is "text".'
)


def instructions(required: Iterable[str], example: str | None = None) -> str:
    """Added to the prompt's own instructions for a step whose figures code fills in."""
    lines = [RULE]
    if required := [f"{{{n}}}" for n in required]:
        lines.append(f"The text must contain each of: {', '.join(required)}.")
    if example and SLOT.search(example):
        answer = json.dumps({"text": example}, ensure_ascii=False)
        lines.append(f"Example of a good answer in English: {answer}")
    return "\n".join(lines)


def used(text: str) -> list[str]:
    """The slot names in the text, in order, once each."""
    return list(dict.fromkeys(SLOT.findall(text)))


def skeleton(text: str) -> str:
    """The model's own words: the text with every slot taken out."""
    return SLOT.sub(" ", text)


def problems(text: str, slots: Mapping[str, str], required: Iterable[str] = ()) -> list[str]:
    names = used(text)
    found = [f"unknown slot: {{{n}}}" for n in names if n not in slots]
    if not names:
        found.append("the text uses no fact")
    found += [f"the text must use {{{n}}}" for n in required if n not in names]
    own = skeleton(text)
    if "{" in own or "}" in own:
        found.append("a brace that is not a slot")
    for term in sorted(TERMS, key=len, reverse=True):
        own = re.sub(rf"(?<![A-Za-z0-9]){re.escape(term)}(?![A-Za-z0-9])", " ", own)
    digits = sorted({c for c in own if c.isnumeric()})
    if digits:
        found.append(f"a figure the model wrote itself: {''.join(digits)}")
    return found


def fill(text: str, slots: Mapping[str, str]) -> str:
    """Only for text that has passed `problems`. A clause that opens a sentence gets a capital,
    and one that carries on a sentence loses it ("That means the bill's...")."""

    def put(m: re.Match) -> str:
        value = slots[m.group(1)]
        before = text[: m.start()].rstrip()
        clause = " " in value and value[:1].islower() and value.split()[0].isalpha()
        if clause and (not before or before[-1] in ".!?"):
            value = value[0].upper() + value[1:]
        # on the same line, after a word or a comma; a name keeps its capital
        carries_on = text[: m.start()].rstrip(" ")[-1:]
        if (carries_on.isalpha() or carries_on == ",") and value.split(" ")[0] in OPENERS:
            value = value[0].lower() + value[1:]
        return value

    return SLOT.sub(put, text)
