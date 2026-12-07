"""MISSING_FIELD (RQ-06): particulars Rules 46, 49 and 53(1A) require on every document of the type,
from `gst.invoice_required_fields`. Only clauses the pack marks as always applying are checked.
Conditional clauses (for example the recipient GSTIN, only if registered) need facts we do not
have yet, so they are listed under `not_evaluated` instead of guessed. A document type with no
entry in the pack (NOT_INVOICE) returns None: the rule does not apply.

When the bill has `line_items`, per-item particulars are read from the lines: `hsn_code` and
`description` must be on every line, and so must a tax rate. The flat `tax_rate` covers the lines
only when no line prints a rate of its own (one rate printed for the whole invoice). The lines
that lack a particular are named."""

from collections.abc import Mapping
from decimal import Decimal
from typing import Any

from app.db.enums import RuleStatus
from app.rules.base import RuleContext, RuleOutcome, money_of, text_of

PACK = "gst.invoice_required_fields"
RULE = "MISSING_FIELD"
APPLIES_ALWAYS = "ALWAYS"
PER_LINE_FIELDS = ("hsn_code", "description")
RATE_FIELD = "tax_rate"
HEADS = ("cgst", "sgst", "igst")


def _line_has_rate(line: Mapping[str, Any]) -> bool:
    """Every head charged on the line has a rate. With no head charged on the line (tax shown
    only in total), some rate is printed, or all three are an explicit 0 (confidently none)."""
    zero = Decimal(0)
    rates = {h: money_of(line.get(f"{h}_rate")) for h in HEADS}
    charged = [h for h in HEADS if (money_of(line.get(f"{h}_amount")) or zero) > zero]
    if charged:
        return all((rates[h] or zero) > zero for h in charged)
    return any((r or zero) > zero for r in rates.values()) or all(
        r is not None for r in rates.values()
    )


def _lines_lacking(ctx: RuleContext, name: str) -> list[int] | None:
    """Line numbers lacking `name`; None when the field is not a per-line one here."""
    lines = ctx.line_items()
    if lines is None:
        return None
    if name in PER_LINE_FIELDS:
        return [i for i, ln in enumerate(lines, start=1) if text_of(ln.get(name)) is None]
    if name != RATE_FIELD:
        return None
    no_line_rate = not any(
        (money_of(ln.get(f"{h}_rate")) or Decimal(0)) > 0 for ln in lines for h in HEADS
    )
    if no_line_rate and ctx.text(RATE_FIELD) is not None:
        return []
    return [i for i, ln in enumerate(lines, start=1) if not _line_has_rate(ln)]


def _label(name: str, lines: list[int]) -> str:
    if not lines:
        return name
    word = "line" if len(lines) == 1 else "lines"
    return f"{name} ({word} {', '.join(str(i) for i in lines)})"


def check_missing_fields(ctx: RuleContext) -> RuleOutcome | None:
    pack = ctx.pack(PACK)
    spec = pack.value["doc_types"].get(ctx.doc_type)
    if spec is None:
        return None
    missing: dict[str, list[str]] = {}
    missing_lines: dict[str, list[int]] = {}
    not_evaluated = []
    for clause in spec["particulars"]:
        if clause["applies"] != APPLIES_ALWAYS:
            not_evaluated.append(clause["clause"])
            continue
        gone = []
        for name in clause["fields"]:
            lacking = _lines_lacking(ctx, name)
            if lacking is None:
                if ctx.text(name) is None:
                    gone.append(name)
            elif lacking:
                gone.append(name)
                missing_lines[name] = lacking
        if gone:
            missing[clause["clause"]] = gone
    names = sorted({f for fs in missing.values() for f in fs})
    shown = ", ".join(_label(n, missing_lines.get(n, [])) for n in names)
    return RuleOutcome(
        RULE,
        RuleStatus.FAIL if missing else RuleStatus.PASS,
        (f"Potential reconciliation issue: required particulars are missing: {shown}."
         if missing else "All always-required particulars are present."),
        expected=f"Rule {spec['rule']} particulars present",
        actual=f"missing: {shown}" if missing else "none missing",
        evidence_refs=ctx.evidence(
            rule=spec["rule"], missing_by_clause=missing, missing_fields=names,
            missing_lines=missing_lines, not_evaluated=not_evaluated,
        ),
        packs=[pack],
    )  # fmt: skip
