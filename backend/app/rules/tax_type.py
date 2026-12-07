"""TAX_TYPE (RQ-06): the tax heads charged must fit the supplier and recipient States.
Same State -> CGST + SGST; different States -> IGST. State codes come from the GSTIN prefix
(positions from `gst.gstin_format`, names from `gst.state_codes`).

Limits, stated plainly: the recipient State is taken from `recipient_gstin` (an unregistered
recipient gives UNCERTAIN, not a guess); `place_of_supply` rules, Union Territory heads (UTGST)
and special cases are not modelled. Intra-State results also need the CGST/SGST rate for the HSN in
`gst.tax_rates_demo`; where it is not confirmed the result is UNCERTAIN, never derived from IGST.
The packs are UNVERIFIED, so a FAIL is a flag for a
person to look at, not a conclusion."""

from decimal import Decimal

from app.db.enums import RuleStatus
from app.rules.base import RuleContext, RuleOutcome
from app.rules.gstin import FORMAT_PACK, STATES_PACK, state_code_of

RATES_PACK = "gst.tax_rates_demo"
RATE_NOT_CONFIRMED = "CGST/SGST rate not confirmed"

RULE = "TAX_TYPE"
HEADS = ["cgst_amount", "sgst_amount", "igst_amount"]
INTRA = "CGST+SGST"
INTER = "IGST"


def _charged(ctx: RuleContext) -> list[str]:
    zero = Decimal(0)
    return [h for h in HEADS if (ctx.money(h) or zero) > zero]


def _label(heads: list[str]) -> str:
    names = [h.split("_")[0].upper() for h in heads]
    return "+".join(names) if names else "NONE"


def check_tax_type(ctx: RuleContext) -> RuleOutcome:
    fmt, states = ctx.pack(FORMAT_PACK), ctx.pack(STATES_PACK)
    packs = [fmt, states]

    def uncertain(why: str, **ev) -> RuleOutcome:
        return RuleOutcome(
            RULE, RuleStatus.UNCERTAIN, f"Tax type not checked: {why}.",
            evidence_refs=ctx.evidence(**ev), packs=packs,
        )  # fmt: skip

    names = ["supplier_gstin", "recipient_gstin", *HEADS]
    low = ctx.low_confidence(names)
    if low:
        return uncertain("a field has low confidence", low_confidence_fields=low)
    supplier, recipient = ctx.text("supplier_gstin"), ctx.text("recipient_gstin")
    if supplier is None or recipient is None:
        return uncertain(
            "supplier or recipient GSTIN is missing", fields=["supplier_gstin", "recipient_gstin"]
        )
    if all(ctx.money(h) is None for h in HEADS):
        return uncertain("no CGST, SGST or IGST amount was extracted", fields=HEADS)
    s_state, r_state = state_code_of(supplier.upper(), fmt), state_code_of(recipient.upper(), fmt)
    known = {str(k) for k in states.value["states"]}
    unknown = [c for c in (s_state, r_state) if c not in known]
    if unknown:
        return uncertain("a GSTIN has a state code not in the state-code list", state_codes=unknown)

    same = s_state == r_state
    if same:
        # Intra-State: CGST+SGST rates must be confirmed in the rate pack for this date and HSN.
        # They are never derived from the IGST rate.
        rates = ctx.pack(RATES_PACK)
        packs.append(rates)
        entry = rates.value["hsn_rates"].get(ctx.text("hsn_code") or "")
        if (
            not entry
            or not entry.get("cgst_rate_percent")
            or not entry.get("sgst_utgst_rate_percent")
        ):
            return uncertain(
                RATE_NOT_CONFIRMED, hsn_code=ctx.text("hsn_code"), rate_pack_version=rates.version
            )
    expected = INTRA if same else INTER
    charged = _charged(ctx)
    actual = _label(charged)
    ok = actual == expected
    return RuleOutcome(
        RULE,
        RuleStatus.PASS if ok else RuleStatus.FAIL,
        ("Tax heads fit the supplier and recipient States." if ok else
         f"Potential reconciliation issue: {actual} charged where {expected} is expected "
         f"({'same State' if same else 'different States'})."),
        expected=expected, actual=actual,
        evidence_refs=ctx.evidence(
            supplier_state=s_state, recipient_state=r_state,
            supplier_state_name=states.value["states"].get(s_state),
            recipient_state_name=states.value["states"].get(r_state),
        ),
        packs=packs,
    )  # fmt: skip
