"""Timing (RQ-10, NS-06, NS-07): is a bill that is not on the government record late, or just not
due there yet? Pure: no database. Due days come from `gst.timing_windows` (UNVERIFIED), picked by
the invoice date; the month-end window is ours (`gst.tolerances`).

A bill is TIMING when its supplier files quarterly and the quarter's return is not yet due, or when
it is dated at the end of a month and may be reported with the next month. It stops being TIMING
only when that due date has passed AND the GSTR-2B for the expected period has been received:
without that file we cannot say the bill is missing from it.

A supplier whose filing frequency is unknown is treated as monthly, and the result says so.
"""

from calendar import month_name, monthrange
from collections.abc import Collection
from dataclasses import dataclass
from datetime import date, timedelta

from app.db.enums import FilingFrequency
from app.rules.packs import Pack


def period_of(day: date) -> str:
    return f"{day.year:04d}-{day.month:02d}"


def first_day(period: str) -> date:
    return date.fromisoformat(f"{period}-01")


def last_day(period: str) -> date:
    start = first_day(period)
    return start.replace(day=monthrange(start.year, start.month)[1])


def next_period(period: str, steps: int = 1) -> str:
    for _ in range(steps):
        period = period_of(last_day(period) + timedelta(days=1))
    return period


def day_after_period(period: str, day: int) -> date:
    """Day `day` of the month following `period`."""
    return first_day(next_period(period)).replace(day=day)


@dataclass(frozen=True)
class Timing:
    is_timing: bool
    expected_period: str  # the return the bill should appear in
    expected_by: date  # the supplier's due date for that return
    reason: str
    frequency_assumed: bool = False


def assess(
    invoice_date: date,
    frequency: str,
    as_of: date,
    periods_with_2b: Collection[str],
    windows: Pack,
    tolerances: Pack,
) -> Timing | None:
    """None when the pack version in force on the invoice date has no GSTR-1 due days."""
    due = windows.value.get("gstr1_due_date", {})
    if "monthly_day_of_following_month" not in due:
        return None
    period = period_of(invoice_date)
    month_end_days = int(tolerances.value["month_end_days"])
    assumed = frequency == FilingFrequency.UNKNOWN

    if frequency == FilingFrequency.QRMP:
        expected = period
        while first_day(expected).month not in due["quarter_end_months"]:
            expected = next_period(expected)
        by = day_after_period(expected, due["quarterly_day_of_month_after_quarter"])
        reason = "the supplier files quarterly and that quarter's return is not due yet"
    elif (last_day(period) - invoice_date).days < month_end_days:
        expected = next_period(period)
        by = day_after_period(expected, due["monthly_day_of_following_month"])
        reason = "a month-end bill may be reported with the next month's return"
    else:
        by = day_after_period(period, due["monthly_day_of_following_month"])
        return Timing(False, period, by, "the supplier files monthly", assumed)

    waiting = as_of <= by or expected not in periods_with_2b
    return Timing(waiting, expected, by, reason, assumed)


def itc_claim_last_date(invoice_date: date, windows: Pack, financial_year: Pack) -> date:
    """The s.16(4) date for an invoice: the pack's day and month, following the end of the
    financial year the invoice belongs to (`gst.financial_year`). A date only; it says nothing about
    whether credit is eligible. (The annual return, if filed earlier, brings it forward.)"""
    limit = windows.value["itc_claim_time_limit"]
    month = [m.upper() for m in month_name].index(limit["month"])
    first_month = financial_year.value["first_month"]
    fy_end_year = invoice_date.year + (1 if invoice_date.month >= first_month else 0)
    return date(fy_end_year, month, limit["day_of_month"])
