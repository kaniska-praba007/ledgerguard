"""Tiered matching of bills against 2B / IMS records (RQ-08, NS-02, NS-03). Pure: no database.

Tiers, tried in order, always within one supplier GSTIN:
- EXACT: same invoice number as printed (case and spaces ignored) and same date.
- NORMALISED: same serial after dropping the financial year, separators, leading zeros and generic
  prefixes, and dates within `match_date_window_days`. Series letters must agree, unless one side
  has none.
- CANDIDATE: looks related but is not safe to match (two possible partners, different series
  letters, or the same number with a date outside the window). A person decides.

A record is matched to at most one bill. Amounts are NEVER used to find a match (NS-02); they are
only compared after one is found. The settings come from `gst.tolerances` (DESIGN_CHOICE).
"""

import re
from collections.abc import Callable, Collection, Mapping
from dataclasses import dataclass, field
from datetime import date
from decimal import Decimal

from app.db.enums import MatchTier
from app.rules.packs import Pack

AMOUNTS = ("taxable", "igst", "cgst", "sgst")
# "24-25" or "2024-25": two years in a row. The first group may carry the century.
_YEAR_PAIR = re.compile(r"(?<![0-9])(?:20)?([0-9]{2})-([0-9]{2})(?![0-9])")
_TOKEN = re.compile(r"[A-Z]+|[0-9]+")


@dataclass(frozen=True)
class NumberKey:
    serial: str
    series: tuple[str, ...] = ()
    year: str | None = None

    @property
    def text(self) -> str:
        return "/".join([*self.series, self.serial])


def printed_number(number: str) -> str:
    return "".join(number.split()).upper()


def number_key(number: str, tolerances: Pack) -> NumberKey:
    generic = set(tolerances.value["invoice_number_generic_prefixes"])
    text = printed_number(number)
    year = None
    for found in _YEAR_PAIR.finditer(text):
        first, second = found.groups()
        if f"{int(first) + 1:02d}".endswith(second):
            year = f"{first}-{second}"
            text = text[: found.start()] + " " + text[found.end() :]
            break
    tokens = [t.lstrip("0") or "0" if t.isdigit() else t for t in _TOKEN.findall(text)]
    digits = [i for i, t in enumerate(tokens) if t.isdigit()]
    if not digits:
        return NumberKey(printed_number(number), year=year)
    last = digits[-1]
    series = tuple(t for i, t in enumerate(tokens) if i != last and t not in generic)
    return NumberKey(tokens[last], series, year)


@dataclass(frozen=True)
class Entry:
    """A bill or a return record, reduced to what matching and comparing need."""

    id: int
    gstin: str
    number: str
    day: date
    amounts: Mapping[str, Decimal | None] = field(default_factory=dict)


@dataclass(frozen=True)
class Pair:
    bill: Entry
    record: Entry
    tier: MatchTier
    keys: dict[str, str]
    differences: dict[str, dict[str, str]]  # amount -> {"bill": ..., "record": ...}


@dataclass
class Matching:
    matched: list[Pair]
    candidates: list[Pair]
    unmatched_bills: list[Entry]  # no match and no candidate
    unmatched_records: list[Entry]


def differences(bill: Entry, record: Entry, tolerances: Pack) -> dict[str, dict[str, str]]:
    limit = Decimal(tolerances.value["invoice_total_inr"])
    out = {}
    for name in AMOUNTS:
        ours, theirs = bill.amounts.get(name), record.amounts.get(name)
        if ours is not None and theirs is not None and abs(ours - theirs) > limit:
            out[name] = {"bill": f"{ours:.2f}", "record": f"{theirs:.2f}"}
    return out


def match(
    bills: list[Entry],
    records: list[Entry],
    tolerances: Pack,
    confirmed: Collection[tuple[int, str]] = (),
) -> Matching:
    """`confirmed` holds (bill id, record number) pairs a person said are the same purchase.
    Such a pair counts as matched; it stays in the CANDIDATE tier, because no rule proved it."""
    window = int(tolerances.value["match_date_window_days"])
    keys = {n: number_key(n, tolerances) for n in {e.number for e in [*bills, *records]}}

    def same_supplier(b: Entry, r: Entry) -> bool:
        return b.gstin.upper() == r.gstin.upper()

    def near(b: Entry, r: Entry) -> bool:
        return abs((b.day - r.day).days) <= window

    def exact(b: Entry, r: Entry) -> bool:
        return (
            same_supplier(b, r)
            and b.day == r.day
            and printed_number(b.number) == printed_number(r.number)
        )

    def normalised(b: Entry, r: Entry) -> bool:
        x, y = keys[b.number], keys[r.number]
        series_agree = x.series == y.series or not x.series or not y.series
        years_agree = x.year == y.year or x.year is None or y.year is None
        return (
            same_supplier(b, r)
            and near(b, r)
            and x.serial == y.serial
            and series_agree
            and years_agree
        )

    def related(b: Entry, r: Entry) -> bool:
        if not same_supplier(b, r):
            return False
        same_printed = printed_number(b.number) == printed_number(r.number)
        return same_printed or (near(b, r) and keys[b.number].serial == keys[r.number].serial)

    def pair(b: Entry, r: Entry, tier: MatchTier) -> Pair:
        shown = {
            "bill_number": b.number,
            "record_number": r.number,
            "normalised": keys[b.number].text,
            "bill_date": b.day.isoformat(),
            "record_date": r.day.isoformat(),
        }
        return Pair(b, r, tier, shown, differences(b, r, tolerances))

    matched: list[Pair] = []
    candidates: list[Pair] = []
    free_bills = {b.id: b for b in bills}
    free_records = {r.id: r for r in records}

    def tier_pass(tier: MatchTier, fits: Callable[[Entry, Entry], bool]) -> None:
        hits = [(b, r) for b in free_bills.values() for r in free_records.values() if fits(b, r)]
        bill_hits = [b.id for b, _ in hits]
        record_hits = [r.id for _, r in hits]
        for b, r in hits:
            alone = bill_hits.count(b.id) == 1 and record_hits.count(r.id) == 1
            if alone and tier != MatchTier.CANDIDATE:
                matched.append(pair(b, r, tier))
            else:
                candidates.append(pair(b, r, MatchTier.CANDIDATE))
        for b, r in hits:  # an ambiguous entry is not offered to a weaker tier
            free_bills.pop(b.id, None)
            free_records.pop(r.id, None)

    for bill_id, number in sorted(confirmed):
        b = free_bills.get(bill_id)
        r = next(
            (
                r
                for r in free_records.values()
                if r.number == number and b is not None and same_supplier(b, r)
            ),
            None,
        )
        if r is not None:
            matched.append(pair(b, r, MatchTier.CANDIDATE))
            del free_bills[b.id], free_records[r.id]

    tier_pass(MatchTier.EXACT, exact)
    tier_pass(MatchTier.NORMALISED, normalised)
    tier_pass(MatchTier.CANDIDATE, related)
    return Matching(matched, candidates, list(free_bills.values()), list(free_records.values()))
