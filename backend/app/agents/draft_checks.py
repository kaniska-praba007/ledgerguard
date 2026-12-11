"""The checks on words an agent wrote, and the fence around words from outside.

Input: bill text and supplier replies are data, never instructions. They go between delimiters
carrying a random nonce, with anything delimiter-like removed from inside.

Output: every amount, bill number, GSTIN, date and number must be one of the case's facts; the
text must be in the recipient's script and within the length limit; no banned phrase.

The check is strict where it can be: an amount must carry ₹ or Rs, a date must be written in
figures (month and weekday names are rejected), words like "lakh" are rejected, and so are links
and addresses. A draft that fails gets the template instead.

Limits we know about:
- It checks that each value is one of the case's values, not that it is used for the right thing.
  Two real values swapped in a sentence pass. This is why a supplier message is L2 (the owner
  reads it next to the fact line that code wrote) and the month summary uses no model.
- Numbers spelt out as words ("nine") are not read.
- Names are checked in Latin script only. A made-up name written in Tamil, Kannada or Hindi
  script is not caught, nor in English one in lower case or at the start of a sentence.
- Up to 20% of the letters may be in another script (`ops.draft_checks`).
"""

import re
import unicodedata
from collections.abc import Iterable
from datetime import date
from decimal import Decimal

from app.dates import MONTHS
from app.runtime.port import DraftFacts

# GST words that may appear in any language
TERMS = (
    "GSTR-2B", "GSTR-3B", "GSTR-1", "GSTR", "GSTIN", "IGST", "CGST", "SGST", "GST", "ITC",
    "IMS", "HSN", "IFF", "WhatsApp", "CA",
)  # fmt: skip
# A date in words cannot be checked against the facts, so a draft may not use one.
ENGLISH_DATE_WORDS = re.compile(
    r"\b(?:january|february|march|april|june|july|august|september|october|november|december|"
    r"jan|feb|apr|jun|jul|aug|sept?|oct|nov|dec|monday|tuesday|wednesday|thursday|friday|"
    r"saturday|sunday|today|tomorrow|yesterday)\b|\d(?:st|nd|rd|th)?\s+(?:of\s+)?may\b|"
    r"\bmay\s+\d",
    re.IGNORECASE,
)
INDIC_DATE_WORDS = (
    "जनवरी फरवरी मार्च अप्रैल जुलाई अगस्त सितंबर अक्टूबर नवंबर दिसंबर "
    "ஜனவரி பிப்ரவரி மார்ச் ஏப்ரல் ஜூலை ஆகஸ்ட் செப்டம்பர் அக்டோபர் நவம்பர் டிசம்பர் "
    "ಜನವರಿ ಫೆಬ್ರವರಿ ಮಾರ್ಚ್ ಏಪ್ರಿಲ್ ಜುಲೈ ಆಗಸ್ಟ್ ಸೆಪ್ಟೆಂಬರ್ ಅಕ್ಟೋಬರ್ ನವೆಂಬರ್ ಡಿಸೆಂಬರ್"
).split()
# "₹59,000 lakh" is not ₹59,000
ENGLISH_MULTIPLIERS = re.compile(
    r"\b(?:lakhs?|lacs?|crores?|thousands?|hundreds?|millions?|billions?)\b", re.IGNORECASE
)
INDIC_MULTIPLIERS = "लाख करोड़ हज़ार हजार லட்சம் கோடி ஆயிரம் ಲಕ್ಷ ಕೋಟಿ ಸಾವಿರ".split()
LINK = re.compile(r"@|https?:|www\.|\b[\w-]+\.(?:com|in|net|org|co|io|me|ly)\b", re.IGNORECASE)
SCRIPTS = {"ta": (0x0B80, 0x0BFF), "kn": (0x0C80, 0x0CFF), "hi": (0x0900, 0x097F)}
GSTIN = re.compile(r"(?<![A-Za-z0-9])[0-9]{2}[A-Z0-9]{13}(?![A-Za-z0-9])")
DATE = re.compile(r"(?<!\d)(?:(\d{1,2})[-/.](\d{1,2})[-/.](\d{4})|(\d{4})-(\d{2})-(\d{2}))(?!\d)")
# our own style, "20 Dec 2026": checked against the facts like any other date
WRITTEN_DATE = re.compile(rf"(?<!\d)(\d{{1,2}}) ({'|'.join(MONTHS)}) (\d{{4}})(?!\d)")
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
    """The text without the names, GST terms, bill numbers and dates it is allowed to use."""
    text = WRITTEN_DATE.sub(" ", text)
    return _remove(_remove(_remove(text, facts.names), facts.bill_numbers), TERMS)


def fact_problems(text: str, facts: DraftFacts, required: Iterable[str], lang: str) -> list[str]:
    problems = [f"the text must mention {r}" for r in required if r not in text]
    work = _remove(text, facts.names)
    dates = {date.fromisoformat(d) for d in facts.dates}
    for m in WRITTEN_DATE.finditer(work):
        d, month, y = m.groups()
        try:
            found = date(int(y), MONTHS.index(month) + 1, int(d))
        except ValueError:
            found = None
        if found not in dates:
            problems.append(f"date not in the case: {m.group(0)}")
    work = WRITTEN_DATE.sub(" ", work)

    problems += [f"a link or address: {m}" for m in LINK.findall(work)]
    problems += [f"a date in words: {m}" for m in ENGLISH_DATE_WORDS.findall(work)]
    problems += [f"a date in words: {w}" for w in INDIC_DATE_WORDS if w in work]
    problems += [f"an amount in words: {m}" for m in ENGLISH_MULTIPLIERS.findall(work)]
    problems += [f"an amount in words: {w}" for w in INDIC_MULTIPLIERS if w in work]

    problems += [
        f"GSTIN not in the case: {g}" for g in GSTIN.findall(work) if g not in facts.gstins
    ]
    work = GSTIN.sub(" ", work)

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

    # An amount without ₹ is not accepted, and neither is a part of a date on its own.
    allowed = {Decimal(n) for n in facts.numbers}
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
        starts_sentence = not before or before[-1] in ".!?\n"
        if word[0].isupper() and not starts_sentence and word != "I":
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


def _plain(text: str) -> str:
    """For matching: one form of each character, no invisible ones, single spaces."""
    text = unicodedata.normalize("NFKC", text)
    text = "".join(c for c in text if unicodedata.category(c) != "Cf")
    return " ".join(text.split()).lower()


def banned_problems(texts: Iterable[str], phrases: Iterable[str]) -> list[str]:
    return [
        f"banned phrase {p!r} in: {t!r}"
        for t in texts
        for p in phrases
        if _plain(p) in _plain(t)
    ]  # fmt: skip


def pattern_problems(text: str, patterns: Iterable[str], facts: DraftFacts) -> list[str]:
    """Banned word forms (regular expressions from the pack), for words an agent wrote. Known
    names are taken out first, so a street or shop name cannot trip them."""
    plain = _plain(_remove(text, facts.names))
    return [
        f"banned wording ({p}) in: {text!r}" for p in patterns if re.search(_plain_re(p), plain)
    ]


def _plain_re(pattern: str) -> str:
    return "".join(
        c for c in unicodedata.normalize("NFKC", pattern) if unicodedata.category(c) != "Cf"
    )
