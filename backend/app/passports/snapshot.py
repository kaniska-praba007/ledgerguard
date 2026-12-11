"""Everything a screen can show for one business, as of one business date (StorySnapshot).

Reads only. Figures come from the rules (month.py), the agents' lines from their stored runs, and
what people did from `taps`. Nothing here decides anything: a case's stage is whatever the runs
and the people have recorded by that date.

A sample business also takes display text its files don't carry (and its assumed taps) from
data/synthetic/sms-2026-11/story.json.
"""

from datetime import date
from decimal import Decimal
from typing import Any

from sqlmodel import Session, select

from app.agents.loop import schedule, stored_runs
from app.agents.month_steps import inr
from app.api.models import story as m
from app.db.enums import (
    AuditEventType,
    DocType,
    ImportKind,
    PassportState,
    PassportType,
    RunStatus,
)
from app.db.models import (
    AuditEvent,
    CaFlag,
    Client,
    Document,
    Extraction,
    ImportBatch,
    Match,
    Passport,
    ReturnRecord,
    Supplier,
    User,
)
from app.passports import bill_links, learning, practice
from app.passports.decisions import ca_decision, withdrawn_flags
from app.passports.month import TIMING_PACK, build_month, data_window
from app.passports.sample import ROLES
from app.passports.taps import Tap, story_of, taps
from app.rules.base import money_of
from app.rules.packs import PackRegistry
from app.rules.timing import (
    day_after_period,
    first_day,
    itc_claim_last_date,
    next_period,
)

ROLE_NAMES = {role.value: name for name, role in ROLES.items()}
CASE_TYPES = (
    PassportType.MISSING_IN_2B,
    PassportType.UNKNOWN_IN_2B,
    PassportType.RATE_MISMATCH,
)
LANGS = ("ta", "kn", "hi", "en")
PLAN_SUMMARIES = {
    "IMS_CHECK": "Check suppliers' filings (IMS) against your bills",
    "CHASE": "Draft reminders for bills missing from suppliers' returns",
    "CUTOFF_CHECK": "Check what suppliers filed by their cut-off",
    "GOV_LIST": "Read the GSTR-2B and finalise the figures",
    "DEPOSIT": "Tax to pay ready for the due date",
    "CLOSURE_CHECK": "Check the next GSTR-2B for late bills",
}


class NoData(Exception):
    """No government list has been imported, so there is no month to show."""


def business_id(client: Client) -> str:
    """The id the screens use: a sample copy answers to the sample's own id."""
    return client.sample_of or client.slug or str(client.id)


def money(value: Any) -> str:
    return f"{Decimal(value or 0):.2f}"


def _lang(value: str | None) -> str:
    return value if value in LANGS else "en"


def default_period(as_of: date) -> str:
    """The month being filed: the one before `as_of`."""
    year, month = (as_of.year, as_of.month - 1) if as_of.month > 1 else (as_of.year - 1, 12)
    return f"{year:04d}-{month:02d}"


def person(u: User) -> m.Person:
    return m.Person(id=u.slug, name=u.name, role=ROLE_NAMES.get(u.role, "family"),
                    lang=_lang(u.lang))  # fmt: skip


def case_stages(session: Session, p: Passport, as_of: date) -> dict[str, date]:
    """Stage -> the business date the case reached it, as of the date."""
    stmt = (
        select(AuditEvent)
        .where(
            AuditEvent.chain_id == p.ref,
            AuditEvent.event_type == AuditEventType.CASE_STAGE_CHANGED,
        )
        .order_by(AuditEvent.seq)
    )
    return {
        e.payload["stage"]: date.fromisoformat(e.payload["on"])
        for e in session.exec(stmt)
        if e.payload["on"] <= as_of.isoformat()
    }


class _Builder:
    def __init__(
        self, session: Session, client: Client, requested: date, packs: PackRegistry
    ) -> None:
        window = data_window(session, client.id)
        if window is None:
            raise NoData("no government list has been imported for this business yet")
        self.window = window
        self.as_of = min(max(requested, window[0]), window[1])
        self.session, self.client, self.packs = session, client, packs
        self.story = story_of(client)
        self.period = self.story["period"] if self.story else default_period(self.as_of)
        self.windows = packs.resolve(
            TIMING_PACK, first_day(self.period), evaluated_on=packs.settings_date()
        )
        self.dates = {d.kind: d.due_on for d in schedule(self.period, packs)}
        self.users = list(
            session.exec(select(User).where(User.client_id == client.id).order_by(User.id))
        )
        self.slug_of = {u.id: u.slug for u in self.users}
        self.name_of = {u.slug: u.name for u in self.users}
        self.suppliers = list(
            session.exec(
                select(Supplier).where(Supplier.client_id == client.id).order_by(Supplier.id)
            )
        )
        self.batches = list(
            session.exec(
                select(ImportBatch)
                .where(ImportBatch.client_id == client.id, ImportBatch.received_on <= self.as_of)
                .order_by(ImportBatch.received_on, ImportBatch.id)
            )
        )
        self.documents = self._documents()
        self.taps = taps(session, client, self.as_of)
        self.runs = stored_runs(session, client.id, self.as_of)
        self.passports = self._passports()

    # ---------- reading ----------

    def _documents(self) -> dict[int, tuple[Document, Extraction]]:
        """Every invoice the business had by the date, with its latest reading."""
        stmt = (
            select(Extraction, Document)
            .join(Document, Document.id == Extraction.document_id)
            .where(
                Document.client_id == self.client.id,
                practice.counted(self.session, self.client.id),
            )
            .order_by(Extraction.document_id, Extraction.version)
        )
        latest = {ex.document_id: (doc, ex) for ex, doc in self.session.exec(stmt)}
        out = {}
        for document_id, (doc, ex) in latest.items():
            had_by = doc.received_on or doc.created_at.date()
            if ex.doc_type == DocType.INVOICE and had_by <= self.as_of:
                out[document_id] = (doc, ex)
        return out

    def events(self, chain_id: str, kind: AuditEventType) -> list[AuditEvent]:
        stmt = (
            select(AuditEvent)
            .where(AuditEvent.chain_id == chain_id, AuditEvent.event_type == kind)
            .order_by(AuditEvent.seq)
        )
        return list(self.session.exec(stmt))

    def _passports(self) -> list[tuple[Passport, dict[str, Any]]]:
        """This month's cases opened by the date, each with what it was opened on."""
        stmt = select(Passport).where(
            Passport.client_id == self.client.id, Passport.period == self.period
        )
        out = []
        for p in self.session.exec(stmt.order_by(Passport.id)):
            if p.type not in CASE_TYPES:
                continue
            opened = self.events(p.ref, AuditEventType.CASE_OPENED)
            if opened and opened[0].payload["as_of"] <= self.as_of.isoformat():
                out.append((p, opened[0].payload))
        return out

    def stages(self, p: Passport) -> dict[str, date]:
        return case_stages(self.session, p, self.as_of)

    def batch_ref(self, batch: ImportBatch) -> str:
        return batch.external_ref or f"import-{batch.id}"

    def bill_ref(self, doc: Document) -> str:
        return doc.external_ref or f"doc-{doc.id}"

    def case_ref(self, p: Passport) -> str:
        return p.external_ref or p.ref

    def printed(self, ex: Extraction, name: str) -> str:
        return str((ex.fields.get(name) or {}).get("value") or "")

    def supplier_of(self, ex: Extraction) -> Supplier | None:
        gstin = self.printed(ex, "supplier_gstin").upper()
        name = self.printed(ex, "supplier_name").casefold()
        by_gstin = next((s for s in self.suppliers if s.gstin.upper() == gstin), None)
        return by_gstin or next((s for s in self.suppliers if s.name.casefold() == name), None)

    def supplier_id(self, ex: Extraction) -> str:
        s = self.supplier_of(ex)
        if s is not None:
            return s.slug or f"supplier-{s.id}"
        return f"gstin-{self.printed(ex, 'supplier_gstin') or 'unknown'}"

    # ---------- who and what ----------

    def business(self) -> m.Business:
        c = self.client
        return m.Business(
            id=business_id(c),
            sample=c.is_sample,
            name=c.name,
            town=c.town or "",
            state=c.state_name or "",
            state_code=c.state_code or "",
            gstin=c.gstin or "",
            scheme=c.scheme or "regular",
            filing=c.default_filing_frequency.lower(),
        )

    def supplier_list(self) -> list[m.Supplier]:
        out = [
            m.Supplier(
                id=s.slug or f"supplier-{s.id}",
                name=s.name,
                city=s.city or "",
                state=s.state or "",
                gstin=s.gstin,
                lang=_lang(s.lang),
                wa_number=s.wa_number,
            )
            for s in self.suppliers
        ]
        known = {s.id for s in out}
        for _, ex in self.documents.values():  # a bill's supplier is always in the list
            ref = self.supplier_id(ex)
            if ref not in known:
                known.add(ref)
                gstin = self.printed(ex, "supplier_gstin")
                out.append(
                    m.Supplier(
                        id=ref, name=self.printed(ex, "supplier_name") or gstin, city="",
                        state="", gstin=gstin, lang="en", wa_number=None,
                    )
                )  # fmt: skip
        return out

    def bills(self) -> list[m.Bill]:
        out = []
        for doc, ex in self.documents.values():
            amount = {
                name: money(money_of(ex.fields.get(f)))
                for name, f in (
                    ("taxable", "taxable_value"),
                    ("cgst", "cgst_amount"),
                    ("sgst", "sgst_amount"),
                    ("igst", "igst_amount"),
                    ("tax", "tax_amount"),
                    ("total", "total_value"),
                )
            }
            sample = doc.badge == "SAMPLE" and doc.external_ref
            out.append(
                m.Bill(
                    id=self.bill_ref(doc),
                    invoice_number=self.printed(ex, "invoice_number"),
                    invoice_date=self.printed(ex, "invoice_date"),
                    supplier_id=self.supplier_id(ex),
                    place_of_supply=self.printed(ex, "place_of_supply"),
                    lines=_lines(ex),
                    image_url=f"/sample-bills/{doc.external_ref}.html"
                    if sample
                    else bill_links.image_url(self.client, doc.id),
                    sha256=doc.sha256,
                    badge=doc.badge or "USER_UPLOADED",
                    source=doc.source or f"Uploaded: {doc.original_filename}",
                    **amount,
                )
            )
        return out

    # ---------- the month ----------

    def month(self) -> m.MonthFigures:
        month = build_month(self.session, self.client, self.period, self.as_of, self.packs)
        by_bill = {}
        for p, opened in self.passports:
            if p.type == PassportType.MISSING_IN_2B and opened.get("document_id") in self.documents:
                doc, _ = self.documents[opened["document_id"]]
                by_bill[self.bill_ref(doc)] = self.case_ref(p)
        stuck = [by_bill[x.ref] for x in month.stuck.lines if x.included and x.ref in by_bill]
        source = (
            self.story["month_source"]
            if self.story
            else f"Computed by the rules from the files received up to {self.as_of.isoformat()}"
        )
        return m.MonthFigures(
            period=self.period,
            tax_collected=money(month.tax_collected.value),
            credit_confirmed=money(month.credit_confirmed.value),
            stuck=money(month.stuck.value),
            to_pay=money(month.to_pay.value),
            to_pay_if_fixed=money(month.to_pay_if_fixed.value),
            credit_if_fixed=money(month.credit_if_fixed.value),
            fix_by=month.fix_by.isoformat(),
            pay_by=month.pay_by.isoformat(),
            basis=month.basis,
            stuck_case_ids=stuck,
            source=source,
        )

    def calendar(self) -> m.MonthCalendar:
        marks = (
            ("IMS_CHECK", "kaaval_check"),
            ("CUTOFF_CHECK", "supplier_cutoff"),
            ("GOV_LIST", "gov_list"),
            ("DEPOSIT", "pay_by"),
            ("CLOSURE_CHECK", "next_gov_list"),
        )
        source = (
            self.story["calendar_source"]
            if self.story
            else f"Rule pack {self.windows.pack} v{self.windows.version} and our agent schedule"
        )
        return m.MonthCalendar(
            period=self.period,
            marks=[m.CalendarMark(date=self.dates[k].isoformat(), kind=v) for k, v in marks],
            source=source,
        )

    # ---------- cases ----------

    def cases(self) -> list[m.Case]:
        build = {
            PassportType.MISSING_IN_2B: self.chase_case,
            PassportType.UNKNOWN_IN_2B: self.unknown_case,
            PassportType.RATE_MISMATCH: self.rate_case,
        }
        return [c for p, o in self.passports if (c := build[p.type](p, o)) is not None]

    def case_taps(self, ref: str, *types: str) -> list[Tap]:
        return [t for t in self.taps if t.case_id == ref and t.type in types]

    def closed_by(self, ref: str) -> m.ClosedBy | None:
        found = self.case_taps(ref, "case_closed")
        if not found:
            return None
        t = found[-1]
        return m.ClosedBy(on=t.on.isoformat(), by=t.by, time=t.time or "")

    def person_events(self, ref: str) -> list[m.CaseEvent]:
        """What people and the supplier added to a case's log, whatever its kind."""
        out = []
        for t in self.case_taps(ref, "case_closed", "ca_decided"):
            kind = "closed" if t.type == "case_closed" else "ca_decided"
            note = f"{self.name_of.get(t.by, t.by)}: {t.data.get('note', '')}".strip()
            out.append(m.CaseEvent(at=t.on.isoformat(), kind=kind, note=note, by=t.by, time=t.time))
        return out

    def supplier_said(self, p: Passport) -> list[m.CaseEvent]:
        return [
            m.CaseEvent(
                at=e.payload["on"],
                kind="supplier_said",
                note=e.payload["summary"],
                evidence_ref=f"supplier-response-{e.id}",
            )
            for e in self.events(p.ref, AuditEventType.SUPPLIER_SAID)
            if e.payload["on"] <= self.as_of.isoformat()
        ]

    def chase_case(self, p: Passport, opened: dict) -> m.ChaseCase | None:
        document_id = opened.get("document_id")
        if document_id not in self.documents:
            return None
        doc, ex = self.documents[document_id]
        ref = self.case_ref(p)
        number = self.printed(ex, "invoice_number")
        day = date.fromisoformat(self.printed(ex, "invoice_date"))
        igst = money_of(ex.fields.get("igst_amount")) or Decimal(0)
        cgst = money_of(ex.fields.get("cgst_amount")) or Decimal(0)
        sgst = money_of(ex.fields.get("sgst_amount")) or Decimal(0)
        tax = igst + cgst + sgst
        head = "IGST" if igst else "CGST+SGST"
        supplier = self.supplier_of(ex)
        name = supplier.name if supplier else self.printed(ex, "supplier_name")
        cutoff = self.dates["CUTOFF_CHECK"]
        following = next_period(self.period)
        next_cutoff = day_after_period(
            following, self.windows.value["gstr1_due_date"]["monthly_day_of_following_month"]
        )
        financial_year = self.packs.resolve(
            "gst.financial_year", day, evaluated_on=self.packs.settings_date()
        )
        last_claim = itc_claim_last_date(day, self.windows, financial_year)
        claim_due = day_after_period(
            following, self.windows.value["gstr3b_monthly_due_day_of_month"]["day"]
        )
        stages = self.stages(p)
        stage = (
            "closed"
            if "verified" in stages
            else "missed"
            if stages.keys() & {"missed", "carried"}
            else "chase_now"
        )

        flagged_batch = next((b for b in self.batches if b.id == opened.get("import_id")), None)
        events = [
            m.CaseEvent(
                at=opened["as_of"],
                kind="flagged",
                note=f"Bill {number} from {name} is not in the government list.",
                evidence_ref=self.batch_ref(flagged_batch) if flagged_batch else None,
            )
        ]
        opens = {t.round: t for t in self.case_taps(ref, "message_opened")}
        for round_, kind in ((1, "chase_opened"), (2, "rechase_opened")):
            if t := opens.get(round_):
                which = "the reminder" if round_ == 1 else "the second reminder"
                events.append(
                    m.CaseEvent(
                        at=t.on.isoformat(),
                        kind=kind,
                        note=f"{self.name_of.get(t.by, t.by)} opened {which} in WhatsApp. "
                        "Whether it was sent is not observable.",
                        by=t.by,
                        time=t.time,
                    )
                )
        if "missed" in stages:
            events.append(
                m.CaseEvent(
                    at=stages["missed"].isoformat(),
                    kind="cutoff_missed",
                    note="Not in the supplier's return by the cut-off.",
                )
            )
        if "carried" in stages:
            batch = self.list_of(self.period)
            events.append(
                m.CaseEvent(
                    at=stages["carried"].isoformat(),
                    kind="carried",
                    note=f"The GSTR-2B does not list the bill. {head} {inr(tax)} carried; "
                    f"expected in the next GSTR-2B if filed by {next_cutoff.isoformat()}. "
                    f"Last date under s.16(4): {last_claim.isoformat()}.",
                    evidence_ref=self.batch_ref(batch) if batch else None,
                )
            )
        fixed_on = None
        if "verified" in stages:
            batch = self.list_of(following)
            evidence = self.batch_ref(batch) if batch else None
            fixed_on = self.filed_on(document_id) or self.story_filed_on(ref)
            if fixed_on:
                events.append(
                    m.CaseEvent(
                        at=fixed_on.isoformat(),
                        kind="supplier_filed",
                        note=f"The supplier's later return includes bill {number}.",
                        evidence_ref=evidence,
                    )
                )
            events.append(
                m.CaseEvent(
                    at=stages["verified"].isoformat(),
                    kind="verified",
                    note=f"Bill {number}, {head} {inr(tax)}, is in the later GSTR-2B.",
                    evidence_ref=evidence,
                )
            )
        events += self.supplier_said(p) + self.person_events(ref)
        later = stage != "chase_now"
        return m.ChaseCase(
            id=ref,
            kind="supplier_chase",
            bill_id=self.bill_ref(doc),
            supplier_id=self.supplier_id(ex),
            amount_at_stake=money(tax),
            stage=stage,
            fix_by=(next_cutoff if later else cutoff).isoformat(),
            check_on=self.dates["CLOSURE_CHECK" if later else "GOV_LIST"].isoformat(),
            last_claim_date=last_claim.isoformat(),
            chased_on=self.dates["CHASE"].isoformat(),
            rechased_on=opens[2].on.isoformat() if 2 in opens else None,
            claim_return_due=claim_due.isoformat(),
            fixed_on=fixed_on.isoformat() if fixed_on else None,
            verified_on=stages["verified"].isoformat() if "verified" in stages else None,
            events=sorted(events, key=lambda e: e.at),
            ca_notes=[
                f"Potential reconciliation issue: invoice {number} ({name}, "
                f"{day.isoformat()}), {head} {inr(tax)}, not in the supplier's return as seen "
                f"on {opened['as_of']}.",
                "Condition in s.16(2)(aa) CGST Act and Rule 36(4): the invoice must be "
                "furnished by the supplier and communicated in GSTR-2B.",
                f"Last date under s.16(4) for this invoice: {last_claim.isoformat()}, or the "
                "annual return date if earlier.",
            ],
            passport_closed=self.closed_by(ref),
        )

    def list_of(self, period: str) -> ImportBatch | None:
        found = [b for b in self.batches if b.period == period and b.kind == ImportKind.GSTR_2B]
        return found[-1] if found else None

    def filed_on(self, document_id: int) -> date | None:
        """The filing date the government list gives for the record matched to this bill."""
        stmt = (
            select(ReturnRecord.supplier_filed_on)
            .join(Match, Match.return_record_id == ReturnRecord.id)
            .where(Match.document_id == document_id)
        )
        found = [d for d in self.session.exec(stmt) if d and d <= self.as_of]
        return max(found) if found else None

    def story_filed_on(self, ref: str) -> date | None:
        value = (self.story or {}).get("cases", {}).get(ref, {}).get("supplier_filed_on")
        return date.fromisoformat(value) if value else None

    def unknown_case(self, p: Passport, opened: dict) -> m.UnknownRecordCase:
        ref = self.case_ref(p)
        shown = (self.story or {}).get("cases", {}).get(ref, {})
        gstin = opened["supplier_gstin"]
        batch = next(
            (b for b in self.batches if f"import:{b.id}" == opened.get("import_chain")), None
        )
        deemed = (
            opened.get("deemed_accept_on")
            or day_after_period(
                self.period, self.windows.value["gstr2b_generation"]["day_of_following_month"]
            ).isoformat()
        )
        decision = portal = None
        for t in self.case_taps(ref, "unknown_decided", "unknown_decision_undone",
                                "portal_action_recorded"):  # fmt: skip
            if t.type == "unknown_decided":
                decision = t
            elif t.type == "unknown_decision_undone":
                decision = portal = None
            else:
                portal = t
        if decision:
            status = "owner_decided"
        elif self.as_of.isoformat() >= deemed:
            status = "deemed_accepted"
        else:
            status = "awaiting_owner"
        events = self.supplier_said(p) + self.person_events(ref)
        return m.UnknownRecordCase(
            id=ref,
            kind="unknown_record",
            supplier_label=opened.get("trade_name") or gstin,
            supplier_gstin_masked=gstin[:2] + "•" * (len(gstin) - 2),
            supplier_town=shown.get("supplier_town", ""),
            description=shown.get("description", f"Record {opened['invoice_no']}"),
            taxable=money(opened["taxable"]),
            tax=money(opened["tax"]),
            seen_in=shown.get(
                "seen_in", batch.original_filename if batch else "the government list"
            ),
            seen_on=opened["as_of"],
            deemed_accept_on=deemed,
            recommended="reject",
            status=status,
            decision=decision.data["choice"] if decision else None,
            decided=_owner_decision(decision),
            portal_done=_owner_decision(portal),
            source=shown.get("source", "Imported government list"),
            events=events or None,
        )

    def rate_case(self, p: Passport, opened: dict) -> m.RateCase | None:
        document_id = opened.get("document_id")
        if document_id not in self.documents or not opened.get("lines"):
            return None
        doc, ex = self.documents[document_id]
        ref = self.case_ref(p)
        line = opened["lines"][0]
        heads = list(line["printed_rate_percent"])
        total = lambda by_head: sum(Decimal(v) for v in by_head.values())  # noqa: E731
        pack_ref = next(r for r in opened["pack_refs"] if r["id"].startswith("gst.tax_rates"))
        pack = next(
            x for x in self.packs.versions(pack_ref["id"]) if x.version == pack_ref["version"]
        )
        citation = pack.source.get("citation", "").split(". DEMO")[0]
        printed, rule = total(line["printed_rate_percent"]), total(line["rate_percent"])
        printed_tax, rule_tax = total(line["charged_tax"]), total(line["expected_tax"])
        number = self.printed(ex, "invoice_number")
        closed = self.closed_by(ref)
        events = self.supplier_said(p) + self.person_events(ref) + self.chase_taps_log(ref)
        return m.RateCase(
            id=ref,
            kind="rate_mismatch",
            bill_id=self.bill_ref(doc),
            hsn=line["hsn_code"],
            printed_rate=str(printed),
            rule_rate=str(rule),
            printed_tax=money(printed_tax),
            rule_tax=money(rule_tax),
            rule_pack=m.RatePackRef(
                id=pack.pack,
                version=pack.version,
                status="VERIFIED" if pack.status == "VERIFIED" else "UNVERIFIED",
                effective_from=pack.effective_from.isoformat(),
                citation=citation,
            ),
            status="closed" if closed and p.state == PassportState.CLOSED else "held",
            source=f"{doc.source or doc.original_filename} (TAX_RATE: FAIL)",
            ca_notes=[
                f"Potential reconciliation issue: invoice {number}, HSN {line['hsn_code']}, "
                f"{'+'.join(heads)} charged at {printed}%: {inr(printed_tax)}.",
                f"Rule pack {pack.pack} v{pack.version} (status {pack.status}): {rule}%, which "
                f"gives {inr(rule_tax)}.",
                "Held out of the month until the supplier issues a revised invoice or credit "
                "note; the accountant decides the treatment.",
            ],
            events=sorted(events, key=lambda e: e.at) or None,
            passport_closed=closed,
        )

    def chase_taps_log(self, ref: str) -> list[m.CaseEvent]:
        return [
            m.CaseEvent(
                at=t.on.isoformat(),
                kind="chase_opened",
                note=f"{self.name_of.get(t.by, t.by)} opened the request for a corrected bill.",
                by=t.by,
                time=t.time,
            )
            for t in self.case_taps(ref, "message_opened")
        ]

    # ---------- CA, uploads, close ----------

    def ca_flags(self) -> list[m.CaFlag]:
        stmt = select(CaFlag).where(
            CaFlag.client_id == self.client.id, CaFlag.raised_on <= self.as_of
        )
        out = []
        gone = withdrawn_flags(self.session, self.client.id, self.as_of)
        for f in self.session.exec(stmt.order_by(CaFlag.id)):
            if f.id in gone:
                continue
            found = ca_decision(self.session, f, self.as_of)
            decision = None
            if found:
                decision = m.CaFlagDecision(
                    option=found["option"],
                    note=found["note"],
                    by=self.slug_of[int(found["by"])],
                    on=found["on"],
                    time=found.get("time", ""),
                )
            out.append(
                m.CaFlag(
                    id=f.external_ref,
                    title=f.title,
                    detail=f.detail,
                    amount=money(f.amount),
                    rule_ref=f.rule_ref,
                    options=[m.CaFlagOption(id=o["id"], label=o["label"]) for o in f.options],
                    source=f.source,
                    decision=decision,
                )
            )
        return out

    def uploads(self) -> list[m.UploadRecord]:
        out = [
            m.UploadRecord(
                id=self.batch_ref(b),
                kind=b.kind,
                period=b.period,
                at=b.received_on.isoformat(),
                by=self.slug_of.get(b.received_by),
                badge=b.badge,
                file_name=b.original_filename,
                findings=b.findings,
                sha256=b.sha256,
            )
            for b in self.batches
        ]
        roadmap = []
        for u in (self.story or {}).get("uploads", []):
            if u.get("roadmap"):
                roadmap.append(m.UploadRecord(**u))
            elif u["at"] <= self.as_of.isoformat():
                out.append(m.UploadRecord(**u))
        return sorted(out, key=lambda u: u.at) + roadmap

    def close(self) -> m.MonthClose | None:
        """The month's close: only the sample story has one yet (the owner's minutes are an
        illustrative story figure; we don't measure them for anyone)."""
        close = (self.story or {}).get("close")
        if not close or close["shown_from"] > self.as_of.isoformat():
            return None
        signed = [t for t in self.taps if t.type == "signed_off"]
        sign_off = (
            m.SignOff(on=signed[-1].on.isoformat(), by=signed[-1].by)
            if signed
            else m.SignOff(**close["ca_signed_off"])
        )
        return m.MonthClose(
            closed_on=close["closed_on"],
            owner_minutes=m.Sourced[int](**close["owner_minutes"]),
            ca_signed_off=sign_off,
        )

    def latest_capture(self) -> m.Capture | None:
        refs = {self.bill_ref(doc) for doc, _ in self.documents.values()}
        story = (self.story or {}).get("latest_capture")
        if story and story["bill_id"] in refs:
            return m.Capture(**story)
        if not self.documents:
            return None
        doc, _ = max(self.documents.values(), key=lambda d: (d[0].received_on or date.min, d[0].id))
        case = next(
            (self.case_ref(p) for p, o in self.passports if o.get("document_id") == doc.id), None
        )
        return m.Capture(bill_id=self.bill_ref(doc), case_id=case)

    # ---------- the agents' month ----------

    def plan(self) -> list[m.PlanItem]:
        out = []
        for kind, due_on in self.dates.items():
            rows = [r for r in self.runs if r.kind == kind and r.period == self.period]
            done = next((r for r in rows if r.status == RunStatus.DONE), None)
            waiting = next((r for r in rows if r.status == RunStatus.WAITING_DATA), None)
            row = done or waiting
            out.append(
                m.PlanItem(
                    id=f"run-{business_id(self.client)}-{self.period}-{kind.lower()}",
                    run_kind=kind.lower(),
                    due_on=due_on.isoformat(),
                    status="done" if done else "waiting_data" if waiting else "due",
                    ran_on=row.ran_on.isoformat() if row else None,
                    summary=row.result["summary"] if row else PLAN_SUMMARIES[kind],
                    decision_ids=row.decision_ids if row else [],
                )
            )
        return out

    def feed(self) -> list[m.FeedItem]:
        items = [m.FeedItem.model_validate(i) for r in self.runs for i in r.result["feed"]]
        undone = {t.data["feed_id"]: t for t in self.taps if t.type == "step_undone"}
        for item in items:
            if t := undone.get(item.id):
                item.undone = m.Decided(by=t.by, on=t.on.isoformat(), time=t.time or "")
        listed = {self.case_ref(p) for p, _ in self.passports}
        for t in self.taps:
            # The story's own chase taps show on the case timeline, not in the feed.
            if t.assumed and t.type not in ("unknown_decided", "portal_action_recorded"):
                continue
            extra = [str(t.data[k]) for k in ("choice", "value", "option") if k in t.data]
            items.append(
                m.FeedItem(
                    id=f"f-{t.key}",
                    at=t.on.isoformat(),
                    time=t.time,
                    kind="person_acted",
                    actor=m.FeedActor(type="person", id=t.by),
                    summary=f"{self.name_of.get(t.by, t.by)}: {t.type.replace('_', ' ')}",
                    case_id=t.case_id if t.case_id in listed else None,
                    evidence_refs=[t.type, *extra],
                    level="L2",
                )
            )
        return sorted(items, key=lambda i: (i.at, i.time or ""))

    def proposals(self) -> list[m.Proposal]:
        verified, past_first = set(), set()
        for p, _ in self.passports:
            stages = self.stages(p)
            if "verified" in stages:
                verified.add(self.case_ref(p))
            if stages:
                past_first.add(self.case_ref(p))
        out = []
        for run in self.runs:
            for raw in run.result["proposals"]:
                p = m.Proposal.model_validate(raw)
                self.settle(p)
                if p.kind == "send_chase" and p.status == "pending":
                    first = p.params is None or p.params.round in (None, 1)
                    # overtaken: the bill arrived, or the first reminder's cut-off passed
                    if p.case_id in verified or (first and p.case_id in past_first):
                        continue
                out.append(p)
        return out

    def settle(self, p: m.Proposal) -> None:
        """Set a proposal's status from what people did about it."""
        found: Tap | None = None
        status = None
        for t in self.taps:
            # The story shows its first "opened" before it assumes the OK behind it, so only a
            # real opening counts as one.
            if t.assumed and t.type == "message_opened":
                continue
            named = t.data.get("proposal_id") == p.id
            if p.kind == "send_chase" and p.case_id and t.case_id == p.case_id:
                round_ = (p.params.round if p.params else None) or 1
                if t.round == round_ and t.type in ("proposal_approved", "message_opened"):
                    found, status = t, "approved"
                elif t.round == round_ and t.type == "proposal_skipped":
                    found, status = t, "skipped"
            elif p.kind == "ims_action" and t.case_id == p.case_id:
                if t.type == "unknown_decided":
                    found, status = t, "approved" if t.data["choice"] == "reject" else "skipped"
                elif t.type == "unknown_decision_undone":
                    found, status = None, None
            if named and t.type in ("proposal_approved", "message_opened", "rule_accepted"):
                found, status = t, "approved"
            elif named and t.type in ("proposal_skipped", "rule_declined"):
                found, status = t, "skipped"
            elif named and t.type == "capture_corrected" and p.question:
                found, status = t, "approved"
                p.question.answer = t.data["value"]
        if p.kind == "upload_needed" and status is None:
            self.settle_upload(p)
        if found and status:
            p.status = status
            p.decided = m.Decided(by=found.by, on=found.on.isoformat(), time=found.time or "")

    def settle_upload(self, p: m.Proposal) -> None:
        """ "Upload the 2B" is a to-do, not an approval: the file arriving settles it."""
        period = p.decision_id.split("-")[2:4]  # dc-<client>-<yyyy>-<mm>-...
        wanted = "-".join(period)
        periods = {wanted, next_period(wanted)} if len(period) == 2 else set()
        for b in self.batches:
            if (
                b.kind == ImportKind.GSTR_2B
                and b.period in periods
                and b.received_on.isoformat() >= p.at
                and (by := self.slug_of.get(b.received_by))
            ):
                p.status = "approved"
                p.decided = m.Decided(by=by, on=b.received_on.isoformat(), time="")
                return

    def learned_rules(self) -> list[m.LearnedRule]:
        def decided(user_id, on, time) -> m.Decided | None:
            if user_id is None:
                return None
            return m.Decided(by=self.slug_of[user_id], on=on.isoformat(), time=time or "")

        return [
            m.LearnedRule(
                id=learning.rule_id(r),
                version=r.version,
                title=r.title,
                scope=r.scope,
                effect=r.effect,
                changes_tax_outcome=r.changes_tax_outcome,
                status=r.status,
                proposed_on=r.proposed_on.isoformat(),
                proposed_from=r.proposed_from,
                accepted_by=decided(r.accepted_by, r.accepted_on, r.accepted_time),
                ca_approved_by=decided(r.ca_approved_by, r.ca_approved_on, r.ca_approved_time),
                source=learning.SOURCE,
            )
            for r in learning.current(self.session, self.client.id, self.as_of)
        ]

    def snapshot(self) -> m.StorySnapshot:
        return m.StorySnapshot(
            as_of=self.as_of.isoformat(),
            data_window=m.DataWindow(
                from_=self.window[0].isoformat(), to=self.window[1].isoformat()
            ),
            business=self.business(),
            people=[person(u) for u in self.users if u.slug],
            suppliers=self.supplier_list(),
            bills=self.bills(),
            month=self.month(),
            calendar=self.calendar(),
            cases=self.cases(),
            latest_capture=self.latest_capture(),
            ca_flags=self.ca_flags(),
            uploads=self.uploads(),
            close=self.close(),
            passport_id=self.story["passport_id"]
            if self.story
            else f"{business_id(self.client)}-{self.period}",
            plan=self.plan(),
            feed=self.feed(),
            proposals=self.proposals(),
            learned_rules=self.learned_rules(),
        )


def _owner_decision(tap: Tap | None) -> m.OwnerDecision | None:
    if tap is None:
        return None
    return m.OwnerDecision(
        on=tap.on.isoformat(), by=tap.by, time=tap.time, assumed=True if tap.assumed else None
    )


def _lines(ex: Extraction) -> list[m.BillLine]:
    def value(line: dict, name: str, default: str = "") -> str:
        return str((line.get(name) or {}).get("value") or default)

    out = []
    for line in (ex.fields.get("line_items") or {}).get("value") or []:
        amounts = {
            ours: money(value(line, theirs, "0"))
            for ours, theirs in (
                ("unit_price", "unit_price"),
                ("taxable", "taxable_value"),
                ("cgst", "cgst_amount"),
                ("sgst", "sgst_amount"),
                ("igst", "igst_amount"),
            )
        }
        rates = {k: value(line, k, "0") for k in ("cgst_rate", "sgst_rate", "igst_rate")}
        out.append(
            m.BillLine(
                hsn=value(line, "hsn_code"),
                description=value(line, "description"),
                quantity=value(line, "quantity"),
                unit=value(line, "unit"),
                **amounts,
                **rates,
            )
        )
    return out


def build_snapshot(
    session: Session, client: Client, as_of: date, packs: PackRegistry
) -> m.StorySnapshot:
    """`as_of` is clamped to the business's data window, as the screens' mock does."""
    return _Builder(session, client, as_of, packs).snapshot()
