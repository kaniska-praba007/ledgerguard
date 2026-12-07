"""DUPLICATE (RQ-06): the same supplier GSTIN and invoice number, dated within
`match_date_window_days` (`gst.tolerances`, DESIGN_CHOICE) of another document of the same client.

Pure: the caller (the rule service) passes the client's other extractions as plain mappings with
`document_id`, `supplier_gstin`, `invoice_number`, `invoice_date`. Invoice numbers are normalised by
upper-casing and removing whitespace only; hyphens and slashes are significant because Rule 46(b)
allows them inside a number. Byte-identical re-uploads never reach this rule (SHA-256, K6); this
catches the same bill photographed or sent twice (NS-09 covers look-alike images separately)."""

from collections.abc import Iterable, Mapping
from datetime import date
from typing import Any

from app.db.enums import RuleStatus
from app.rules.base import TOLERANCES, RuleContext, RuleOutcome

RULE = "DUPLICATE"
KEY_FIELDS = ["supplier_gstin", "invoice_number", "invoice_date"]


def normalise_invoice_number(number: str) -> str:
    return "".join(number.split()).upper()


def _day(value: Any) -> date | None:
    try:
        return date.fromisoformat(str(value))
    except ValueError:
        return None


def check_duplicate(ctx: RuleContext, others: Iterable[Mapping[str, Any]]) -> RuleOutcome:
    tol = ctx.pack(TOLERANCES)
    low = ctx.low_confidence(KEY_FIELDS)
    if low:
        return RuleOutcome(
            RULE, RuleStatus.UNCERTAIN, "Duplicate check skipped: a key field has low confidence.",
            evidence_refs=ctx.evidence(low_confidence_fields=low), packs=[tol],
        )  # fmt: skip
    gstin, number, day = ctx.text("supplier_gstin"), ctx.text("invoice_number"), ctx.valid_date
    missing = [n for n, v in zip(KEY_FIELDS, (gstin, number, day), strict=True) if v is None]
    if missing:
        return RuleOutcome(
            RULE, RuleStatus.UNCERTAIN, "Duplicate check skipped: a key field is missing.",
            evidence_refs=ctx.evidence(fields=missing), packs=[tol],
        )  # fmt: skip

    window = int(tol.value["match_date_window_days"])
    key = (gstin.upper(), normalise_invoice_number(number))
    matches = []
    for o in others:
        o_gstin, o_number, o_day = (
            o.get("supplier_gstin"),
            o.get("invoice_number"),
            _day(o.get("invoice_date")),
        )
        if not o_gstin or not o_number or o_day is None:
            continue
        if (str(o_gstin).upper(), normalise_invoice_number(str(o_number))) != key:
            continue
        if abs((o_day - day).days) <= window:
            matches.append(o["document_id"])
    listed = ", ".join(str(m) for m in sorted(matches))
    return RuleOutcome(
        RULE,
        RuleStatus.FAIL if matches else RuleStatus.PASS,
        ("Potential reconciliation issue: this supplier invoice number already appears on "
         "another document for this client." if matches else
         "No other document has this supplier and invoice number."),
        expected="no other document with the same supplier, invoice number and date",
        actual=f"duplicate of document {listed}" if matches else "none",
        evidence_refs=ctx.evidence(duplicate_document_ids=sorted(matches), date_window_days=window),
        packs=[tol],
    )  # fmt: skip
