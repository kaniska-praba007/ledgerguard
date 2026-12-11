"""A learned numbering rule for one supplier (S2 PR 6). Pure: no database, no model.

The matcher already ignores the financial year, separators, leading zeros and generic prefixes.
What it cannot decide is two different series letters ("A-045" on the bill, "B-045" in the
government list). When a person confirms such a pair, the rule remembers which two series that
supplier means by the same one. The pattern is worked out here from the two confirmed numbers;
a model never writes one. It only stands in for the number comparison: GSTIN, date and amounts
are still checked by the rules.
"""

from typing import Any

from app.rules.matching import number_key
from app.rules.packs import Pack


def derive(bill_number: str, record_number: str, tolerances: Pack) -> dict[str, Any] | None:
    """The pattern behind a confirmed pair, or None when numbering is not what differed."""
    bill, record = (number_key(n, tolerances) for n in (bill_number, record_number))
    if bill.serial != record.serial or not bill.series or not record.series:
        return None
    if bill.series == record.series:
        return None
    return {"bill_series": list(bill.series), "record_series": list(record.series)}


def fits(pattern: dict[str, Any], bill_number: str, record_number: str, tolerances: Pack) -> bool:
    bill, record = (number_key(n, tolerances) for n in (bill_number, record_number))
    years_agree = bill.year == record.year or bill.year is None or record.year is None
    return (
        bill.serial == record.serial
        and years_agree
        and list(bill.series) == pattern["bill_series"]
        and list(record.series) == pattern["record_series"]
    )


def describe(pattern: dict[str, Any]) -> str:
    bill, record = ("/".join(pattern[k]) for k in ("bill_series", "record_series"))
    return f'series "{bill}" on the bill is series "{record}" in the government list'
