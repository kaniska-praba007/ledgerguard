"""MISSING_FIELD (RQ-06): particulars Rules 46, 49 and 53(1A) require on every document of the type,
from `gst.invoice_required_fields`. Only clauses the pack marks as always applying are checked.
Conditional clauses (for example the recipient GSTIN, only if registered) need facts we do not
have yet, so they are listed under `not_evaluated` instead of guessed. A document type with no
entry in the pack (NOT_INVOICE) returns None: the rule does not apply."""

from app.db.enums import RuleStatus
from app.rules.base import RuleContext, RuleOutcome

PACK = "gst.invoice_required_fields"
RULE = "MISSING_FIELD"
APPLIES_ALWAYS = "ALWAYS"


def check_missing_fields(ctx: RuleContext) -> RuleOutcome | None:
    pack = ctx.pack(PACK)
    spec = pack.value["doc_types"].get(ctx.doc_type)
    if spec is None:
        return None
    missing: dict[str, list[str]] = {}
    not_evaluated = []
    for clause in spec["particulars"]:
        if clause["applies"] != APPLIES_ALWAYS:
            not_evaluated.append(clause["clause"])
            continue
        gone = [f for f in clause["fields"] if ctx.text(f) is None]
        if gone:
            missing[clause["clause"]] = gone
    names = sorted({f for fs in missing.values() for f in fs})
    return RuleOutcome(
        RULE,
        RuleStatus.FAIL if missing else RuleStatus.PASS,
        (f"Potential reconciliation issue: required particulars are missing ({', '.join(names)})."
         if missing else "All always-required particulars are present."),
        expected=f"Rule {spec['rule']} particulars present",
        actual="missing: " + ", ".join(names) if missing else "none missing",
        evidence_refs=ctx.evidence(
            rule=spec["rule"], missing_by_clause=missing, missing_fields=names,
            not_evaluated=not_evaluated,
        ),
        packs=[pack],
    )  # fmt: skip
