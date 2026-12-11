"""The checks on words an agent wrote, and the fence around words from outside.

Input: bill text and supplier replies are data, never instructions. They go between delimiters
carrying a random nonce, with anything delimiter-like removed from inside.

Output: every amount, bill number, GSTIN, date and number must be one of the case's facts; the
text must be in the recipient's script and within the length limit; no banned phrase.

Limits we know about: amounts written out in words are not read. Names are checked in Latin
script only (in Tamil, Kannada or Hindi text, any Latin word that is not a known name or GST term
is rejected, but a made-up name written in that script is not caught). In English, a made-up name
at the start of a sentence is not caught.
"""

import re
import unicodedata
from collections.abc import Iterable
from datetime import date
from decimal import Decimal

from app.runtime.port import DraftFacts

# GST words that may appear in any language
TERMS = (
    "GSTR-2B", "GSTR-3B", "GSTR-1", "GSTR", "GSTIN", "IGST", "CGST", "SGST", "GST", "ITC",
    "IMS", "HSN", "IFF", "WhatsApp", "CA",
)  # fmt: skip
ENGLISH_CAPITALS = frozenset(
    "I January February March April May June July August September October November December "
    "Monday Tuesday Wednesday Thursday Friday Saturday Sunday".split()
)
SCRIPTS = {"ta": (0x0B80, 0x0BFF), "kn": (0x0C80, 0x0CFF), "hi": (0x0900, 0x097F)}
GSTIN = re.compile(r"(?<![A-Za-z0-9])[0-9]{2}[A-Z0-9]{13}(?![A-Za-z0-9])")
DATE = re.compile(r"(?<!\d)(?:(\d{1,2})[-/.](\d{1,2})[-/.](\d{4})|(\d{4})-(\d{2})-(\d{2}))(?!\d)")
MONEY = re.compile(r"(?:₹|(?<![A-Za-z])(?:Rs\.?|INR))\s*(\d[\d,]*(?:\.\d+)?)", re.IGNORECASE)
CODE = re.compile(r"(?<![A-Za-z0-9])[A-Z]{1,5}[-/]\d+")
NUMBER = re.compile(r"\d+(?:,\d{2,3})*(?:\.\d+)?")
ORDINAL = re.compile(r"(?<=\d)(?:st|nd|rd|th)(?![A-Za-z])")
LATIN_WORD = re.compile(r"[A-Za-z][A-Za-z']+")


def fence(label: str, text: str, nonce: str) -> str:
    cleaned = re.sub(r"<<+|>>+", " ", text).replace(nonce, " ")
    return f"<<<DATA {label} {nonce}\n{cleaned}\nEND {label} {nonce}>>>"


def _remove(text: str, words: Iterable[str]) -> str:
    """Take out each of `words` where it stands alone, longest first."""
    for word in sorted(filter(None, words), key=len, reverse=True):
        pattern = rf"(?<![A-Za-z0-9]){re.escape(word)}(?![A-Za-z0-9])"
        text = re.sub(pattern, " ", text, flags=re.IGNORECASE)
    return text


def _decimal(token: str) -> Decimal:
    return Decimal(token.replace(",", ""))


def strip_known(text: str, facts: DraftFacts) -> str:
    """The text without the names, GST terms and bill numbers it is allowed to use."""
    return _remove(_remove(_remove(text, facts.names), facts.bill_numbers), TERMS)


def fact_problems(text: str, facts: DraftFacts, required: Iterable[str], lang: str) -> list[str]:
    problems = [f"the text must mention {r}" for r in required if r not in text]
    work = _remove(text, facts.names)

    problems += [
        f"GSTIN not in the case: {g}" for g in GSTIN.findall(work) if g not in facts.gstins
    ]
    work = GSTIN.sub(" ", work)

    dates = {date.fromisoformat(d) for d in facts.dates}
    for m in DATE.finditer(work):
        d, mo, y, y2, mo2, d2 = m.groups()
        try:
            found = date(int(y or y2), int(mo or mo2), int(d or d2))
        except ValueError:
            found = None
        if found not in dates:
            problems.append(f"date not in the case: {m.group(0)}")
    work = DATE.sub(" ", work)

    money = {Decimal(v) for v in facts.money}
    problems += [
        f"amount not in the case: {token}"
        for token in MONEY.findall(work)
        if _decimal(token.rstrip(",")) not in money
    ]
    work = MONEY.sub(" ", work)

    work = _remove(_remove(work, facts.bill_numbers), TERMS)
    problems += [f"bill number not in the case: {c}" for c in CODE.findall(work)]
    work = CODE.sub(" ", work)
    work = ORDINAL.sub("", work)

    allowed = money | {Decimal(n) for n in facts.numbers}
    allowed |= {Decimal(part) for d in dates for part in (d.day, d.month, d.year)}
    problems += [
        f"number not in the case: {token}"
        for token in NUMBER.findall(work)
        if _decimal(token) not in allowed
    ]
    work = NUMBER.sub(" ", work)
    return problems + _name_problems(work, lang)


def _name_problems(work: str, lang: str) -> list[str]:
    """`work` is the text with every known name, term and figure already removed."""
    if lang != "en":
        return [f"unknown Latin word or name: {w}" for w in LATIN_WORD.findall(work)]
    problems = []
    for m in LATIN_WORD.finditer(work):
        word = m.group(0)
        before = work[: m.start()].rstrip(" \t\"'(")
        starts_sentence = not before or before[-1] in ".!?:\n—·"
        if word[0].isupper() and not starts_sentence and word not in ENGLISH_CAPITALS:
            problems.append(f"name not in the case: {word}")
    return problems


def script_problems(text: str, lang: str, facts: DraftFacts, min_share: Decimal) -> list[str]:
    letters = [c for c in strip_known(text, facts) if unicodedata.category(c)[0] in "LM"]
    if not letters:
        return []
    if lang == "en":
        ours = sum(c.isascii() for c in letters)
    else:
        low, high = SCRIPTS[lang]
        ours = sum(low <= ord(c) <= high for c in letters)
    if Decimal(ours) / len(letters) < min_share:
        return [f"the text is not in the recipient's language ({lang})"]
    return []


def banned_problems(texts: Iterable[str], phrases: Iterable[str]) -> list[str]:
    return [
        f"banned phrase {p!r} in: {t!r}"
        for t in texts
        for p in phrases
        if p.lower() in t.lower()
    ]  # fmt: skip
