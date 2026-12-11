"""What the rules said about an uploaded bill, in plain words. The rules decide; this only
reads their results."""

from dataclasses import dataclass

from sqlmodel import Session, select

from app.agents.month_steps import inr
from app.channels.texts import say
from app.dates import day_text
from app.db.enums import RuleStatus
from app.db.models import Document, Extraction, RuleResult
from app.rules.base import money_of
from app.rules.names import rule_name
from app.rules.tax_rate import AMOUNT_DIFFERS

# rule id -> the check a person would name
CHECKS = {
    "GSTIN_FORMAT": "gstin",
    "GSTIN_CHECKSUM": "gstin",
    "ARITHMETIC_TOTAL": "arithmetic",
    "ARITHMETIC_LINE": "arithmetic",
    "TAX_TYPE": "tax_type",
    "TAX_RATE": "rate",
    "DUPLICATE": "duplicate",
    "MISSING_FIELD": "missing",
}


@dataclass(frozen=True)
class Checked:
    count: int
    failed: dict[str, str]  # problem -> the rule that decided it
    unchecked: list[str]  # checks that could not be made

    @property
    def passed(self) -> int:
        return self.count - len(self.unchecked) - len({_check_of(p) for p in self.failed})


def _check_of(problem: str) -> str:
    return "rate" if problem == "amount" else problem


def checks_of(session: Session, extraction_id: int) -> Checked:
    stmt = select(RuleResult).where(RuleResult.extraction_id == extraction_id)
    rows = session.exec(stmt.order_by(RuleResult.id)).all()
    latest = max((r.evaluated_at for r in rows), default=None)
    rows = [r for r in rows if r.evaluated_at == latest and r.rule_id in CHECKS]
    failed: dict[str, str] = {}
    uncertain: list[str] = []
    for r in rows:
        check = CHECKS[r.rule_id]
        if r.status == RuleStatus.FAIL:
            problem = "amount" if check == "rate" and _only_amounts(r.evidence_refs) else check
            failed.setdefault(problem, rule_name(r.pack_id, r.pack_version))
        elif r.status == RuleStatus.UNCERTAIN:
            uncertain.append(check)
    wrong = {_check_of(p) for p in failed}
    unchecked = [c for c in dict.fromkeys(uncertain) if c not in wrong]
    return Checked(len({CHECKS[r.rule_id] for r in rows}), failed, unchecked)


def _only_amounts(evidence: dict) -> bool:
    """The rate is the listed one, but the tax worked out from it is not what was charged."""
    lines = evidence.get("lines") or [evidence]
    kinds = {f["kind"] for line in lines for f in line.get("failures") or []}
    return kinds == {AMOUNT_DIFFERS}


def _value(ex: Extraction, name: str) -> str:
    return str((ex.fields.get(name) or {}).get("value") or "")


def _summary(ex: Extraction, lang: str) -> str:
    total = money_of(ex.fields.get("total_value"))
    taxes = [money_of(ex.fields.get(f"{h}_amount")) for h in ("cgst", "sgst", "igst")]
    tax = sum(t for t in taxes if t is not None) if any(t is not None for t in taxes) else None
    try:
        day = day_text(_value(ex, "invoice_date"))
    except ValueError:
        day = "?"
    return say(
        lang,
        "bill_summary",
        number=_value(ex, "invoice_number") or "?",
        supplier=_value(ex, "supplier_name") or "?",
        date=day,
        total=inr(total) if total is not None else "?",
        tax=inr(tax) if tax is not None else "?",
    )


def _findings(checked: Checked, lang: str) -> list[str]:
    lines = []
    if checked.failed:
        lines.append(say(lang, "problems"))
        lines += [f"• {say(lang, f'problem_{p}')}" for p in checked.failed]
    if checked.unchecked:
        what = ", ".join(say(lang, f"check_{c}") for c in checked.unchecked)
        lines.append(say(lang, "unchecked", what=what))
    return lines


def result_text(session: Session, ex: Extraction, lang: str) -> str:
    """The reply after reading a bill: what it says, and how the checks went."""
    checked = checks_of(session, ex.id)
    lines = [_summary(ex, lang), ""]
    if not checked.failed and not checked.unchecked:
        lines.append(say(lang, "all_passed", count=checked.count))
    else:
        if not checked.failed:
            lines.append(say(lang, "some_passed", passed=checked.passed, count=checked.count))
        lines += _findings(checked, lang)
    if checked.failed and (number := _value(ex, "invoice_number")):
        lines.append(say(lang, "see_why", number=number))
    return "\n".join(lines)


def latest_extraction(session: Session, document_id: int) -> Extraction | None:
    stmt = select(Extraction).where(Extraction.document_id == document_id)
    return session.exec(stmt.order_by(Extraction.version.desc())).first()


def why_text(session: Session, client_id: int, number: str, lang: str) -> str | None:
    """/why for a bill whose checks failed but which no agent step is about yet. The newest
    upload with that number; None if it has nothing wrong."""
    stmt = select(Document.id).where(Document.client_id == client_id)
    for document_id in session.exec(stmt.order_by(Document.id.desc())):
        ex = latest_extraction(session, document_id)
        if ex is None or _value(ex, "invoice_number").casefold() != number.casefold():
            continue
        checked = checks_of(session, ex.id)
        if not checked.failed:
            return None
        lines = [_summary(ex, lang), ""]
        for problem, rule in checked.failed.items():
            lines += [f"• {say(lang, f'problem_{problem}')}", say(lang, "rule", rule=rule)]
        return "\n".join(lines)
    return None
