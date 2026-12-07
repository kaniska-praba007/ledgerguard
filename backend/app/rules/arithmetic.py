"""ARITHMETIC_LINE and ARITHMETIC_TOTAL (NS-13). Tolerances come from `gst.tolerances`
(DESIGN_CHOICE, resolved by evaluation date). Amounts are `Decimal`, stored as plain strings.

A figure the extractor was unsure about (below `field_confidence_min`, or flagged uncertain) never
produces PASS or FAIL: the rule returns UNCERTAIN and lists the field in `evidence_refs`."""

from decimal import Decimal

from app.db.enums import RuleStatus
from app.rules.base import TOLERANCES, RuleContext, RuleOutcome, money_of

LINE_RULE = "ARITHMETIC_LINE"
AMOUNT = "taxable_value"  # a line's amount; `amount` is read as a fallback
TOTAL_RULE = "ARITHMETIC_TOTAL"
TOTAL_FIELDS = ["taxable_value", "tax_amount", "total_value"]


def _plain(d: Decimal) -> str:
    return format(d, "f")


def _uncertain(rule_id, ctx, tol, why, **ev) -> RuleOutcome:
    return RuleOutcome(
        rule_id, RuleStatus.UNCERTAIN, f"Arithmetic not checked: {why}.",
        evidence_refs=ctx.evidence(**ev), packs=[tol],
    )  # fmt: skip


def check_total(ctx: RuleContext) -> RuleOutcome:
    tol = ctx.pack(TOLERANCES)
    low = ctx.low_confidence(TOTAL_FIELDS)
    if low:
        return _uncertain(
            TOTAL_RULE, ctx, tol, "a figure has low confidence", low_confidence_fields=low
        )
    taxable, tax, total = (ctx.money(n) for n in TOTAL_FIELDS)
    missing = [n for n, v in zip(TOTAL_FIELDS, (taxable, tax, total), strict=True) if v is None]
    if missing:
        return _uncertain(
            TOTAL_RULE, ctx, tol, "a figure is missing or not a number", fields=missing
        )
    expected = taxable + tax
    limit = Decimal(tol.value["invoice_total_inr"])
    diff = abs(expected - total)
    ok = diff <= limit
    return RuleOutcome(
        TOTAL_RULE,
        RuleStatus.PASS if ok else RuleStatus.FAIL,
        ("Taxable value plus tax equals the invoice total." if ok else
         "Potential reconciliation issue: taxable value plus tax does not equal the total."),
        expected=_plain(expected), actual=_plain(total),
        evidence_refs=ctx.evidence(
            fields=TOTAL_FIELDS, difference=_plain(diff), tolerance=_plain(limit)
        ),
        packs=[tol],
    )  # fmt: skip


def check_lines(ctx: RuleContext) -> list[RuleOutcome]:
    """One outcome per line item: quantity x unit price against the line amount."""
    lines = ctx.line_items()
    if lines is None:
        return []
    tol = ctx.pack(TOLERANCES)
    limit = Decimal(tol.value["line_amount_inr"])
    out = []
    for i, line in enumerate(lines, start=1):
        ref = {"line": i}
        low = ctx.low_confidence_in(line, ["quantity", "unit_price", AMOUNT, "amount"])
        if low:
            out.append(
                _uncertain(
                    LINE_RULE,
                    ctx,
                    tol,
                    f"line {i} has low confidence",
                    low_confidence_fields=low,
                    **ref,
                )
            )
            continue
        qty, price = money_of(line.get("quantity")), money_of(line.get("unit_price"))
        amount = money_of(line.get(AMOUNT))
        if amount is None:
            amount = money_of(line.get("amount"))  # older shape
        if qty is None or price is None or amount is None:
            out.append(
                _uncertain(
                    LINE_RULE, ctx, tol, f"line {i} is missing a figure or has a non-number", **ref
                )
            )
            continue
        expected = qty * price
        diff = abs(expected - amount)
        ok = diff <= limit
        out.append(
            RuleOutcome(
                LINE_RULE,
                RuleStatus.PASS if ok else RuleStatus.FAIL,
                (f"Line {i}: quantity times unit price matches the line amount." if ok else
                 f"Potential reconciliation issue: line {i} quantity times unit price "
                 "does not match the line amount."),
                expected=_plain(expected), actual=_plain(amount),
                evidence_refs=ctx.evidence(difference=_plain(diff), tolerance=_plain(limit), **ref),
                packs=[tol],
            )
        )  # fmt: skip
    return out
