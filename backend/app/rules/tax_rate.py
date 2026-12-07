"""TAX_RATE (RQ-06): each tax head charged must equal taxable value x the rate in
`gst.tax_rates_demo` for the line's HSN code, in the version in force on the invoice date.

CGST and SGST are checked against their own columns and IGST against its own; one is never derived
from another. In pack v3 SGST is recorded as assumed equal to CGST; the result's evidence says so.
Where the pack has no confirmed rate for the HSN and head (an HSN outside the demo subset)
the result is UNCERTAIN "CGST/SGST rate not confirmed" (or "IGST rate not confirmed"), never a
guess. The comparison uses the `invoice_total_inr` tolerance
(DESIGN_CHOICE). Whether the right heads were charged for the States is TAX_TYPE, not this rule.
The rate pack is UNVERIFIED, so a FAIL is a flag for a person to look at, not a conclusion."""

from decimal import Decimal, InvalidOperation

from app.db.enums import RuleStatus
from app.rules.base import TOLERANCES, RuleContext, RuleOutcome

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


def check_tax_rate(ctx: RuleContext) -> RuleOutcome:
    tol, rates = ctx.pack(TOLERANCES), ctx.pack(RATES_PACK)
    packs = [rates, tol]
    amount_fields = [f for f, _ in HEADS.values()]
    hsn = ctx.text("hsn_code")

    def uncertain(msg: str, **ev) -> RuleOutcome:
        return RuleOutcome(
            RULE, RuleStatus.UNCERTAIN, msg,
            evidence_refs=ctx.evidence(rate_pack_version=rates.version, **ev), packs=packs,
        )  # fmt: skip

    low = ctx.low_confidence(["taxable_value", "hsn_code", *amount_fields])
    if low:
        return uncertain(
            "Tax rate not checked: a field has low confidence.", low_confidence_fields=low
        )
    taxable = ctx.money("taxable_value")
    if taxable is None or hsn is None:
        return uncertain(
            "Tax rate not checked: taxable value or HSN code is missing.",
            fields=["taxable_value", "hsn_code"],
        )
    charged = {
        h: amt for h, (f, _) in HEADS.items() if (amt := ctx.money(f)) is not None and amt > 0
    }
    if not charged:
        return uncertain(
            "Tax rate not checked: no CGST, SGST or IGST amount was charged or extracted.",
            fields=amount_fields,
        )

    entry = rates.value["hsn_rates"].get(hsn)
    limit = Decimal(tol.value["invoice_total_inr"])
    lacking = [h for h in charged if _rate(entry, HEADS[h][1]) is None]
    if lacking:
        msg = IGST_RATE_NOT_CONFIRMED if lacking == ["IGST"] else RATE_NOT_CONFIRMED
        return uncertain(msg, hsn_code=hsn, heads=lacking)

    expected = {h: taxable * _rate(entry, HEADS[h][1]) / PERCENT for h in charged}
    off = [h for h in charged if abs(charged[h] - expected[h]) > limit]
    ok = not off
    sgst_note = {}
    if "SGST" in charged and (entry or {}).get("sgst_note"):
        sgst_note["sgst_rate_note"] = entry["sgst_note"]
    return RuleOutcome(
        RULE,
        RuleStatus.PASS if ok else RuleStatus.FAIL,
        ("Tax charged matches the rate in the rate pack." if ok else
         f"Potential reconciliation issue: {'+'.join(off)} differs from the pack rate."),
        expected="; ".join(f"{h} {_plain(expected[h])}" for h in charged),
        actual="; ".join(f"{h} {_plain(charged[h])}" for h in charged),
        evidence_refs=ctx.evidence(
            hsn_code=hsn, taxable_value=_plain(taxable), rate_pack_version=rates.version,
            tolerance=_plain(limit), heads_off=off,
            **sgst_note,
            rate_percent={h: str(_rate(entry, HEADS[h][1])) for h in charged},
        ),
        packs=packs,
    )  # fmt: skip
