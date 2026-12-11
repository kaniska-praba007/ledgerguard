"""What each run of the month does. Rules find the facts, `run_agent_step` words each one behind
the guardrails, and only then is anything changed:

  L0  a line in the feed
  L1  an internal change, applied here (a case's stage), reversible
  L2  a proposal for a person; nothing changes until they say yes (PR 5)

Reconcile (rules only) opens the cases; the steps here report and follow them up. The same case
is reported once: every feed line has a key made from what it is about.
"""

from dataclasses import dataclass, field
from datetime import date, timedelta
from decimal import Decimal
from typing import Any

from sqlmodel import Session, select

from app.agents import slots as slot_names
from app.agents.budget import AgentSettings, RunBudget
from app.agents.labels import label as fact_label
from app.agents.orchestrator import StepOutcome, run_agent_step
from app.agents.prompts import load_library
from app.agents.record import last_card_hash, record_step
from app.agents.registry import load_registry
from app.api.models.story import FeedItem, Proposal
from app.audit.chain import append_event
from app.dates import day_text as dmy
from app.db.enums import ActorType, AuditEventType, ImportKind, PackStatus, PassportState, Role
from app.db.models import (
    AuditEvent,
    Client,
    ImportBatch,
    Passport,
    ReturnRecord,
    Supplier,
    User,
)
from app.passports.bills import InvoiceBill, government_batches, invoice_bills
from app.passports.month import build_month
from app.passports.reconcile import Reconciled, reconcile
from app.rules.base import TOLERANCES, money_of
from app.rules.packs import PackRegistry
from app.rules.timing import day_after_period, first_day, next_period
from app.runtime.port import AgentRuntime, DraftFacts, StepTask

SCHEDULE_PACK = "ops.agent_schedule"
TIMING_PACK = "gst.timing_windows"
MONTHS = (
    "January February March April May June July August September October November December"
).split()
READ_TOOL = {
    "matcher": "read_case",
    "chaser": "read_case",
    "kaaval": "read_cases",
    "explainer": "read_figures",
}


def inr(value: Decimal) -> str:
    """₹1,41,600 (Indian grouping); paise only when there are any."""
    whole, _, paise = f"{abs(value):.2f}".partition(".")
    head, tail = whole[:-3], whole[-3:]
    groups = []
    while head:
        groups.insert(0, head[-2:])
        head = head[:-2]
    text = ",".join([*groups, tail])
    if paise != "00":
        text = f"{text}.{paise}"
    return f"{'-' if value < 0 else ''}₹{text}"


def possessive(name: str) -> str:
    """Nandi Paint Distributors' filing; Ramesh's list."""
    return f"{name}'" if name.endswith(("s", "S")) else f"{name}'s"


def month_label(period: str) -> str:
    return f"{MONTHS[int(period[5:]) - 1]} {period[:4]}"


@dataclass(frozen=True)
class Needs:
    """The file a run is waiting for."""

    kinds: tuple[str, ...]
    period: str


@dataclass
class RunOutput:
    summary: str = ""
    needs: Needs | None = None  # set: the run could not do its job yet
    feed: list[dict[str, Any]] = field(default_factory=list)
    proposals: list[dict[str, Any]] = field(default_factory=list)
    decision_ids: list[str] = field(default_factory=list)


@dataclass
class ChaseTarget:
    passport: Passport
    bill: InvoiceBill
    supplier: Supplier


class Ctx:
    def __init__(
        self,
        session: Session,
        client: Client,
        period: str,
        run_kind: str,
        day: date,
        *,
        packs: PackRegistry,
        settings: AgentSettings,
        budget: RunBudget,
        runtime: AgentRuntime,
        tag: str,
        reported: set[str],
    ) -> None:
        self.session, self.client, self.period = session, client, period
        self.run_kind, self.day = run_kind, day
        self.packs, self.settings, self.budget, self.runtime = packs, settings, budget, runtime
        self.prefix = f"dc-{client.id}-{period}-{run_kind.lower()}-{day:%Y%m%d}{tag}"
        self.reported = reported  # feed keys earlier runs have already written
        self.out = RunOutput()
        on = packs.settings_date()
        self.schedule = packs.resolve(SCHEDULE_PACK, first_day(period), evaluated_on=on)
        self.windows = packs.resolve(TIMING_PACK, first_day(period), evaluated_on=on)
        self.tolerances = packs.resolve(TOLERANCES, on, evaluated_on=on)
        self._reconciled: Reconciled | None = None
        self._bills: dict[int, InvoiceBill] | None = None

    # ---------- reading ----------

    @property
    def reconciled(self) -> Reconciled:
        if self._reconciled is None:
            self._reconciled = reconcile(
                self.session,
                self.client,
                self.period,
                self.day,
                self.packs,
                actor_type=ActorType.AGENT,
                actor_id="agent:matcher",
            )
        return self._reconciled

    @property
    def bills(self) -> dict[int, InvoiceBill]:
        if self._bills is None:
            found, _ = invoice_bills(
                self.session, self.client.id, self.day, self.packs, self.packs.settings_date()
            )
            self._bills = {b.entry.id: b for b in found}
        return self._bills

    def lists(self) -> dict[str, ImportBatch]:
        return government_batches(
            self.session, self.client.id, self.day, next_period(self.period, 2)
        )

    def fresh_list(self, period: str, kinds: tuple[str, ...]) -> ImportBatch | None:
        """The government list for `period`, if it is of a wanted kind and not stale (NS-31)."""
        batch = self.lists().get(period)
        limit = timedelta(days=int(self.schedule.value["list_stale_after_days"]))
        if batch is None or batch.kind not in kinds or self.day - batch.as_of > limit:
            return None
        return batch

    def person(self, role: Role) -> User | None:
        stmt = select(User).where(User.client_id == self.client.id, User.role == role.value)
        return self.session.exec(stmt.order_by(User.id)).first()

    def suppliers(self) -> list[Supplier]:
        stmt = select(Supplier).where(Supplier.client_id == self.client.id)
        return list(self.session.exec(stmt.order_by(Supplier.id)))

    def cases(self, subject_prefix: str) -> list[Passport]:
        """Open cases of this period, of one sort, that had been opened by the run's date."""
        stmt = select(Passport).where(
            Passport.client_id == self.client.id, Passport.period == self.period
        )
        found = []
        for p in self.session.exec(stmt.order_by(Passport.id)):
            if not (p.subject_ref or "").startswith(subject_prefix):
                continue
            if p.state == PassportState.CLOSED:
                continue
            opened = self.session.exec(
                select(AuditEvent).where(
                    AuditEvent.chain_id == p.ref,
                    AuditEvent.event_type == AuditEventType.CASE_OPENED,
                )
            ).first()
            if opened is not None and opened.payload["as_of"] <= self.day.isoformat():
                found.append(p)
        return found

    def chase_targets(self, cutoff: date) -> list[ChaseTarget]:
        """Bills still not on the government record whose supplier had to report them by
        `cutoff`."""
        found_since = {p.id for p in self.reconciled.found_since}
        by_gstin = {s.gstin.upper(): s for s in self.suppliers()}
        targets = []
        for p in self.cases("2b:bill:"):
            bill = self.bills.get(int(p.subject_ref.rsplit(":", 1)[1]))
            if bill is None or p.id in found_since:
                continue
            supplier = by_gstin.get(bill.entry.gstin)
            expected = p.expected_by  # set only while the bill is not late yet
            if supplier is None or (expected is not None and expected > cutoff):
                continue
            targets.append(ChaseTarget(p, bill, supplier))
        return targets

    def cutoff(self, period: str) -> date:
        day = self.windows.value["gstr1_due_date"]["monthly_day_of_following_month"]
        return day_after_period(period, day)

    # ---------- doing ----------

    def step(
        self,
        agent_id: str,
        prompt_id: str,
        action: str,
        *,
        values: dict[str, str],
        facts: DraftFacts,
        reason: str,
        about: str,
        lang: str = "en",
        passport: Passport | None = None,
        params: dict[str, Any] | None = None,
        amount: Decimal | None = None,
        untrusted: dict[str, str] | None = None,
        versions: dict[str, int] | None = None,
        phrases: dict[str, str] | None = None,
    ) -> StepOutcome:
        """Run one step behind the guardrails and store its card. `amount` is the rupee figure
        the step is about, from the rules; it goes in the audit event."""
        decision_id = f"{self.prefix}-{len(self.out.decision_ids) + 1}"
        prompt = load_library()[prompt_id]
        writes = prompt.uses_model and not prompt.reads_claims
        task = StepTask(
            agent_id=agent_id,
            prompt_id=prompt_id,
            lang=lang,
            action=action,
            evidence={about: tuple(values.values())},
            sources={READ_TOOL[agent_id]: values},
            claims=((reason, (about,)),),
            facts=facts,
            pack_versions={
                self.tolerances.pack: self.tolerances.version,
                self.windows.pack: self.windows.version,
                self.schedule.pack: self.schedule.version,
                **(versions or {}),  # a learned rule the step used
            },
            passport_id=passport.id if passport else None,
            params=params,
            untrusted=untrusted or {},
            # a model words it with names; code fills the values (or `phrases`) in
            slots={**values, **(phrases or {})} if writes else {},
            required_slots=slot_names.REQUIRED.get(prompt_id, ()) if writes else (),
        )
        outcome = run_agent_step(
            self.runtime,
            task,
            decision_id=decision_id,
            client_id=self.client.id,
            period=self.period,
            run_kind=self.run_kind,
            as_of=self.day,
            packs=self.packs,
            settings=self.settings,
            budget=self.budget,
            prev_card_hash=last_card_hash(self.session, self.client.id, self.period),
            is_sample=self.client.is_sample,
        )
        record_step(
            self.session,
            outcome,
            client_id=self.client.id,
            period=self.period,
            run_kind=self.run_kind,
            settings=self.settings,
            extra={"amount": None if amount is None else f"{amount:.2f}", "lang": task.lang},
        )
        self.out.decision_ids.append(decision_id)
        return outcome

    def note(
        self,
        agent_id: str,
        action: str,
        note: str,
        *,
        reason: str,
        about: str,
        facts: DraftFacts | None = None,
        passport: Passport | None = None,
        amount: Decimal | None = None,
        versions: dict[str, int] | None = None,
    ) -> StepOutcome:
        """A step whose words are written here, from rule results. No model."""
        return self.step(
            agent_id,
            f"p-{agent_id}-note-01",
            action,
            values={"note": note},
            facts=facts or DraftFacts(),
            reason=reason,
            about=about,
            passport=passport,
            amount=amount,
            versions=versions,
        )

    def feed(
        self,
        key: str,
        outcome: StepOutcome,
        kind: str,
        summary: str,
        *,
        passport: Passport | None = None,
        evidence: list[str] | None = None,
        params: dict[str, Any] | None = None,
        rule_id: str | None = None,
    ) -> None:
        if outcome.card is None:
            summary = outcome.summary
        agent = load_registry().agent(outcome.agent_id)
        item = FeedItem(
            id=f"f-{self.client.id}-{key}",
            at=self.day.isoformat(),
            kind=kind,
            actor={"type": "agent", "id": agent.card_agent},
            summary=summary,
            case_id=case_id(passport) if passport else None,
            decision_id=outcome.decision_id if outcome.card else None,
            evidence_refs=evidence or [],
            level=outcome.level,
            params=params,
            rule_id=rule_id,
        )
        self.out.feed.append(item.model_dump(mode="json", by_alias=True))

    def propose(
        self,
        outcome: StepOutcome,
        kind: str,
        why: str,
        *,
        approvers: list[str],
        passport: Passport | None = None,
        draft: dict[str, Any] | None = None,
        question: dict[str, Any] | None = None,
        params: dict[str, Any] | None = None,
        rule_id: str | None = None,
    ) -> None:
        if outcome.card is None or outcome.status != "done":
            return
        proposal = Proposal(
            id=f"prop-{outcome.decision_id}",
            at=self.day.isoformat(),
            agent=outcome.card["agent"],
            kind=kind,
            case_id=case_id(passport) if passport else None,
            rule_id=rule_id,
            why=why,
            decision_id=outcome.decision_id,
            draft=draft,
            approver_roles=approvers,
            status="pending",
            question=question,
            params=params,
        )
        self.out.proposals.append(proposal.model_dump(mode="json", by_alias=True))

    def new(self, key: str) -> bool:
        return f"f-{self.client.id}-{key}" not in self.reported

    def stage(
        self, passport: Passport, stage: str, outcome: StepOutcome, state: str | None = None
    ) -> None:
        """An L1 change to a case: its stage, and its passport state when `state` is given."""
        if outcome.effect != "apply":
            return
        payload = {
            "stage": stage,
            "on": self.day,
            "from_state": passport.state,
            "to_state": state or passport.state,
            "decision_id": outcome.decision_id,
        }
        if state:
            passport.state = state
            self.session.add(passport)
        append_event(
            self.session,
            chain_id=passport.ref,
            client_id=self.client.id,
            event_type=AuditEventType.CASE_STAGE_CHANGED,
            actor_type=ActorType.AGENT,
            actor_id=f"agent:{outcome.agent_id}",
            payload=payload,
        )
        self.session.flush()

    def stage_of(self, passport: Passport) -> str | None:
        stmt = (
            select(AuditEvent)
            .where(
                AuditEvent.chain_id == passport.ref,
                AuditEvent.event_type == AuditEventType.CASE_STAGE_CHANGED,
            )
            .order_by(AuditEvent.seq.desc())
        )
        last = self.session.exec(stmt).first()
        return last.payload["stage"] if last else None


def case_id(passport: Passport) -> str:
    return passport.external_ref or passport.ref


def bill_id(bill: InvoiceBill) -> str:
    return bill.document.external_ref or f"doc-{bill.document.id}"


def _amount(bill: InvoiceBill, name: str) -> Decimal:
    return money_of(bill.extraction.fields.get(name)) or Decimal(0)


def _bill_tax(bill: InvoiceBill) -> tuple[str, Decimal]:
    """("IGST", amount) or ("CGST+SGST", amount)."""
    igst = _amount(bill, "igst_amount")
    if igst:
        return "IGST", igst
    return "CGST+SGST", _amount(bill, "cgst_amount") + _amount(bill, "sgst_amount")


def _printed(bill: InvoiceBill, name: str) -> str:
    return str((bill.extraction.fields.get(name) or {}).get("value") or "")


# ---------------------------------------------------------------- what every list read reports


def _report_missing(ctx: Ctx) -> int:
    count = 0
    for t in ctx.chase_targets(ctx.cutoff(ctx.period)):
        key = f"missing-{t.passport.ref}"
        if not ctx.new(key):
            continue
        number, name = t.bill.entry.number, t.supplier.name
        line = f"Bill {number} from {name} is not in the government list yet."
        outcome = ctx.note(
            "matcher",
            "OPEN_PASSPORT",
            line,
            reason="The bill was matched against the government list and no record fits it.",
            about=f"case:{case_id(t.passport)}",
            amount=_bill_tax(t.bill)[1],
            facts=DraftFacts(bill_numbers=(number,), names=(name,)),
            passport=t.passport,
        )
        _, tax = _bill_tax(t.bill)
        ctx.feed(
            key,
            outcome,
            "mismatch_found",
            line,
            passport=t.passport,
            evidence=[bill_id(t.bill)],
            params={"bill_id": bill_id(t.bill), "supplier_id": t.supplier.slug,
                    "amount": f"{tax:.2f}"},
        )  # fmt: skip
        count += 1
    return count


def _report_rates(ctx: Ctx) -> int:
    count = 0
    for p in ctx.cases("rate:bill:"):
        bill = ctx.bills.get(int(p.subject_ref.rsplit(":", 1)[1]))
        key = f"rate-{p.ref}"
        if bill is None or not ctx.new(key):
            continue
        number = bill.entry.number
        line = f"Bill {number}: the rate on the bill differs from the rate list. Held for review."
        outcome = ctx.note(
            "matcher",
            "OPEN_PASSPORT",
            line,
            reason="The tax rate rule failed on this bill.",
            about=f"case:{case_id(p)}",
            facts=DraftFacts(bill_numbers=(number,)),
            passport=p,
        )
        ctx.feed(key, outcome, "mismatch_found", line, passport=p, evidence=[bill_id(bill)],
                 params={"bill_id": bill_id(bill)})  # fmt: skip
        count += 1
    return count


def _report_unknown(ctx: Ctx) -> int:
    """A government record with no bill. Rejecting it or keeping it is the owner's call (L2)."""
    count = 0
    stmt = select(ReturnRecord).join(ImportBatch).where(ImportBatch.client_id == ctx.client.id)
    records = {r.id: r for r in ctx.session.exec(stmt)}
    for p in ctx.cases("2b:record:"):
        key = f"unknown-{p.ref}"
        if not ctx.new(key):
            continue
        _, _, gstin, number_key, day = p.subject_ref.split(":", 4)
        record = next(
            (
                r
                for r in records.values()
                if r.supplier_gstin == gstin
                and r.invoice_no_normalised == number_key
                and r.invoice_date.isoformat() == day
            ),
            None,
        )
        if record is None:
            continue
        who = record.trade_name or gstin
        tax = record.igst + record.cgst + record.sgst
        line = f"A record from {who} with tax {inr(tax)} has no bill in your books."
        facts = DraftFacts(money=(str(tax),), names=(who,), gstins=(gstin,))
        outcome = ctx.note(
            "matcher",
            "SUGGEST_IMS_ACTION",
            line,
            reason="No bill matches this record. A person decides to reject it or keep it.",
            about=f"case:{case_id(p)}",
            amount=tax,
            facts=facts,
            passport=p,
        )
        params = {"amount": f"{tax:.2f}"}
        ctx.feed(key, outcome, "mismatch_found", line, passport=p,
                 evidence=[f"record-{record.invoice_no}"], params=params)  # fmt: skip
        ctx.propose(
            outcome,
            "ims_action",
            "No bill in the books for this record; suggest reject. If nobody acts, it counts as "
            "accepted.",
            approvers=["owner"],
            passport=p,
            params=params,
        )
        count += 1
    return count


def _report_gstin(ctx: Ctx) -> int:
    """A bill whose printed supplier GSTIN fails its check. The bookkeeper confirms it first;
    only their "printed wrong" gets a request to the supplier drafted (corrected_bill_request)."""
    count = 0
    bookkeeper = ctx.person(Role.BOOKKEEPER)
    for p in ctx.cases("gstin:bill:"):
        document_id = int(p.subject_ref.rsplit(":", 1)[1])
        bill = ctx.bills.get(document_id)
        key = f"gstin-{document_id}"
        if bill is None or not ctx.new(key):
            continue
        number, gstin = bill.entry.number, bill.entry.gstin
        name = _printed(bill, "supplier_name") or gstin
        values = {"bill_no": number, "supplier_name": name, "printed_gstin": gstin}
        outcome = ctx.step(
            "matcher",
            "p-bookkeeper-gstin-01",
            "ASK_BOOKKEEPER",
            values=values,
            facts=DraftFacts(bill_numbers=(number,), gstins=(gstin,), names=(name,)),
            reason="The supplier GSTIN on this bill fails its check.",
            about=f"bill:{bill_id(bill)}",
            lang=bookkeeper.lang if bookkeeper else "en",
            passport=p,
        )
        why = (
            f"Bill {number} ({name}): the printed supplier GSTIN fails its check. Is it printed "
            "wrong on the bill, or was it read wrong?"
        )
        params = {"bill_id": bill_id(bill)}
        ctx.feed(key, outcome, "mismatch_found", why, evidence=[bill_id(bill)], params=params)
        ctx.propose(
            outcome,
            "confirm_reading",
            why,
            approvers=["bookkeeper"],
            question={
                "bill_id": bill_id(bill),
                "field": "supplier_gstin",
                "options": ["printed_wrong", "read_wrong"],
            },
            params=params,
        )
        count += 1
    return count


def ask_match(ctx: Ctx, bill: InvoiceBill, record: ReturnRecord, key: str) -> None:
    """Is this record the same purchase as the bill? One question, two answers."""
    owner = ctx.person(Role.OWNER)
    total = record.taxable + record.igst + record.cgst + record.sgst
    values = {
        "record_no": record.invoice_no,
        "record_date": dmy(record.invoice_date),
        "record_total": inr(total),
        "bill_no": bill.entry.number,
        "bill_date": dmy(bill.entry.day),
    }
    facts = DraftFacts(
        money=(str(total),),
        bill_numbers=(record.invoice_no, bill.entry.number),
        dates=(record.invoice_date.isoformat(), bill.entry.day.isoformat()),
    )
    outcome = ctx.step(
        "matcher",
        "p-candidate-match-01",
        "ASK_OWNER",
        values=values,
        facts=facts,
        reason="The record is close to this bill but the rules cannot say it is the same.",
        about=f"bill:{bill_id(bill)}",
        lang=owner.lang if owner else "en",
    )
    why = f"Is record {record.invoice_no} the same purchase as bill {bill.entry.number}?"
    ctx.feed(key, outcome, "mismatch_found", why, evidence=[bill_id(bill)],
             params={"bill_id": bill_id(bill)})  # fmt: skip
    ctx.propose(
        outcome,
        "confirm_match",
        why,
        approvers=["owner", "bookkeeper"],
        question={
            "bill_id": bill_id(bill),
            "field": f"return_record:{record.id}",
            "options": ["same", "different"],
        },
    )


def _report_candidates(ctx: Ctx) -> int:
    """A record that might be a bill: use a rule this business accepted, else ask."""
    from app.passports import ca_routing, learning  # both build on this module

    count = ca_routing.apply_rules(ctx)
    applied: set[int] = set()
    for pair in ctx.reconciled.candidates:
        bill = ctx.bills.get(pair.bill.id)
        if bill is None or pair.bill.id in applied:
            continue
        if learning.apply(ctx, pair):
            applied.add(pair.bill.id)
            count += 1
    for pair in ctx.reconciled.candidates:
        bill = ctx.bills.get(pair.bill.id)
        record = ctx.session.get(ReturnRecord, pair.record.id)
        key = f"candidate-{pair.bill.id}-{record.invoice_no_normalised}"
        if bill is None or pair.bill.id in applied or not ctx.new(key):
            continue
        ask_match(ctx, bill, record, key)
        count += 1
    return count


def _report_all(ctx: Ctx) -> int:
    return sum(
        report(ctx)
        for report in (
            _report_missing,
            _report_rates,
            _report_unknown,
            _report_gstin,
            _report_candidates,
        )
    )


def _ask_for_list(ctx: Ctx, needs: Needs) -> None:
    """Remind the bookkeeper, in the feed and as a proposal (S2 plan, decision 4)."""
    bookkeeper = ctx.person(Role.BOOKKEEPER)
    label = month_label(needs.period)
    if ImportKind.GSTR_2B in needs.kinds and len(needs.kinds) == 1:
        outcome = ctx.step(
            "kaaval",
            "p-upload-nudge-01",
            "SEND_REMINDER",
            values={"month_label": label},
            facts=DraftFacts(names=(label,)),
            reason="The government list this run needs has not been uploaded.",
            about=f"period:{needs.period}",
            lang=bookkeeper.lang if bookkeeper else "en",
        )
        summary = f"The GSTR-2B for {label} has not been uploaded yet."
    else:
        summary = "A recent government list has not been uploaded yet."
        outcome = ctx.note(
            "kaaval",
            "SEND_REMINDER",
            summary,
            reason="The government list this run needs has not been uploaded.",
            about=f"period:{needs.period}",
        )
    ctx.feed(f"upload-{ctx.run_kind.lower()}-{needs.period}", outcome, "reminder", summary)
    if outcome.card is not None and outcome.status == "done":
        ctx.out.proposals.append(
            Proposal(
                id=f"prop-{outcome.decision_id}",
                at=ctx.day.isoformat(),
                agent="WATCHER",
                kind="upload_needed",
                why=summary,
                decision_id=outcome.decision_id,
                approver_roles=["bookkeeper"],
                status="pending",
            ).model_dump(mode="json", by_alias=True)
        )


def _wait(ctx: Ctx, kinds: tuple[ImportKind, ...], period: str) -> RunOutput:
    ctx.out.needs = Needs(tuple(k.value for k in kinds), period)
    _ask_for_list(ctx, ctx.out.needs)
    ctx.out.summary = f"Waiting for the government list for {month_label(period)}."
    return ctx.out


ANY_LIST = (ImportKind.IMS_2A_VIEW, ImportKind.GSTR_2B)
FINAL_LIST = (ImportKind.GSTR_2B,)


# ---------------------------------------------------------------- the runs


def ims_check(ctx: Ctx) -> RunOutput:
    if ctx.fresh_list(ctx.period, ANY_LIST) is None:
        return _wait(ctx, ANY_LIST, ctx.period)
    matched = len(ctx.reconciled.matched)
    line = f"Matched {matched} bills with the government list."
    outcome = ctx.note(
        "matcher",
        "NO_ACTION",
        line,
        reason="The bills were matched against the government list by the matching rules.",
        about=f"period:{ctx.period}",
        facts=DraftFacts(numbers=(str(matched),)),
    )
    ctx.feed(f"matched-{ctx.period}", outcome, "returns_matched", line,
             params={"count": matched})  # fmt: skip
    found = _report_all(ctx)
    ctx.out.summary = f"Matched {matched} bills; {found} things to look at."
    return ctx.out


def import_check(ctx: Ctx) -> RunOutput:
    found = _report_all(ctx) if ctx.reconciled.has_records else 0
    ctx.out.summary = f"A government list arrived; {found} new things to look at."
    return ctx.out


def _draft(ctx: Ctx, t: ChaseTarget, round_: int, cutoff: date) -> None:
    owner = ctx.person(Role.OWNER)
    bill, supplier = t.bill, t.supplier
    number = bill.entry.number
    total = _amount(bill, "total_value")
    head, tax = _bill_tax(bill)
    owner_name = owner.name if owner else ctx.client.name
    town = ctx.client.town or ""
    values = {
        "owner_name": owner_name,
        "business_name": ctx.client.name,
        "town": town,
        "bill_no": number,
        "bill_date": dmy(bill.entry.day),
        "bill_total": inr(total),
        "tax_head": head,
        "tax": inr(tax),
        "our_gstin": ctx.client.gstin or "",
        "cutoff_date": dmy(cutoff),
    }
    facts = DraftFacts(
        money=(str(total), str(tax)),
        bill_numbers=(number,),
        gstins=(ctx.client.gstin or "",),
        dates=(bill.entry.day.isoformat(), cutoff.isoformat()),
        names=(owner_name, ctx.client.name, town, supplier.name),
    )
    prompt = f"p-chase-r{round_}-01"
    outcome = ctx.step(
        "chaser",
        prompt,
        "DRAFT_SUPPLIER_QUERY",
        values=values,
        facts=facts,
        reason="The bill is not in the government list, and the supplier can still add it.",
        about=f"case:{case_id(t.passport)}",
        amount=tax,
        lang=supplier.lang or "en",
        passport=t.passport,
    )
    again = "second " if round_ == 2 else ""
    summary = f"Drafted a {again}reminder to {supplier.name} for bill {number}."
    params = {
        "bill_id": bill_id(bill),
        "supplier_id": supplier.slug,
        "amount": f"{tax:.2f}",
        "date": cutoff.isoformat(),
        "round": round_,
    }
    ctx.feed(f"draft{round_}-{t.passport.ref}", outcome, "message_drafted", summary,
             passport=t.passport, evidence=[bill_id(bill)], params=params)  # fmt: skip
    ctx.propose(
        outcome,
        "send_chase",
        f"Bill {number} is not in {possessive(supplier.name)} filing; "
        f"the cut-off is {dmy(cutoff)}.",
        approvers=["owner"],
        passport=t.passport,
        draft=_draft_of(outcome, prompt, supplier.lang),
        params=params,
    )


def _draft_of(outcome: StepOutcome, prompt: str, lang: str | None) -> dict[str, Any] | None:
    if outcome.output is None:
        return None
    lang = lang if lang in ("ta", "kn", "hi", "en") else "en"
    return {
        "lang": lang,
        "text": outcome.output["text"],
        "fact_line": outcome.fact_line or "",
        "template_id": f"{prompt}.{lang}",
        **({"ai_written": outcome.ai_written} if outcome.ai_written else {}),
    }


def corrected_bill_request(ctx: Ctx, passport: Passport) -> bool:
    """The bookkeeper confirmed the GSTIN is printed wrong: ask the supplier for a corrected
    bill. A draft for the owner (L2); nothing is sent until they say so."""
    document_id = int(passport.subject_ref.rsplit(":", 1)[1])
    bill = ctx.bills.get(document_id)
    if bill is None:
        return False
    by_name = {s.name.casefold(): s for s in ctx.suppliers()}
    supplier = by_name.get(_printed(bill, "supplier_name").casefold())
    key = f"corrected-{document_id}"
    if supplier is None or not ctx.new(key):
        return False
    owner = ctx.person(Role.OWNER)
    number, printed = bill.entry.number, bill.entry.gstin
    owner_name = owner.name if owner else ctx.client.name
    town = ctx.client.town or ""
    values = {
        "owner_name": owner_name,
        "business_name": ctx.client.name,
        "town": town,
        "bill_no": number,
        "bill_date": dmy(bill.entry.day),
        "printed_gstin": printed,
        "supplier_gstin": supplier.gstin,
        "our_gstin": ctx.client.gstin or "",
    }
    outcome = ctx.step(
        "chaser",
        "p-corrected-bill-01",
        "DRAFT_SUPPLIER_QUERY",
        values=values,
        facts=DraftFacts(
            bill_numbers=(number,),
            gstins=(printed, supplier.gstin, ctx.client.gstin or ""),
            dates=(bill.entry.day.isoformat(),),
            names=(owner_name, ctx.client.name, town, supplier.name),
        ),
        reason="The supplier GSTIN printed on this bill fails its check.",
        about=f"bill:{bill_id(bill)}",
        lang=supplier.lang or "en",
        passport=passport,
    )
    summary = f"Drafted a request to {supplier.name} for a corrected bill {number}."
    params = {"bill_id": bill_id(bill), "supplier_id": supplier.slug, "round": 1}
    ctx.feed(key, outcome, "message_drafted", summary, evidence=[bill_id(bill)], params=params)
    ctx.propose(
        outcome,
        "send_chase",
        f"The GSTIN on bill {number} fails its check.",
        approvers=["owner"],
        draft=_draft_of(outcome, "p-corrected-bill-01", supplier.lang),
        params=params,
    )
    return True


def _rate_requests(ctx: Ctx) -> int:
    """A bill held because its rate differs: ask the supplier for a corrected bill or credit
    note (L2). The bill stays held; the CA decides the treatment."""
    count = 0
    owner = ctx.person(Role.OWNER)
    by_gstin = {s.gstin.upper(): s for s in ctx.suppliers()}
    for p in ctx.cases("rate:bill:"):
        bill = ctx.bills.get(int(p.subject_ref.rsplit(":", 1)[1]))
        key = f"ratedraft-{p.ref}"
        supplier = by_gstin.get(bill.entry.gstin) if bill else None
        if supplier is None or not ctx.new(key):
            continue
        opened = (
            ctx.session.exec(
                select(AuditEvent).where(
                    AuditEvent.chain_id == p.ref,
                    AuditEvent.event_type == AuditEventType.CASE_OPENED,
                )
            )
            .one()
            .payload
        )
        line = opened["lines"][0]
        printed = sum(Decimal(v) for v in line["printed_rate_percent"].values())
        rule = sum(Decimal(v) for v in line["rate_percent"].values())
        pack_ref = next(r for r in opened["pack_refs"] if r["id"].startswith("gst.tax_rates"))
        since = next(
            x for x in ctx.packs.versions(pack_ref["id"]) if x.version == pack_ref["version"]
        ).effective_from
        items = (bill.extraction.fields.get("line_items") or {}).get("value") or []
        index = int(line.get("line") or 1) - 1
        described = items[index].get("description") if index < len(items) else None
        item = str((described or {}).get("value") or "item")
        owner_name = owner.name if owner else ctx.client.name
        town = ctx.client.town or ""
        number = bill.entry.number
        values = {
            "owner_name": owner_name,
            "business_name": ctx.client.name,
            "town": town,
            "bill_no": number,
            "bill_date": dmy(bill.entry.day),
            "hsn": line["hsn_code"],
            "item": item,
            "printed_rate": str(printed),
            "rule_rate": str(rule),
            "since_date": dmy(since),
            "our_gstin": ctx.client.gstin or "",
        }
        outcome = ctx.step(
            "chaser",
            "p-corrected-bill-02",
            "DRAFT_SUPPLIER_QUERY",
            values=values,
            facts=DraftFacts(
                bill_numbers=(number,),
                gstins=(ctx.client.gstin or "",),
                dates=(bill.entry.day.isoformat(), since.isoformat()),
                numbers=(line["hsn_code"], str(printed), str(rule)),
                names=(owner_name, ctx.client.name, town, supplier.name, item),
            ),
            reason="The tax rate rule failed on this bill.",
            about=f"case:{case_id(p)}",
            lang=supplier.lang or "en",
            passport=p,
        )
        summary = f"Drafted a request to {supplier.name} for a corrected bill {number}."
        params = {"bill_id": bill_id(bill), "supplier_id": supplier.slug, "round": 1}
        ctx.feed(key, outcome, "message_drafted", summary, passport=p,
                 evidence=[bill_id(bill)], params=params)  # fmt: skip
        ctx.propose(
            outcome,
            "send_chase",
            f"The rate on bill {number} differs from the rate list.",
            approvers=["owner"],
            passport=p,
            draft=_draft_of(outcome, "p-corrected-bill-02", supplier.lang),
            params=params,
        )
        count += 1
    return count


def chase(ctx: Ctx) -> RunOutput:
    if ctx.fresh_list(ctx.period, ANY_LIST) is None:
        return _wait(ctx, ANY_LIST, ctx.period)
    cutoff = ctx.cutoff(ctx.period)
    if ctx.day > cutoff:  # too late for the first reminder to help
        ctx.out.summary = "The supplier cut-off has passed; no first reminder was drafted."
        return ctx.out
    targets = [t for t in ctx.chase_targets(cutoff) if ctx.new(f"draft1-{t.passport.ref}")]
    for t in targets:
        _draft(ctx, t, 1, cutoff)
    count = len(targets) + _rate_requests(ctx)
    ctx.out.summary = f"Drafted {count} messages for the owner to check."
    return ctx.out


def cutoff_check(ctx: Ctx) -> RunOutput:
    """The supplier cut-off: what is still absent was missed."""
    if ctx.fresh_list(ctx.period, ANY_LIST) is None:
        return _wait(ctx, ANY_LIST, ctx.period)
    cutoff = ctx.cutoff(ctx.period)
    next_cutoff = ctx.cutoff(next_period(ctx.period))
    missed = 0
    for t in ctx.chase_targets(cutoff):
        if ctx.stage_of(t.passport) is not None:
            continue
        number, name = t.bill.entry.number, t.supplier.name
        _, tax = _bill_tax(t.bill)
        line = f"{name} missed the cut-off for bill {number}: {inr(tax)} moves to the next return."
        outcome = ctx.note(
            "kaaval",
            "UPDATE_CASE_STAGE",
            line,
            reason="The cut-off date has come and the bill is still not in the government list.",
            about=f"case:{case_id(t.passport)}",
            amount=tax,
            facts=DraftFacts(money=(str(tax),), bill_numbers=(number,), names=(name,)),
            passport=t.passport,
        )
        ctx.stage(t.passport, "missed", outcome)
        ctx.feed(
            f"missed-{t.passport.ref}",
            outcome,
            "figures_updated",
            line,
            passport=t.passport,
            evidence=[bill_id(t.bill)],
            params={"bill_id": bill_id(t.bill), "supplier_id": t.supplier.slug,
                    "amount": f"{tax:.2f}", "date": next_cutoff.isoformat()},
        )  # fmt: skip
        _draft(ctx, t, 2, next_cutoff)
        missed += 1
    ctx.out.summary = f"Supplier cut-off checked: {missed} bills missed it."
    return ctx.out


def gov_list(ctx: Ctx) -> RunOutput:
    """The GSTR-2B: the month's figures become final."""
    if ctx.fresh_list(ctx.period, FINAL_LIST) is None:
        return _wait(ctx, FINAL_LIST, ctx.period)
    targets = ctx.chase_targets(ctx.cutoff(ctx.period))  # reconciles first
    month = build_month(ctx.session, ctx.client, ctx.period, ctx.day, ctx.packs)
    to_pay = month.to_pay.value
    line = f"The figures for this month are final. Tax to pay: {inr(to_pay)}."
    outcome = ctx.note(
        "kaaval",
        "NO_ACTION",
        line,
        reason="The final government statement has arrived and the figures come from it.",
        about=f"period:{ctx.period}",
        amount=to_pay,
        facts=DraftFacts(money=(str(to_pay),)),
    )
    ctx.feed(f"final-{ctx.period}", outcome, "figures_updated", line,
             params={"amount": f"{to_pay:.2f}"})  # fmt: skip
    carried = 0
    for t in targets:
        if ctx.stage_of(t.passport) == "carried":
            continue
        number = t.bill.entry.number
        _, tax = _bill_tax(t.bill)
        line = f"Bill {number} is not in the GSTR-2B: {inr(tax)} is carried to the next month."
        outcome = ctx.note(
            "kaaval",
            "UPDATE_CASE_STAGE",
            line,
            reason="The final government statement does not list this bill.",
            about=f"case:{case_id(t.passport)}",
            amount=tax,
            facts=DraftFacts(money=(str(tax),), bill_numbers=(number,)),
            passport=t.passport,
        )
        ctx.stage(t.passport, "carried", outcome)
        ctx.feed(f"carried-{t.passport.ref}", outcome, "figures_updated", line,
                 passport=t.passport, evidence=[bill_id(t.bill)],
                 params={"bill_id": bill_id(t.bill), "amount": f"{tax:.2f}"})  # fmt: skip
        carried += 1
    _report_all(ctx)
    from app.passports import ca_routing

    ca_routing.ask_use(ctx)
    ctx.out.summary = f"GSTR-2B read: figures final, {carried} bills carried forward."
    return ctx.out


def deposit(ctx: Ctx) -> RunOutput:
    """The 20th: the owner's summary, and a note for the CA on each bill still missing."""
    if ctx.fresh_list(ctx.period, FINAL_LIST) is None:
        return _wait(ctx, FINAL_LIST, ctx.period)
    owner = ctx.person(Role.OWNER)
    targets = ctx.chase_targets(ctx.cutoff(ctx.period))
    month = build_month(ctx.session, ctx.client, ctx.period, ctx.day, ctx.packs)
    figures = {
        "tax_collected": month.tax_collected.value,
        "credit_confirmed": month.credit_confirmed.value,
        "stuck": month.stuck.value,
        "to_pay": month.to_pay.value,
    }
    label = month_label(ctx.period)
    lang = owner.lang if owner and owner.lang in ("ta", "kn", "hi", "en") else "en"
    shown = {"pay_by": dmy(month.pay_by), **{k: inr(v) for k, v in figures.items()}}
    outcome = ctx.step(
        "explainer",
        "p-month-summary-02",
        "NO_ACTION",
        values={
            "month_label": label,
            "pay_by": dmy(month.pay_by),
            **{k: inr(v) for k, v in figures.items()},
        },
        facts=DraftFacts(
            money=tuple(str(v) for v in figures.values()),
            dates=(month.pay_by.isoformat(),),
            names=(label,),
        ),
        reason="The figures come from the rules, not from a model.",
        about=f"figure:{ctx.period}",
        amount=figures["to_pay"],
        lang=lang,
        # nobody approves the summary, so each figure carries its own label
        phrases={name: f"{fact_label(name, lang)} {value}" for name, value in shown.items()},
    )
    ctx.feed(
        f"summary-{ctx.period}",
        outcome,
        "figures_updated",
        f"Tax to pay by {dmy(month.pay_by)}: {inr(figures['to_pay'])}.",
        params={"amount": f"{figures['to_pay']:.2f}", "date": month.pay_by.isoformat()},
    )
    fix_by = ctx.cutoff(next_period(ctx.period))
    for t in targets:
        number, name = t.bill.entry.number, t.supplier.name
        head, tax = _bill_tax(t.bill)
        note = ctx.step(
            "explainer",
            "p-ca-note-01",
            "NO_ACTION",
            values={
                "bill_no": number,
                "bill_date": dmy(t.bill.entry.day),
                "supplier_name": name,
                "tax_head": head,
                "tax": inr(tax),
                "fix_by": dmy(fix_by),
            },
            facts=DraftFacts(
                money=(str(tax),),
                bill_numbers=(number,),
                dates=(t.bill.entry.day.isoformat(), fix_by.isoformat()),
                names=(name,),
            ),
            reason="The bill is still not in the government list.",
            about=f"case:{case_id(t.passport)}",
            amount=tax,
            passport=t.passport,
        )
        ctx.feed(f"canote-{t.passport.ref}", note, "message_drafted",
                 f"Wrote a note for the CA about bill {number}.", passport=t.passport,
                 evidence=[bill_id(t.bill)], params={"bill_id": bill_id(t.bill)})  # fmt: skip
    ctx.out.summary = f"Month summary ready; {len(targets)} notes for the CA."
    return ctx.out


def closure_check(ctx: Ctx) -> RunOutput:
    """The next month's GSTR-2B: which missing bills have arrived. A match makes the case ready
    to sign; only a person closes it."""
    following = next_period(ctx.period)
    if ctx.fresh_list(following, FINAL_LIST) is None:
        return _wait(ctx, FINAL_LIST, following)
    verified = 0
    for p in ctx.reconciled.found_since:
        if not p.subject_ref.startswith("2b:bill:") or p.state == PassportState.READY_TO_SIGN:
            continue
        bill = ctx.bills.get(int(p.subject_ref.rsplit(":", 1)[1]))
        if bill is None:
            continue
        number = bill.entry.number
        _, tax = _bill_tax(bill)
        line = f"Bill {number} is now in the GSTR-2B: {inr(tax)} is verified."
        outcome = ctx.note(
            "kaaval",
            "UPDATE_CASE_STAGE",
            line,
            reason="The next government statement lists this bill.",
            about=f"case:{case_id(p)}",
            amount=tax,
            facts=DraftFacts(money=(str(tax),), bill_numbers=(number,)),
            passport=p,
        )
        # NS-30: an unverified rule alone cannot make a case ready to sign
        ready = ctx.tolerances.status != PackStatus.UNVERIFIED
        state = PassportState.READY_TO_SIGN if ready else PassportState.RECHECKING
        ctx.stage(p, "verified", outcome, state.value)
        ctx.feed(f"verified-{p.ref}", outcome, "case_verified", line, passport=p,
                 evidence=[bill_id(bill)],
                 params={"bill_id": bill_id(bill), "amount": f"{tax:.2f}"})  # fmt: skip
        verified += 1
    _report_candidates(ctx)  # a bill reported late may need a rule, or a person
    ctx.out.summary = f"Later GSTR-2B checked: {verified} bills verified."
    return ctx.out


RUNS = {
    "IMS_CHECK": ims_check,
    "CHASE": chase,
    "CUTOFF_CHECK": cutoff_check,
    "GOV_LIST": gov_list,
    "DEPOSIT": deposit,
    "CLOSURE_CHECK": closure_check,
    "IMPORT_CHECK": import_check,
}
