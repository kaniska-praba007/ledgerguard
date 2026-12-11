"""What a step about one bill was about: the rule that decided it, and what happened, what it
means in money and what happens next. Every name, amount and date comes from the records; the
wording is in `why_texts.yaml`.
"""

import re
from dataclasses import dataclass
from datetime import date
from decimal import Decimal
from functools import cache
from pathlib import Path
from typing import Any

import yaml
from sqlmodel import Session, select

from app.agents.month_steps import TIMING_PACK, inr
from app.dates import day_text
from app.db.enums import AuditEventType
from app.db.models import (
    AuditEvent,
    Client,
    Document,
    Extraction,
    ImportBatch,
    Passport,
    PassportDocument,
    ReturnRecord,
    Supplier,
)
from app.rules.base import TOLERANCES, money_of
from app.rules.names import rule_name
from app.rules.packs import PackRegistry
from app.rules.timing import day_after_period, first_day, next_period
from app.runtime.port import DraftFacts

CLAUSES = ("happened", "money", "next")
AFTER_CUTOFF = ("CUTOFF_CHECK", "GOV_LIST", "DEPOSIT")


@dataclass(frozen=True)
class Story:
    kind: str
    rule: str  # "gst.timing_windows v2"
    about: str  # the evidence id it is about
    values: dict[str, str]  # the three clauses, filled
    facts: DraftFacts


@cache
def _texts() -> dict:
    return yaml.safe_load((Path(__file__).parent / "why_texts.yaml").read_text("utf-8"))


def document_id(session: Session, client_id: int, ref: str) -> int | None:
    """The bill behind an evidence id, "bill:..." or "case:..."."""
    kind, _, name = ref.partition(":")
    if kind == "bill":
        stmt = select(Document.id).where(
            Document.client_id == client_id, Document.external_ref == name
        )
        found = session.exec(stmt).first()
        if found is None and name.startswith("doc-"):
            return int(name[4:])
        return found
    if kind == "case":
        stmt = (
            select(PassportDocument.document_id)
            .join(Passport, Passport.id == PassportDocument.passport_id)
            .where(
                Passport.client_id == client_id,
                (Passport.external_ref == name) | (Passport.ref == name),
            )
        )
        return session.exec(stmt).first()
    return None


def extraction_of(session: Session, doc_id: int) -> Extraction | None:
    stmt = select(Extraction).where(Extraction.document_id == doc_id)
    return session.exec(stmt.order_by(Extraction.version.desc())).first()


def _printed(ex: Extraction, name: str) -> str:
    return str((ex.fields.get(name) or {}).get("value") or "")


def _supplier(session: Session, client_id: int, gstin: str, printed: str) -> str:
    stmt = select(Supplier).where(Supplier.client_id == client_id, Supplier.gstin == gstin)
    found = session.exec(stmt).first()
    return found.name if found else printed or gstin


def _version(packs: PackRegistry, pack: str, versions: dict, on: date) -> str:
    version = versions.get(pack)
    if version is None:
        version = packs.resolve(pack, on, evaluated_on=packs.settings_date()).version
    return rule_name(pack, version)


def _build(kind: str, lang: str, rule: str, about: str, facts: DraftFacts, **fill: str) -> Story:
    clauses = _texts()[lang][kind]
    values = {name: clauses[name].format(**fill) for name in CLAUSES}
    return Story(kind, rule, about, values, facts)


def story_of(
    session: Session,
    client: Client,
    event: AuditEvent,
    card: dict[str, Any],
    proposal: dict[str, Any] | None,
    lang: str,
    packs: PackRegistry,
) -> Story | None:
    """None: not a step about one bill's problem (or one a learned rule decided)."""
    versions = card["inputs"]["rule_pack_versions"]
    if any(k.startswith("learned:") for k in versions):
        return None
    evidence = card["inputs"]["evidence_ids"]
    about = next((r for r in evidence if r.startswith(("bill:", "case:"))), None)
    if about is None:
        return None
    passport = None
    if card.get("passport_id"):
        passport = session.get(Passport, card["passport_id"])
    elif about.startswith("case:"):
        name = about.partition(":")[2]
        stmt = select(Passport).where(
            Passport.client_id == client.id,
            (Passport.external_ref == name) | (Passport.ref == name),
        )
        passport = session.exec(stmt).first()
    subject = (passport.subject_ref or "") if passport else ""
    today = packs.settings_date()

    if subject.startswith("2b:record:"):
        _, _, gstin, number_key, day = subject.split(":", 4)
        stmt = (
            select(ReturnRecord)
            .join(ImportBatch)
            .where(ImportBatch.client_id == client.id, ReturnRecord.supplier_gstin == gstin)
            .where(ReturnRecord.invoice_no_normalised == number_key)
        )
        record = next((r for r in session.exec(stmt) if r.invoice_date.isoformat() == day), None)
        if record is None:
            return None
        who = record.trade_name or gstin
        tax = record.igst + record.cgst + record.sgst
        return _build(
            "unknown",
            lang,
            _version(packs, TOLERANCES, versions, today),
            about,
            DraftFacts(money=(str(tax),), names=(who,)),
            supplier=who,
            tax=inr(tax),
        )

    doc_id = document_id(session, client.id, about)
    ex = extraction_of(session, doc_id) if doc_id else None
    if ex is None:
        return None
    number = _printed(ex, "invoice_number")
    supplier = _supplier(
        session, client.id, _printed(ex, "supplier_gstin"), _printed(ex, "supplier_name")
    )
    tax = money_of(ex.fields.get("igst_amount")) or sum(
        (money_of(ex.fields.get(f"{h}_amount")) or Decimal(0) for h in ("cgst", "sgst")),
        Decimal(0),
    )
    fill = {"number": number, "supplier": supplier, "tax": inr(tax)}
    money, bills, names = (str(tax),), (number,), (supplier,)
    facts = DraftFacts(money=money, bill_numbers=bills, names=names)

    if subject.startswith("rate:bill:"):
        stmt = select(AuditEvent).where(
            AuditEvent.chain_id == passport.ref,
            AuditEvent.event_type == AuditEventType.CASE_OPENED,
        )
        opened = session.exec(stmt).one().payload
        line = opened["lines"][0]
        printed = str(sum(Decimal(v) for v in line["printed_rate_percent"].values()))
        listed = str(sum(Decimal(v) for v in line["rate_percent"].values()))
        pack = next(r for r in opened["pack_refs"] if r["id"].startswith("gst.tax_rates"))
        facts = DraftFacts(
            money=money,
            bill_numbers=bills,
            names=names,
            numbers=(line["hsn_code"], printed, listed),
        )
        rule = rule_name(pack["id"], pack["version"])
        fill |= {"hsn": line["hsn_code"], "printed": printed, "listed": listed}
        return _build("rate", lang, rule, about, facts, **fill)

    if subject.startswith("gstin:bill:"):
        rule = _version(packs, "gst.gstin_format", versions, today)
        return _build("gstin", lang, rule, about, facts, **fill)

    if subject.startswith("2b:bill:"):
        windows = packs.resolve(TIMING_PACK, first_day(passport.period), evaluated_on=today).value
        due = windows["gstr1_due_date"]["monthly_day_of_following_month"]
        listed_on = windows["gstr2b_generation"]["day_of_following_month"]
        following = next_period(passport.period)
        days = {
            "cutoff": day_after_period(passport.period, due),
            "list_day": day_after_period(passport.period, listed_on),
            "next_cutoff": day_after_period(following, due),
            "next_list_day": day_after_period(following, listed_on),
        }
        run_kind = event.payload["run_kind"].upper()
        stamp = re.search(r"-(\d{8})", card["decision_id"])
        late = stamp is not None and stamp.group(1) > f"{days['cutoff']:%Y%m%d}"
        if run_kind == "CLOSURE_CHECK":
            kind = "verified"
        elif run_kind in AFTER_CUTOFF or late:
            kind = "missed"
        else:
            kind = "missing"
        facts = DraftFacts(
            money=money,
            bill_numbers=bills,
            names=names,
            dates=tuple(d.isoformat() for d in days.values()),
        )
        fill |= {name: day_text(d) for name, d in days.items()}
        rule = _version(packs, TIMING_PACK, versions, first_day(passport.period))
        return _build(kind, lang, rule, about, facts, **fill)

    question = (proposal or {}).get("question") or {}
    if question.get("field") == "use":
        rule = _version(packs, "ops.ca_routing", versions, today)
        return _build("use", lang, rule, about, facts, **fill)
    if event.payload["prompt_id"].startswith("p-candidate-match"):
        rule = _version(packs, TOLERANCES, versions, today)
        return _build("match", lang, rule, about, facts, **fill)
    return None
