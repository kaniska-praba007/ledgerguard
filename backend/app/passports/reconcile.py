"""Reconcile one tax period: match the bills against the government records received by `as_of`,
write the matches, and open a passport for each thing a person needs to look at.

| Passport        | Opened when                                        | `subject_ref`          |
|-----------------|----------------------------------------------------|------------------------|
| MISSING_IN_2B   | a bill is not on the record and is not just early  | 2b:bill:<document>     |
| TIMING          | a bill is not on the record yet but is not late    | 2b:bill:<document>     |
| UNKNOWN_IN_2B   | a record matches no bill                           | 2b:record:<its key>    |
| VALUE_MISMATCH  | bill and record match but an amount differs        | value:bill:<document>  |
| RATE_MISMATCH   | TAX_RATE failed on the rate                        | rate:bill:<document>   |

`subject_ref` is unique per client, so running again opens nothing twice. A TIMING passport turns
into MISSING_IN_2B once its date has passed. Passports are opened in OPEN and never advanced here;
one whose bill or record has since matched is reported in `found_since`.

Which record counts for a return period: the GSTR-2B if one has been received, otherwise the
latest IMS/2A view. A bill counts from its received date, or its invoice date if it has none. A
CANDIDATE match opens nothing: it is stored for a person to decide. A bill whose supplier GSTIN
fails its check opens no supplier chase: the GSTIN has to be fixed in the books first.

Nothing here depends on today's date: `as_of` bounds the data, and our own settings come from the
newest released packs (`PackRegistry.settings_date`).

Everything happens in the caller's transaction (the caller commits). This is a service with no
HTTP trigger: the agent run that calls it (S2 PR 4) puts it behind a verified Decision Card.
"""

from dataclasses import dataclass, field
from datetime import date
from typing import Any
from uuid import uuid4

from sqlmodel import Session, select

from app.audit.chain import append_event, link_passport_chain
from app.db.enums import (
    ActorType,
    AuditEventType,
    FilingFrequency,
    ImportKind,
    ImsAction,
    PassportState,
    PassportType,
    ReturnSection,
)
from app.db.models import (
    Client,
    ImportBatch,
    Match,
    Passport,
    PassportDocument,
    ReturnRecord,
    Supplier,
)
from app.passports.bills import (
    GSTIN_FAILED_REASON,
    InvoiceBill,
    government_batches,
    gstin_check_failed,
    invoice_bills,
    rate_failure,
)
from app.passports.decisions import confirmed_matches
from app.passports.imports import import_chain_id
from app.passports.refs import next_passport_ref
from app.rules.base import TOLERANCES
from app.rules.matching import AMOUNTS, Entry, Matching, Pair, match
from app.rules.packs import PackRegistry
from app.rules.timing import assess, day_after_period, next_period, period_of

TIMING_PACK = "gst.timing_windows"
IMS_SUGGESTION = "Reject or keep Pending: a person decides."


@dataclass
class Reconciled:
    period: str
    as_of: date
    has_records: bool  # False: no 2B or IMS view for this period had been received
    matched: list[Pair] = field(default_factory=list)
    candidates: list[Pair] = field(default_factory=list)
    opened: list[Passport] = field(default_factory=list)
    recategorised: list[Passport] = field(default_factory=list)
    found_since: list[Passport] = field(default_factory=list)
    skipped: dict[int, str] = field(default_factory=dict)  # document id -> why not reconciled


class _Run:
    def __init__(
        self,
        session: Session,
        client: Client,
        packs: PackRegistry,
        out: Reconciled,
        evaluated_on: date,
        actor_type: ActorType,
        actor_id: str,
    ) -> None:
        self.session, self.client, self.packs, self.out = session, client, packs, out
        self.evaluated_on = evaluated_on
        self.actor_type, self.actor_id = actor_type, actor_id
        self.tolerances = packs.resolve(TOLERANCES, evaluated_on, evaluated_on=evaluated_on)
        self.run_id = uuid4().hex
        self.new_matches = 0
        stmt = select(Passport).where(Passport.client_id == client.id)
        self.passports = {p.subject_ref: p for p in session.exec(stmt) if p.subject_ref}

    def windows(self, on: date):
        return self.packs.resolve(TIMING_PACK, on, evaluated_on=self.evaluated_on)

    def event(self, chain_id: str, event_type: AuditEventType, payload: dict[str, Any]) -> None:
        append_event(
            self.session,
            chain_id=chain_id,
            client_id=self.client.id,
            event_type=event_type,
            actor_type=self.actor_type,
            actor_id=self.actor_id,
            payload={"run_id": self.run_id, "as_of": self.out.as_of, **payload},
        )

    def open(
        self,
        kind: PassportType,
        subject: str,
        facts: dict[str, Any],
        *,
        document_id: int | None = None,
        expected_by: date | None = None,
    ) -> Passport | None:
        """None when this subject already has its passport."""
        if subject in self.passports:
            return None
        passport = Passport(
            ref=next_passport_ref(self.session),
            client_id=self.client.id,
            type=kind.value,
            period=self.out.period,
            subject_ref=subject,
            expected_by=expected_by,
        )
        self.session.add(passport)
        self.session.flush()
        if document_id is not None:
            self.session.add(PassportDocument(passport_id=passport.id, document_id=document_id))
            link_passport_chain(
                self.session,
                passport_ref=passport.ref,
                client_id=self.client.id,
                document_id=document_id,
                actor_type=self.actor_type,
                actor_id=self.actor_id,
            )
        self.event(
            passport.ref,
            AuditEventType.CASE_OPENED,
            {"type": kind.value, "period": self.out.period, "subject_ref": subject, **facts},
        )
        self.passports[subject] = passport
        self.out.opened.append(passport)
        return passport


def _batches(run: _Run) -> dict[str, ImportBatch]:
    last = next_period(run.out.period, int(run.tolerances.value["later_periods_searched"]))
    return government_batches(run.session, run.client.id, run.out.as_of, last)


def _records(run: _Run, batches: dict[str, ImportBatch]) -> dict[int, ReturnRecord]:
    """B2B rows of the chosen batches; a document listed in two periods counts once (the later)."""
    by_key: dict[tuple, ReturnRecord] = {}
    for period in sorted(batches):
        stmt = select(ReturnRecord).where(
            ReturnRecord.batch_id == batches[period].id,
            ReturnRecord.section == ReturnSection.B2B.value,
        )
        for r in run.session.exec(stmt.order_by(ReturnRecord.id)):
            by_key[(r.supplier_gstin, r.invoice_no_normalised, r.invoice_date)] = r
    return {r.id: r for r in by_key.values()}


def _record_entry(r: ReturnRecord) -> Entry:
    amounts = {name: getattr(r, name) for name in AMOUNTS}
    return Entry(r.id, r.supplier_gstin, r.invoice_no, r.invoice_date, amounts)


def _record_subject(r: ReturnRecord) -> str:
    return f"2b:record:{r.supplier_gstin}:{r.invoice_no_normalised}:{r.invoice_date.isoformat()}"


def _store_matches(
    run: _Run,
    result: Matching,
    bills: dict[int, InvoiceBill],
    records: dict[int, ReturnRecord],
    batch_period: dict[int, str],
) -> None:
    for pair in [*result.matched, *result.candidates]:
        record, bill = records[pair.record.id], bills[pair.bill.id]
        bill_period = period_of(pair.bill.day)
        reported = batch_period[record.batch_id]
        if run.out.period not in (bill_period, reported):
            continue
        (run.out.candidates if pair in result.candidates else run.out.matched).append(pair)
        same = select(Match).where(
            Match.return_record_id == record.id,
            Match.extraction_id == bill.extraction.id,
            Match.tier == pair.tier.value,
        )
        if run.session.exec(same).first() is not None:
            continue
        note = None
        if reported > bill_period:
            note = f"Reported in the {reported} return, after the bill's month ({bill_period})."
        run.session.add(
            Match(
                client_id=run.client.id,
                return_record_id=record.id,
                document_id=pair.bill.id,
                extraction_id=bill.extraction.id,
                tier=pair.tier.value,
                keys=pair.keys,
                differences=pair.differences,
                timing_note=note,
                run_id=run.run_id,
            )
        )
        run.new_matches += 1


def _value_cases(run: _Run, result: Matching) -> None:
    for pair in result.matched:
        if pair.differences and period_of(pair.bill.day) == run.out.period:
            run.open(
                PassportType.VALUE_MISMATCH,
                f"value:bill:{pair.bill.id}",
                {
                    "document_id": pair.bill.id,
                    "return_record_id": pair.record.id,
                    "match_tier": pair.tier.value,
                    "differences": pair.differences,
                },
                document_id=pair.bill.id,
            )


def _absent_bill_cases(
    run: _Run, result: Matching, batches: dict[str, ImportBatch], bills: dict[int, InvoiceBill]
) -> None:
    with_2b = {p for p, b in batches.items() if b.kind == ImportKind.GSTR_2B}
    stmt = select(Supplier).where(Supplier.client_id == run.client.id)
    frequency = {s.gstin.upper(): s.filing_frequency for s in run.session.exec(stmt)}
    for bill in result.unmatched_bills:
        if period_of(bill.day) != run.out.period:
            continue
        if gstin_check_failed(run.session, bills[bill.id].extraction.id):
            run.out.skipped[bill.id] = GSTIN_FAILED_REASON
            document = bills[bill.id].document
            passport = run.open(
                PassportType.GSTIN_INVALID,
                f"gstin:bill:{bill.id}",
                {"document_id": bill.id, "printed_gstin": bill.gstin},
                document_id=bill.id,
            )
            if passport is not None:
                passport.external_ref = f"gstin-{document.external_ref or f'doc-{bill.id}'}"
                run.session.add(passport)
            continue
        timing = assess(
            bill.day,
            frequency.get(bill.gstin, FilingFrequency.UNKNOWN),
            run.out.as_of,
            with_2b,
            run.windows(bill.day),
            run.tolerances,
        )
        if timing is None:
            run.out.skipped[bill.id] = "no GSTR-1 due days are recorded for the invoice date"
            continue
        subject = f"2b:bill:{bill.id}"
        windows = run.windows(bill.day)
        facts = {
            "document_id": bill.id,
            "import_id": batches[run.out.period].id,
            "expected_period": timing.expected_period,
            "expected_by": timing.expected_by,
            "reason": timing.reason,
            "filing_frequency_assumed": timing.frequency_assumed,
            "pack_refs": [
                {"id": windows.pack, "version": windows.version, "status": windows.status}
            ],
        }
        existing = run.passports.get(subject)
        if existing is None:
            kind = PassportType.TIMING if timing.is_timing else PassportType.MISSING_IN_2B
            run.open(
                kind,
                subject,
                facts,
                document_id=bill.id,
                expected_by=timing.expected_by if timing.is_timing else None,
            )
        elif (
            existing.type == PassportType.TIMING
            and existing.state != PassportState.CLOSED
            and not timing.is_timing
        ):
            existing.type = PassportType.MISSING_IN_2B.value
            existing.expected_by = None
            run.session.add(existing)
            run.event(
                existing.ref,
                AuditEventType.CASE_RECATEGORISED,
                {"from": PassportType.TIMING.value, "to": existing.type, **facts},
            )
            run.out.recategorised.append(existing)


def _unknown_record_cases(
    run: _Run,
    result: Matching,
    records: dict[int, ReturnRecord],
    batch: ImportBatch,
) -> None:
    for entry in result.unmatched_records:
        record = records[entry.id]
        if record.batch_id != batch.id or record.ims_action == ImsAction.REJECT:
            continue
        facts: dict[str, Any] = {
            "return_record_id": record.id,
            "import_chain": import_chain_id(batch.id),
            "supplier_gstin": record.supplier_gstin,
            "trade_name": record.trade_name,
            "invoice_no": record.invoice_no,
            "invoice_date": record.invoice_date,
            "taxable": record.taxable,
            "tax": record.igst + record.cgst + record.sgst,
            "ims_action": record.ims_action,
            "suggested_ims_action": IMS_SUGGESTION,
        }
        generation = run.windows(record.invoice_date).value.get("gstr2b_generation")
        if record.ims_action == ImsAction.NONE and generation:  # NS-04
            by = day_after_period(batch.period, generation["day_of_following_month"])
            facts["deemed_accept_on"] = by
            facts["warning"] = "If nobody acts, this record counts as accepted (deemed accepted)."
        run.open(PassportType.UNKNOWN_IN_2B, _record_subject(record), facts)


def _rate_cases(run: _Run, bills: dict[int, InvoiceBill]) -> None:
    for document_id, bill in bills.items():
        if period_of(bill.entry.day) != run.out.period:
            continue
        failed = rate_failure(run.session, bill.extraction.id)
        if failed is None:
            continue
        result, about_rate = failed
        evidence = result.evidence_refs
        keep = ("line", "hsn_code", "taxable_value", "rate_percent", "printed_rate_percent",
                "charged_tax", "expected_tax")  # fmt: skip
        passport = run.open(
            PassportType.RATE_MISMATCH,
            f"rate:bill:{document_id}",
            {
                "document_id": document_id,
                "rule_result_id": result.id,
                "lines": [{k: line[k] for k in keep if k in line} for line in about_rate],
                "pack_refs": evidence.get("pack_refs", []),
            },
            document_id=document_id,
        )
        if passport is not None:
            result.passport_id = passport.id
            run.session.add(result)


def reconcile(
    session: Session,
    client: Client,
    period: str,
    as_of: date,
    packs: PackRegistry,
    *,
    evaluated_on: date | None = None,
    actor_type: ActorType = ActorType.SYSTEM,
    actor_id: str = "reconcile",
) -> Reconciled:
    """`as_of` is the business date the data is read at; `evaluated_on` (default: the newest
    release of our settings) picks our own DESIGN_CHOICE settings."""
    out = Reconciled(period=period, as_of=as_of, has_records=False)
    evaluated_on = evaluated_on or packs.settings_date()
    run = _Run(session, client, packs, out, evaluated_on, actor_type, actor_id)
    found, out.skipped = invoice_bills(session, client.id, as_of, packs, evaluated_on)
    bills = {b.entry.id: b for b in found}
    _rate_cases(run, bills)  # needs no government record

    batches = _batches(run)
    out.has_records = period in batches
    if batches:
        records = _records(run, batches)
        result = match(
            [b.entry for b in bills.values()],
            [_record_entry(r) for r in records.values()],
            run.tolerances,
            confirmed_matches(session, client.id, as_of),
        )
        _store_matches(run, result, bills, records, {b.id: p for p, b in batches.items()})
        _value_cases(run, result)
        for pair in result.matched:
            for subject in (f"2b:bill:{pair.bill.id}", _record_subject(records[pair.record.id])):
                found = run.passports.get(subject)
                if found is not None and found.state != PassportState.CLOSED:
                    out.found_since.append(found)
        if out.has_records:  # without this period's record, "absent" would mean nothing
            _absent_bill_cases(run, result, batches, bills)
            _unknown_record_cases(run, result, records, batches[period])

    if run.new_matches or out.opened or out.recategorised:
        run.event(
            f"period:{client.id}:{period}",
            AuditEventType.MATCH_RUN,
            {
                "period": period,
                "import_ids": sorted(b.id for b in batches.values()),
                "new_matches": run.new_matches,
                "opened": [p.ref for p in out.opened],
                "recategorised": [p.ref for p in out.recategorised],
                "tolerances_version": run.tolerances.version,
            },
        )
    session.flush()
    return out
