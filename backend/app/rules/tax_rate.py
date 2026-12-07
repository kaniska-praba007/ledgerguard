"""TAX_RATE (RQ-06): each tax head charged must equal taxable value x the rate in
`gst.tax_rates_demo` for the line's HSN code, in the version in force on the invoice date.

Per line (contract, PR-3a): when the extraction has `line_items`, every line is checked against the
rate for ITS OWN HSN code, using its own taxable value and tax amounts and its own confidences.
The result is PASS when every line passes, FAIL when any line fails (the failing lines are listed,
and any unconfirmed lines are listed too), and UNCERTAIN when no line fails but some cannot be
confirmed (listed). A bill without `line_items` is checked as one line from the flat fields.

CGST and SGST are checked against their own columns and IGST against its own; one is never derived
from another. In pack v3 SGST is recorded as assumed equal to CGST; the result's evidence says so.
Where the pack has no confirmed rate for the HSN and head (an HSN outside the demo subset)
the result is UNCERTAIN "CGST/SGST rate not confirmed" (or "IGST rate not confirmed"), never a
guess. The comparison uses the `invoice_total_inr` tolerance
(DESIGN_CHOICE). Whether the right heads were charged for the States is TAX_TYPE, not this rule.
The rate pack is UNVERIFIED, so a FAIL is a flag for a person to look at, not a conclusion."""

from collections.abc import Mapping
from dataclasses import dataclass, field
from decimal import Decimal, InvalidOperation
from typing import Any

from app.db.enums import RuleStatus
from app.rules.base import TOLERANCES, RuleContext, RuleOutcome, money_of, text_of
from app.rules.packs import Pack

PERCENT = Decimal("1E2")  # unit conversion, not a regulatory value
RULE = "TAX_RATE"
RATES_PACK = "gst.tax_rates_demo"
RATE_NOT_CONFIRMED = "CGST/SGST rate not confirmed"
IGST_RATE_NOT_CONFIRMED = "IGST rate not confirmed"

# head -> (amount field, rate key in the pack)
HEADS = {
    "CGST": ("cgst_amount", "cgst_rate_percent"),
    "SGST": ("sgst_amount", "sgst_utgst_rate_percent"),
    "IGST": ("igst_amount", "igst_rate_percent"),
}


def _plain(d: Decimal) -> str:
    return format(d, "f")


def _rate(entry: dict | None, key: str) -> Decimal | None:
    raw = (entry or {}).get(key)
    if raw in (None, ""):
        return None
    try:
        d = Decimal(str(raw))
    except InvalidOperation:
        return None
    return d if d.is_finite() else None


LINE_FIELDS = ["hsn_code", "taxable_value", *(f for f, _ in HEADS.values())]


@dataclass
class LineResult:
    status: RuleStatus
    reason: str  # a message fragment, not a sentence
    evidence: dict[str, Any] = field(default_factory=dict)
    expected: str | None = None
    actual: str | None = None


def _line_check(
    ctx: RuleContext, entries: Mapping[str, Any], rates: Pack, limit: Decimal
) -> LineResult:
    """One line (or the flat bill) against the pack."""
    hsn = text_of(entries.get("hsn_code"))
    low = ctx.low_confidence_in(entries, LINE_FIELDS)
    if low:
        return LineResult(
            RuleStatus.UNCERTAIN, "a field has low confidence", {"low_confidence_fields": low}
        )
    taxable = money_of(entries.get("taxable_value"))
    if taxable is None or hsn is None:
        return LineResult(
            RuleStatus.UNCERTAIN,
            "taxable value or HSN code is missing",
            {"fields": ["taxable_value", "hsn_code"]},
        )
    charged = {
        h: amt
        for h, (f, _) in HEADS.items()
        if (amt := money_of(entries.get(f))) is not None and amt > 0
    }
    if not charged:
        return LineResult(
            RuleStatus.UNCERTAIN,
            "no CGST, SGST or IGST amount was charged or extracted",
            {"fields": [f for f, _ in HEADS.values()]},
        )

    entry = rates.value["hsn_rates"].get(hsn)
    lacking = [h for h in charged if _rate(entry, HEADS[h][1]) is None]
    if lacking:
        msg = IGST_RATE_NOT_CONFIRMED if lacking == ["IGST"] else RATE_NOT_CONFIRMED
        return LineResult(RuleStatus.UNCERTAIN, msg, {"hsn_code": hsn, "heads": lacking})

    expected = {h: taxable * _rate(entry, HEADS[h][1]) / PERCENT for h in charged}
    off = [h for h in charged if abs(charged[h] - expected[h]) > limit]
    ev: dict[str, Any] = {
        "hsn_code": hsn,
        "taxable_value": _plain(taxable),
        "heads_off": off,
        "rate_percent": {h: str(_rate(entry, HEADS[h][1])) for h in charged},
    }
    if "SGST" in charged and (entry or {}).get("sgst_note"):
        ev["sgst_rate_note"] = entry["sgst_note"]
    return LineResult(
        RuleStatus.FAIL if off else RuleStatus.PASS,
        "differs from the pack rate" if off else "matches the pack rate",
        ev,
        "; ".join(f"{h} {_plain(expected[h])}" for h in charged),
        "; ".join(f"{h} {_plain(charged[h])}" for h in charged),
    )


def check_tax_rate(ctx: RuleContext) -> RuleOutcome:
    tol, rates = ctx.pack(TOLERANCES), ctx.pack(RATES_PACK)
    packs = [rates, tol]
    limit = Decimal(tol.value["invoice_total_inr"])
    lines = ctx.line_items()
    if lines is not None:
        return _check_lines(ctx, lines, rates, limit, packs)

    res = _line_check(ctx, ctx.fields, rates, limit)
    if res.status == RuleStatus.UNCERTAIN:
        msg = res.reason
        if not msg.endswith("not confirmed"):
            msg = f"Tax rate not checked: {msg}."
        evidence = ctx.evidence(rate_pack_version=rates.version, **res.evidence)
        return RuleOutcome(RULE, res.status, msg, evidence_refs=evidence, packs=packs)
    ok = res.status == RuleStatus.PASS
    off = "+".join(res.evidence["heads_off"])
    evidence = ctx.evidence(
        rate_pack_version=rates.version, tolerance=_plain(limit), **res.evidence
    )
    return RuleOutcome(
        RULE,
        res.status,
        "Tax charged matches the rate in the rate pack."
        if ok
        else f"Potential reconciliation issue: {off} differs from the pack rate.",
        expected=res.expected,
        actual=res.actual,
        evidence_refs=evidence,
        packs=packs,
    )


def _check_lines(
    ctx: RuleContext, lines: list[Mapping[str, Any]], rates: Pack, limit: Decimal, packs: list[Pack]
) -> RuleOutcome:
    results = [_line_check(ctx, ln, rates, limit) for ln in lines]
    numbered = list(enumerate(results, start=1))
    failing = [i for i, r in numbered if r.status == RuleStatus.FAIL]
    unconfirmed = [i for i, r in numbered if r.status == RuleStatus.UNCERTAIN]
    per_line = []
    for i, r in numbered:
        row: dict[str, Any] = {"line": i, "status": r.status.value, **r.evidence}
        if r.status == RuleStatus.UNCERTAIN:
            row["reason"] = r.reason
        per_line.append(row)
    evidence = ctx.evidence(
        rate_pack_version=rates.version,
        tolerance=_plain(limit),
        lines=per_line,
        failing_lines=failing,
        unconfirmed_lines=unconfirmed,
    )

    def label(i: int) -> str:
        hsn = results[i - 1].evidence.get("hsn_code")
        return f"line {i}" + (f" (HSN {hsn})" if hsn else "")

    def names(idx: list[int]) -> str:
        return ", ".join(label(i) for i in idx)

    if failing:
        what = "; ".join(
            f"{label(i)} {'+'.join(results[i - 1].evidence['heads_off'])}" for i in failing
        )
        msg = f"Potential reconciliation issue: {what} differs from the pack rate."
        if unconfirmed:
            msg += f" Not confirmed: {names(unconfirmed)}."
        status = RuleStatus.FAIL
    elif unconfirmed:
        why = "; ".join(f"{label(i)}: {results[i - 1].reason}" for i in unconfirmed)
        msg = f"Tax rate not confirmed for {names(unconfirmed)} ({why})."
        status = RuleStatus.UNCERTAIN
    else:
        msg = f"Tax charged matches the rate in the rate pack on all {len(lines)} lines."
        status = RuleStatus.PASS
    expected = " | ".join(f"line {i}: {r.expected}" for i, r in numbered if r.expected)
    actual = " | ".join(f"line {i}: {r.actual}" for i, r in numbered if r.actual)
    return RuleOutcome(
        RULE,
        status,
        msg,
        expected=expected or None,
        actual=actual or None,
        evidence_refs=evidence,
        packs=packs,
    )
