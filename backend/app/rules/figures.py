"""The month's four numbers (RQ-07, RQ-08, RQ-10): tax collected, credit confirmed, credit stuck
and cash to pay, plus the two "if fixed" figures. Pure and `Decimal`: no database, no model, no
clock. The same inputs and `as_of` always give the same result.

Every figure is worked out head by head (IGST, CGST, SGST) and then summed, and carries the lines
behind it: each sale, bill, record and set-off step, whether it counts, and why. A figure's value
is exactly the sum of its included lines.

The set-off order comes from `gst.credit_utilisation` (UNVERIFIED), the due days from
`gst.timing_windows`, and how leftover IGST credit is split from `gst.tolerances` (our choice).

Nothing here decides whether credit is eligible. A bill that needs a person is "held", and the line
says who it is waiting for.
"""

from collections.abc import Collection, Iterable
from dataclasses import dataclass, replace
from datetime import date
from decimal import ROUND_UP, Decimal

from app.db.enums import ImportKind, ImsAction
from app.rules.matching import Entry, match
from app.rules.packs import Pack
from app.rules.timing import assess, day_after_period, period_of

HEADS = ("igst", "cgst", "sgst")
ZERO = Decimal("0.00")
CENT = Decimal("0.01")

FINAL = "final_2b"
ESTIMATE = "estimate_ims"


@dataclass(frozen=True)
class Heads:
    igst: Decimal = ZERO
    cgst: Decimal = ZERO
    sgst: Decimal = ZERO

    def __add__(self, other: "Heads") -> "Heads":
        return Heads(*(getattr(self, h) + getattr(other, h) for h in HEADS))

    def __neg__(self) -> "Heads":
        return Heads(*(-getattr(self, h) if getattr(self, h) else ZERO for h in HEADS))

    @property
    def total(self) -> Decimal:
        return self.igst + self.cgst + self.sgst

    @staticmethod
    def sum(items: Iterable["Heads"]) -> "Heads":
        out = Heads()
        for item in items:
            out = out + item
        return out


@dataclass(frozen=True)
class Line:
    ref: str
    kind: str  # sale | bill | return_record | hold | setoff_step
    label: str
    tax: Heads
    included: bool
    reason: str


@dataclass(frozen=True)
class Figure:
    lines: tuple[Line, ...]
    packs: tuple[Pack, ...] = ()

    @property
    def heads(self) -> Heads:
        return Heads.sum(line.tax for line in self.lines if line.included)

    @property
    def value(self) -> Decimal:
        return self.heads.total


@dataclass(frozen=True)
class Sale:
    ref: str
    label: str
    tax: Heads


@dataclass(frozen=True)
class BillIn:
    entry: Entry
    ref: str
    label: str
    tax: Heads
    frequency: str  # the supplier's filing frequency
    hold: str | None = None  # why it counts in no figure until a person acts
    note: str | None = None  # said alongside a bill that does count


@dataclass(frozen=True)
class RecordIn:
    """One row of the government list (GSTR-2B or IMS/2A view) that counts for the period."""

    entry: Entry
    ref: str
    label: str
    tax: Heads
    ims_action: str
    itc_available: str | None = None  # the portal's own flag
    credit_note: bool = False
    owner_answer: str | None = None  # reject | pending | mine, if the owner has said


@dataclass(frozen=True)
class Month:
    period: str
    as_of: date
    basis: str
    tax_collected: Figure
    credit_confirmed: Figure
    stuck: Figure
    to_pay: Figure
    to_pay_if_fixed: Figure
    credit_if_fixed: Figure
    fix_by: date
    pay_by: date


# ---------------------------------------------------------------------------- set-off


def _split_evenly(credit: Decimal, need: dict[str, Decimal]) -> dict[str, Decimal]:
    """An equal share to each head, never more than it needs; what one head can't take is shared
    among the others."""
    used = dict.fromkeys(need, ZERO)
    left, open_heads = credit, [h for h in need if need[h] > ZERO]
    while left > ZERO and open_heads:
        share = (left / len(open_heads)).quantize(CENT, ROUND_UP)
        for head in open_heads:
            take = min(share, need[head] - used[head], left)
            used[head] += take
            left -= take
        open_heads = [h for h in open_heads if used[h] < need[h]]
    return used


def set_off(
    liability: Heads, credit: Heads, utilisation: Pack, tolerances: Pack
) -> tuple[Heads, list[tuple[str, Heads]]]:
    """(cash to pay per head, [(credit head used, amounts it paid per liability head)])."""
    owed = {h: getattr(liability, h) for h in HEADS}
    left = {h: getattr(credit, h) for h in HEADS}
    steps: list[tuple[str, Heads]] = []
    for step in utilisation.value["steps"]:
        source, targets = step["credit"], step["against"]
        if step.get("split_leftover") and tolerances.value["split_leftover_credit_evenly"]:
            used = _split_evenly(left[source], {h: owed[h] for h in targets})
        else:  # fill each head in turn
            used, available = {}, left[source]
            for head in targets:
                used[head] = min(available, owed[head])
                available -= used[head]
        for head, amount in used.items():
            owed[head] -= amount
            left[source] -= amount
        if any(used.values()):
            steps.append((source, Heads(**used)))
    return Heads(**owed), steps


def _cash(
    liability: Heads, credit: Heads, utilisation: Pack, tolerances: Pack, what: str
) -> Figure:
    _, steps = set_off(liability, credit, utilisation, tolerances)
    lines = [
        Line("output-tax", "setoff_step", "Tax collected on sales", liability, True,
             "what is owed before any credit"),
    ]  # fmt: skip
    for number, (source, used) in enumerate(steps, start=1):
        paid = " and ".join(h.upper() for h in HEADS if getattr(used, h))
        lines.append(
            Line(
                f"setoff-{number}",
                "setoff_step",
                f"{source.upper()} credit used against {paid}",
                -used,
                True,
                f"{what}, in the order of rule pack {utilisation.pack} v{utilisation.version}",
            )
        )
    return Figure(tuple(lines), (utilisation, tolerances))


# ---------------------------------------------------------------------------- the unknown record


def _day(d: date) -> str:
    return f"{d.day} {d:%b %Y}"


def unknown_record_reason(record: RecordIn, as_of: date, deemed_on: date) -> str:
    """Why a record with no bill is never counted, and whether it is a risk. It is a risk whenever
    the government list shows no rejection or hold, because it then counts there as accepted."""
    if record.ims_action == ImsAction.REJECT:
        return "Left out: rejected in IMS, and there is no bill for it."
    if record.ims_action == ImsAction.PENDING:
        return "Left out: kept pending in IMS, and there is no bill for it."
    if record.ims_action == ImsAction.ACCEPT:
        return "Left out: accepted in IMS, but there is no bill for it in the books."

    said = {
        "reject": "The owner says it is not theirs, but no rejection shows in IMS.",
        "pending": "The owner wants it kept pending, but IMS does not show that yet.",
        "mine": "The owner says it is theirs, but there is no bill for it in the books.",
        None: "There is no bill for it in the books and nobody has acted.",
    }[record.owner_answer]
    if as_of >= deemed_on:
        then = f"It counts as accepted (deemed accepted) from {_day(deemed_on)}."
    else:
        then = f"If nothing is done in IMS by {_day(deemed_on)}, it counts as accepted."
    return f"Risk, not counted: {said} {then}"


# ---------------------------------------------------------------------------- the month


def compute_month(
    *,
    period: str,
    as_of: date,
    sales: list[Sale],
    bills: list[BillIn],
    records: list[RecordIn],
    list_kind: str | None,  # the kind of government list in `records`; None if none yet
    periods_with_2b: Collection[str],
    utilisation: Pack,
    tolerances: Pack,
    windows: Pack,
    confirmed: Collection[tuple[int, str]] = (),
) -> Month:
    """`confirmed`: (bill id, record number) pairs a person said are the same purchase."""
    collected = Figure(
        tuple(Line(s.ref, "sale", s.label, s.tax, True, "a sale of this period") for s in sales)
    )

    final = list_kind == ImportKind.GSTR_2B
    list_name = "GSTR-2B" if final else "IMS/2A view"
    deemed_on = day_after_period(
        period, windows.value["gstr2b_generation"]["day_of_following_month"]
    )
    by_bill = {b.entry.id: b for b in bills}
    by_record = {r.entry.id: r for r in records}
    result = match(
        [b.entry for b in bills],
        [r.entry for r in records if not r.credit_note],
        tolerances,
        confirmed,
    )
    credit: list[Line] = []
    stuck: list[Line] = []

    for pair in result.matched:
        bill, record = by_bill[pair.bill.id], by_record[pair.record.id]
        if bill.hold:
            line = Line(bill.ref, "hold", bill.label, record.tax, False, bill.hold)
        elif record.ims_action == ImsAction.REJECT:
            line = Line(bill.ref, "bill", bill.label, record.tax, False,
                        "Left out: rejected in IMS.")  # fmt: skip
        elif record.ims_action == ImsAction.PENDING:
            line = Line(bill.ref, "bill", bill.label, record.tax, False,
                        "Left out: kept pending in IMS.")  # fmt: skip
        elif pair.differences:
            names = ", ".join(sorted(pair.differences))
            line = Line(bill.ref, "hold", bill.label, record.tax, False,
                        f"Held: potential reconciliation issue, the bill and the {list_name} "
                        f"differ on {names}.")  # fmt: skip
        elif (record.itc_available or "").upper() in ("N", "NO"):
            line = Line(bill.ref, "bill", bill.label, record.tax, False,
                        f"Left out: the {list_name} itself marks it as not available.")  # fmt: skip
        else:
            reason = f"on the {list_name} and matches the bill"
            if bill.note:
                reason += f"; {bill.note}"
            line = Line(bill.ref, "bill", bill.label, record.tax, True, reason)
        credit.append(line)

    for pair in result.candidates:
        bill = by_bill[pair.bill.id]
        credit.append(
            Line(bill.ref, "hold", bill.label, by_record[pair.record.id].tax, False,
                 "Held: this bill and record may be the same; a person has to confirm.")
        )  # fmt: skip

    for entry in result.unmatched_bills:
        bill = by_bill[entry.id]
        if period_of(entry.day) != period:
            continue
        if bill.hold:
            line = Line(bill.ref, "hold", bill.label, bill.tax, False, bill.hold)
            credit.append(line)
            stuck.append(line)
            continue
        if list_kind is None:
            reason = "No government list for this month has been received yet."
            stuck.append(Line(bill.ref, "bill", bill.label, bill.tax, False, reason))
            continue
        timing = assess(entry.day, bill.frequency, as_of, periods_with_2b, windows, tolerances)
        if timing is not None and timing.is_timing:
            reason = f"Not late yet: {timing.reason} (due {_day(timing.expected_by)})."
            stuck.append(Line(bill.ref, "bill", bill.label, bill.tax, False, reason))
            continue
        reason = f"not on the {list_name}: potential reconciliation issue"
        stuck.append(Line(bill.ref, "bill", bill.label, bill.tax, True, reason))

    unmatched = [by_record[e.id] for e in result.unmatched_records]
    for record in unmatched:
        credit.append(
            Line(record.ref, "return_record", record.label, record.tax, False,
                 unknown_record_reason(record, as_of, deemed_on))
        )  # fmt: skip
    for record in records:
        if record.credit_note:
            credit.append(
                Line(record.ref, "return_record", record.label, record.tax, False,
                     "Credit and debit notes are not handled yet; ask your CA about this one.")
            )  # fmt: skip

    credit.sort(key=lambda x: (not x.included, x.ref))
    stuck.sort(key=lambda x: (not x.included, x.ref))
    matching_packs = (tolerances, windows)
    confirmed = Figure(tuple(credit), matching_packs)
    waiting = Figure(tuple(stuck), matching_packs)
    # what the credit would be if every stuck bill reached this month's GSTR-2B
    fixed = Figure(
        confirmed.lines
        + tuple(
            replace(x, reason="counted if the supplier adds it in time")
            for x in waiting.lines
            if x.included
        ),
        matching_packs,
    )
    return Month(
        period=period,
        as_of=as_of,
        basis=FINAL if final else ESTIMATE,
        tax_collected=collected,
        credit_confirmed=confirmed,
        stuck=waiting,
        to_pay=_cash(
            collected.heads, confirmed.heads, utilisation, tolerances, "confirmed credit"
        ),  # fmt: skip
        to_pay_if_fixed=_cash(
            collected.heads,
            fixed.heads,
            utilisation,
            tolerances,
            "credit if the stuck bills are fixed",
        ),  # fmt: skip
        credit_if_fixed=fixed,
        fix_by=day_after_period(
            period, windows.value["gstr1_due_date"]["monthly_day_of_following_month"]
        ),
        pay_by=day_after_period(period, windows.value["gstr3b_monthly_due_day_of_month"]["day"]),
    )
