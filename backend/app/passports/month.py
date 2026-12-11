"""Gather one business's data as of a date and work out its month (app/rules/figures.py), and
present it as the trace the "Why?" screen reads. Reads only; nothing is written."""

from datetime import date

from sqlmodel import Session, select

from app.api.models.common import PackRef
from app.api.models.story import FigureTrace, TraceFigure, TraceLine
from app.db.enums import (
    ClosedReason,
    FilingFrequency,
    ImportKind,
    PassportState,
    ReturnSection,
)
from app.db.models import (
    CaFlag,
    Client,
    ImportBatch,
    Passport,
    ReturnRecord,
    SalesRecord,
    Supplier,
    User,
)
from app.passports.bills import (
    GSTIN_FAILED_REASON,
    InvoiceBill,
    government_batches,
    gstin_check_failed,
    invoice_bills,
    rate_failure,
)
from app.passports.decisions import (
    ca_decision,
    confirmed_matches,
    owner_answer,
    withdrawn_flags,
)
from app.passports.taps import real_taps
from app.rules.base import TOLERANCES, money_of
from app.rules.figures import (
    ZERO,
    BillIn,
    Figure,
    Heads,
    Month,
    RecordIn,
    Sale,
    compute_month,
)
from app.rules.matching import AMOUNTS, Entry
from app.rules.packs import PackRegistry
from app.rules.timing import first_day

UTILISATION_PACK = "gst.credit_utilisation"
TIMING_PACK = "gst.timing_windows"
TAX_FIELDS = ("igst_amount", "cgst_amount", "sgst_amount")


def _passports(session: Session, client_id: int) -> dict[str, Passport]:
    stmt = select(Passport).where(Passport.client_id == client_id)
    return {p.subject_ref: p for p in session.exec(stmt) if p.subject_ref}


def _sales(session: Session, client_id: int, period: str, as_of: date) -> list[Sale]:
    """The period's GSTR-1, or the sales register if there is none. Never both added up."""
    for kind in (ImportKind.GSTR_1, ImportKind.SALES_REGISTER):
        stmt = (
            select(ImportBatch)
            .where(
                ImportBatch.client_id == client_id,
                ImportBatch.kind == kind.value,
                ImportBatch.period == period,
                ImportBatch.received_on <= as_of,
            )
            .order_by(ImportBatch.received_on.desc(), ImportBatch.id.desc())
        )
        batch = session.exec(stmt).first()
        if batch is None:
            continue
        source = batch.external_ref or f"import-{batch.id}"
        name = "GSTR-1" if kind == ImportKind.GSTR_1 else "Sales register"
        rows = session.exec(
            select(SalesRecord).where(SalesRecord.batch_id == batch.id).order_by(SalesRecord.id)
        )
        out = []
        for n, r in enumerate(rows, start=1):
            what = f"invoice {r.invoice_no}" if r.invoice_no else "sales to consumers"
            out.append(
                Sale(
                    f"{source}#{n}",
                    f"{name}: {what}, {r.rate.normalize():f}% on ₹{r.taxable:,.2f}",
                    Heads(r.igst, r.cgst, r.sgst),
                )
            )
        return out
    return []


def _hold(
    session: Session,
    bill: InvoiceBill,
    ref: str,
    passports: dict[str, Passport],
    flags: dict[int, CaFlag],
    as_of: date,
) -> tuple[str | None, str | None]:
    """(why the bill counts in no figure, a note for one that does)."""
    if gstin_check_failed(session, bill.extraction.id):
        return (
            f"Left out: {GSTIN_FAILED_REASON} ({bill.entry.gstin}). The bookkeeper should check "
            "it against the supplier's details.",
            None,
        )
    if rate_failure(session, bill.extraction.id) is not None:
        case = passports.get(f"rate:bill:{bill.document.id}")
        name = (case.external_ref or case.ref) if case else ref
        # Only a person releases the hold: the CA closing the case by accepting the printed rate.
        # A revised invoice is a bill of its own, and the original stays held.
        if (
            case is not None
            and case.state == PassportState.CLOSED
            and case.closed_reason == ClosedReason.OVERRIDDEN
            and any(
                t.type == "case_closed" and t.case_id == name
                for t in real_taps(session, case.client_id, as_of)
            )
        ):
            return None, f"The CA accepted the printed rate and closed rate case {name}."
        return (
            f"Held: rate case {name}, the rate printed on the bill differs from the rate list.",
            None,
        )
    flag = flags.get(bill.document.id)
    if flag is None:
        return None, None
    decision = ca_decision(session, flag, as_of)
    if decision is None:
        return f"Held for the CA's decision ({flag.external_ref}).", None
    option = next(o for o in flag.options if o["id"] == decision["option"])
    who = session.get(User, int(decision["by"]))
    said = f'the CA ({who.name}) chose "{option["label"]}" on {decision["on"]}'
    if option["keeps_credit"]:
        return None, said
    return f"Left out: {said}.", None


def build_month(
    session: Session, client: Client, period: str, as_of: date, packs: PackRegistry
) -> Month:
    """Depends only on the stored data and `as_of`, never on today's date."""
    evaluated_on = packs.settings_date()
    tolerances = packs.resolve(TOLERANCES, evaluated_on, evaluated_on=evaluated_on)
    on = first_day(period)
    windows = packs.resolve(TIMING_PACK, on, evaluated_on=evaluated_on)
    utilisation = packs.resolve(UTILISATION_PACK, on, evaluated_on=evaluated_on)

    passports = _passports(session, client.id)
    suppliers = {
        s.gstin.upper(): s
        for s in session.exec(select(Supplier).where(Supplier.client_id == client.id))
    }
    withdrawn = withdrawn_flags(session, client.id, as_of)
    flags = {
        f.document_id: f
        for f in session.exec(
            select(CaFlag).where(CaFlag.client_id == client.id, CaFlag.raised_on <= as_of)
        )
        if f.document_id is not None and f.id not in withdrawn
    }

    found, _ = invoice_bills(session, client.id, as_of, packs, evaluated_on)
    bills = []
    for b in found:
        ref = b.document.external_ref or f"doc-{b.document.id}"
        supplier = suppliers.get(b.entry.gstin)
        printed = (b.extraction.fields.get("supplier_name") or {}).get("value")
        name = supplier.name if supplier else printed or b.entry.gstin
        tax = Heads(*(money_of(b.extraction.fields.get(f)) or ZERO for f in TAX_FIELDS))
        hold, note = _hold(session, b, ref, passports, flags, as_of)
        bills.append(
            BillIn(
                b.entry,
                ref,
                f"Bill {b.entry.number}, {name}",
                tax,
                supplier.filing_frequency if supplier else FilingFrequency.UNKNOWN,
                hold,
                note,
            )
        )

    batches = government_batches(session, client.id, as_of, period)
    batch = batches.get(period)
    records = []
    if batch is not None:
        stmt = select(ReturnRecord).where(ReturnRecord.batch_id == batch.id)
        for r in session.exec(stmt.order_by(ReturnRecord.id)):
            subject = (
                f"2b:record:{r.supplier_gstin}:{r.invoice_no_normalised}:"
                f"{r.invoice_date.isoformat()}"
            )
            case = passports.get(subject)
            entry = Entry(
                r.id,
                r.supplier_gstin,
                r.invoice_no,
                r.invoice_date,
                {name: getattr(r, name) for name in AMOUNTS},
            )
            records.append(
                RecordIn(
                    entry,
                    (case.external_ref or case.ref) if case else f"record-{r.invoice_no}",
                    f"Record {r.invoice_no}, {r.trade_name or r.supplier_gstin}",
                    Heads(r.igst, r.cgst, r.sgst),
                    r.ims_action,
                    r.itc_available,
                    r.section == ReturnSection.CDNR,
                    owner_answer(session, case, as_of) if case else None,
                )
            )

    return compute_month(
        period=period,
        as_of=as_of,
        sales=_sales(session, client.id, period, as_of),
        bills=bills,
        records=records,
        list_kind=batch.kind if batch else None,
        periods_with_2b={p for p, b in batches.items() if b.kind == ImportKind.GSTR_2B},
        utilisation=utilisation,
        tolerances=tolerances,
        windows=windows,
        confirmed=confirmed_matches(session, client.id, as_of),
    )


def data_window(session: Session, client_id: int) -> tuple[date, date] | None:
    """From the first government list received to the last file received."""
    batches = list(session.exec(select(ImportBatch).where(ImportBatch.client_id == client_id)))
    lists = [
        b.received_on for b in batches if b.kind in (ImportKind.GSTR_2B, ImportKind.IMS_2A_VIEW)
    ]
    if not lists:
        return None
    return min(lists), max(b.received_on for b in batches)


def _figure(figure: Figure) -> TraceFigure:
    return TraceFigure(
        value=f"{figure.value:.2f}",
        lines=[
            TraceLine(
                ref=x.ref,
                kind=x.kind,
                label=x.label,
                igst=f"{x.tax.igst:.2f}",
                cgst=f"{x.tax.cgst:.2f}",
                sgst=f"{x.tax.sgst:.2f}",
                included=x.included,
                reason=x.reason,
            )
            for x in figure.lines
        ],
        packs=[PackRef(id=p.pack, version=p.version, status=p.status) for p in figure.packs],
    )


def to_trace(month: Month) -> FigureTrace:
    return FigureTrace(
        period=month.period,
        as_of=month.as_of.isoformat(),
        basis=month.basis,
        tax_collected=_figure(month.tax_collected),
        credit_confirmed=_figure(month.credit_confirmed),
        stuck=_figure(month.stuck),
        to_pay=_figure(month.to_pay),
        to_pay_if_fixed=_figure(month.to_pay_if_fixed),
        credit_if_fixed=_figure(month.credit_if_fixed),
    )
