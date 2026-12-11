"""Named slots: the model writes the words, code writes every figure.

A model's text may say `{to_pay}`; it may not say 31,600. Before anything is filled in, the text
is refused if it holds a digit of any script (GST form names such as GSTR-2B apart), a slot we
did not offer, a brace that is not a slot, no slot at all, or lacks a slot it had to use.

Slots alone do not stop a model putting the wrong one after its own words ("tax collected:
{to_pay}"). Where nobody approves the text, code makes each slot carry its own label, so the
filled phrase says what it is wherever it lands.
"""

import re
from collections.abc import Iterable, Mapping

from app.agents.draft_checks import TERMS

SLOT = re.compile(r"\{([a-z][a-z0-9_]*)\}")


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
    """Only for text that has passed `problems`."""
    return SLOT.sub(lambda m: slots[m.group(1)], text)
