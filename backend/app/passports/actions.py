"""What a person can do from the screens (K7, NS-12). One action is one transaction:

  1. may this role take it? (ops.approver_matrix, and the proposal's own approverRoles) -> 403
  2. is the case in a state that allows it?                                              -> 409
  3. record it: an ACTION_RECORDED audit event with the person, the business date it is filed
     under and the wall-clock time
  4. make the change

Nothing here sends a message, files anything or edits an original. A passport is closed only here,
by a named person. Only real taps count: the demo script's assumed taps unlock nothing. The caller
commits; a refusal is raised before anything is written, or rolled back whole.
"""

from collections.abc import Callable
from dataclasses import dataclass, field
from datetime import UTC, date, datetime, timedelta
from decimal import Decimal, InvalidOperation
from typing import Any

from sqlmodel import Session, select

from app.agents.budget import AgentSettings
from app.agents.loop import run_answer, stored_runs
from app.agents.month_steps import corrected_bill_request
from app.api.models import story as m
from app.audit.chain import append_event, doc_chain_id
from app.db.enums import (
    ActorType,
    ApprovalStatus,
    AuditEventType,
    ClosedReason,
    DocumentRole,
    ImportKind,
    LearnedRuleStatus,
    PassportState,
    PassportType,
    Role,
    RunStatus,
)
from app.db.models import (
    Approval,
    AuditEvent,
    CaFlag,
    Client,
    Document,
    Extraction,
    ImportBatch,
    Passport,
    PassportDocument,
    ReturnRecord,
    Supplier,
    User,
)
from app.passports import ca_routing, learning, practice
from app.passports.bills import gstin_check_failed, invoice_bills
from app.passports.decisions import (
    ca_decision,
    record_ca_decision,
    record_owner_answer,
    withdraw_owner_answer,
    withdrawn_flags,
)
from app.passports.reconcile import reconcile
from app.passports.snapshot import case_stages
from app.passports.taps import Tap, real_taps
from app.rules import numbering
from app.rules.base import TOLERANCES
from app.rules.packs import PackRegistry
from app.rules.service import evaluate_extraction
from app.rules.timing import day_after_period, first_day, period_of
from app.runtime.port import AgentRuntime

MATRIX_PACK = "ops.approver_matrix"
ROLE_NAMES = {Role.OWNER: "owner", Role.BOOKKEEPER: "bookkeeper", Role.ACCOUNTANT: "ca"}
DECIDING = (
    "proposal_approved",
    "proposal_skipped",
    "message_opened",
    "rule_accepted",
    "rule_declined",
)
EVER = date.max


class Refused(Exception):
    def __init__(self, status: int, reason: str) -> None:
        super().__init__(reason)
        self.status, self.reason = status, reason


def _no(reason: str) -> Refused:
    return Refused(409, reason)


@dataclass
class Record:
    """What goes into the ACTION_RECORDED event."""

    type: str
    passport: Passport | None = None
    case_id: str | None = None
    round: int | None = None
    period: str | None = None
    data: dict[str, Any] = field(default_factory=dict)


@dataclass
class Doer:
    session: Session
    client: Client
    user: User
    day: date  # the business date the action is filed under
    time: str  # HH:MM IST, wall clock
    packs: PackRegistry
    settings: AgentSettings
    runtime: AgentRuntime
    # work that needs the action's own event id, run after it is written
    then: Callable[[int], None] | None = None

    @property
    def role(self) -> str:
        return ROLE_NAMES.get(Role(self.user.role), "")

    # ---------- reading ----------

    def taps(self, until: date | None = None) -> list[Tap]:
        return real_taps(self.session, self.client.id, until or self.day)

    def passport(self, case_id: str) -> Passport:
        stmt = select(Passport).where(
            Passport.client_id == self.client.id, Passport.external_ref == case_id
        )
        found = self.session.exec(stmt).first()
        if found is None:
            stmt = select(Passport).where(
                Passport.client_id == self.client.id, Passport.ref == case_id
            )
            found = self.session.exec(stmt).first()
        if found is None:
            raise Refused(404, f"no case {case_id!r} here")
        return found

    def open_passport(self, case_id: str) -> Passport:
        p = self.passport(case_id)
        if p.state == PassportState.CLOSED:
            raise _no("this case is closed")
        return p

    def proposals(self) -> list[dict[str, Any]]:
        """Every proposal made by the action's date, oldest first."""
        return [
            p
            for run in stored_runs(self.session, self.client.id, self.day)
            if run.status == RunStatus.DONE
            for p in run.result["proposals"]
        ]

    def proposal(self, proposal_id: str) -> dict[str, Any]:
        found = next((p for p in self.proposals() if p["id"] == proposal_id), None)
        if found is None:
            raise Refused(404, "no such proposal on this date")
        return found

    def chase_proposal(self, case_id: str, round_: int) -> dict[str, Any]:
        for p in reversed(self.proposals()):
            if p["kind"] != "send_chase":
                continue
            params = p.get("params") or {}
            # A-117's request names no case in the contract; its case is gstin-<bill id>
            ref = p.get("caseId") or f"gstin-{params.get('billId')}"
            if ref == case_id and (params.get("round") or 1) == round_:
                return p
        raise _no("no message has been drafted for this case and round")

    def approval(self, proposal: dict[str, Any]) -> Approval:
        stmt = select(Approval).where(Approval.decision_id == proposal["decisionId"])
        found = self.session.exec(stmt).first()
        if found is None:
            raise _no("this proposal has no case to record an OK against")
        return found

    def stages(self, p: Passport) -> set[str]:
        return set(case_stages(self.session, p, self.day))

    def check_timely(self, p: Passport, round_: int) -> None:
        if p.type != PassportType.MISSING_IN_2B:
            return
        stages = self.stages(p)
        if "verified" in stages:
            raise _no("the bill is already in the government list; no reminder is needed")
        if round_ == 1 and stages:
            raise _no("the cut-off for the first reminder has passed")
        if round_ == 2 and "carried" not in stages:
            raise _no("a second reminder is for a bill carried to the next month")

    # ---------- writing ----------

    def approve(self, approval: Approval, status: ApprovalStatus = ApprovalStatus.APPROVED) -> None:
        approval.status = status.value
        approval.approved_by = self.user.id
        approval.approved_at = datetime.now(UTC)
        self.session.add(approval)

    def move(self, p: Passport, state: PassportState) -> None:
        if p.state != state:
            p.state = state.value
            self.session.add(p)

    def close(self, p: Passport, reason: ClosedReason) -> None:
        p.state = PassportState.CLOSED.value
        p.closed_reason = reason.value
        p.closed_by = self.user.id
        p.closed_at = datetime.now(UTC)
        self.session.add(p)


def _case_name(p: Passport) -> str:
    return p.external_ref or p.ref


# ---------------------------------------------------------------- proposals and messages


def _decide_proposal(d: Doer, proposal_id: str, approve: bool, text: str | None) -> Record:
    p = d.proposal(proposal_id)
    if d.role not in p["approverRoles"]:
        raise Refused(403, f"only {' or '.join(p['approverRoles'])} can decide this")
    kind = p["kind"]
    verb = "proposal_approved" if approve else "proposal_skipped"
    already = any(
        t.data.get("proposal_id") == proposal_id and t.type in DECIDING for t in d.taps(EVER)
    )
    data = {"proposal_id": proposal_id, "decision_id": p["decisionId"]}

    if kind == "upload_needed":
        if approve:
            raise _no("this is a to-do: it is done when the file is uploaded")
        if already:
            raise _no("this has already been decided")
        return Record(verb, data=data)
    if kind == "remember_rule":
        if already:
            raise _no("this has already been decided")
        return _rule_decided(d, p["ruleId"], "rule_accepted" if approve else "rule_declined")
    if kind == "confirm_reading":
        raise _no("this is a question: answer it with capture_corrected")
    if kind == "confirm_match":
        if already:
            raise _no("this has already been answered")
        question = p["question"]
        answer = "same" if approve else "different"
        return _answer_match(d, _bill(d, question["billId"]), question["field"], answer)

    approval = d.approval(p)
    if approval.status != ApprovalStatus.PENDING:
        raise _no("this has already been decided")
    passport = d.session.get(Passport, approval.passport_id)
    if passport.state == PassportState.CLOSED:
        raise _no("this case is closed")

    if kind == "ims_action":
        if approve:  # saying yes to "reject it" is the owner's answer about the record
            record = _unknown_decided(d, _case_name(passport), "reject")
            record.data.update(data)
            return record
        d.approve(approval, ApprovalStatus.REJECTED)
        return Record(verb, passport, p.get("caseId"), data=data)

    round_ = (p.get("params") or {}).get("round") or 1
    if approve:
        d.check_timely(passport, round_)
        d.approve(approval)
        if text is not None:
            data["edited_text"] = text
    else:
        d.approve(approval, ApprovalStatus.REJECTED)
    return Record(verb, passport, _case_name(passport), round_, data=data)


def _message_opened(d: Doer, a: m.MessageOpened) -> Record:
    p = d.chase_proposal(a.case_id, a.round)
    approval = d.approval(p)
    passport = d.session.get(Passport, approval.passport_id)
    if passport.state == PassportState.CLOSED:
        raise _no("this case is closed")
    if approval.status == ApprovalStatus.REJECTED:
        raise _no("this message was skipped")
    d.check_timely(passport, a.round)
    if approval.status == ApprovalStatus.PENDING:
        d.approve(approval)  # the owner opening the draft to send it is the OK
    d.move(passport, PassportState.WAITING_SUPPLIER)
    data = {"proposal_id": p["id"], "decision_id": p["decisionId"], "lang": a.lang}
    return Record("message_opened", passport, _case_name(passport), a.round, data=data)


def _message_sent(d: Doer, a: m.MessageSent) -> Record:
    p = d.chase_proposal(a.case_id, a.round)
    approval = d.approval(p)
    opened = any(
        t.type == "message_opened" and t.data.get("proposal_id") == p["id"] for t in d.taps()
    )
    if approval.status != ApprovalStatus.APPROVED or not opened:
        raise _no("the owner has not approved and opened this message")
    passport = d.session.get(Passport, approval.passport_id)
    data = {"proposal_id": p["id"], "decision_id": p["decisionId"]}
    return Record("message_sent", passport, _case_name(passport), a.round, data=data)


def _call_chosen(d: Doer, a: m.CallChosen) -> Record:
    p = d.open_passport(a.case_id)
    return Record("call_chosen", p, _case_name(p))


# ---------------------------------------------------------------- a record with no bill


def _current_choice(d: Doer, case_id: str) -> tuple[Tap | None, bool]:
    """(the owner's standing decision, whether the portal step was recorded for it)."""
    decision, portal = None, False
    for t in d.taps(EVER):
        if t.case_id != case_id:
            continue
        if t.type == "unknown_decided":
            decision, portal = t, False
        elif t.type == "unknown_decision_undone":
            decision, portal = None, False
        elif t.type == "portal_action_recorded":
            portal = True
    return decision, portal


def _ims_approvals(d: Doer, p: Passport) -> list[Approval]:
    ids = [x["decisionId"] for x in d.proposals() if x["kind"] == "ims_action"]
    stmt = select(Approval).where(Approval.passport_id == p.id, Approval.decision_id.in_(ids))
    return list(d.session.exec(stmt))


def _unknown(d: Doer, case_id: str) -> Passport:
    p = d.open_passport(case_id)
    if p.type != PassportType.UNKNOWN_IN_2B:
        raise _no("this case is not about a record with no bill")
    return p


def _unknown_decided(d: Doer, case_id: str, choice: str) -> Record:
    p = _unknown(d, case_id)
    record_owner_answer(d.session, p, d.user, choice, d.day)
    status = ApprovalStatus.APPROVED if choice == "reject" else ApprovalStatus.REJECTED
    for approval in _ims_approvals(d, p):
        d.approve(approval, status)
    return Record("unknown_decided", p, _case_name(p), data={"choice": choice})


def _unknown_undone(d: Doer, a: m.UnknownDecisionUndone) -> Record:
    p = _unknown(d, a.case_id)
    decision, _ = _current_choice(d, _case_name(p))
    if decision is None:
        raise _no("there is no decision to undo")
    windows = d.packs.resolve(
        "gst.timing_windows", first_day(p.period), evaluated_on=d.packs.settings_date()
    )
    due = day_after_period(p.period, windows.value["gstr3b_monthly_due_day_of_month"]["day"])
    if d.day > due:
        raise _no(f"the GSTR-3B date ({due.isoformat()}) has passed")
    withdraw_owner_answer(d.session, p, d.user, d.day)
    for approval in _ims_approvals(d, p):
        approval.status = ApprovalStatus.PENDING.value
        approval.approved_by = approval.approved_at = None
        d.session.add(approval)
    return Record("unknown_decision_undone", p, _case_name(p))


def _portal_done(d: Doer, a: m.PortalActionRecorded) -> Record:
    p = _unknown(d, a.case_id)
    decision, portal = _current_choice(d, _case_name(p))
    if decision is None or decision.on > d.day:
        raise _no("the owner has not decided yet")
    if portal:
        raise _no("the portal step is already recorded")
    return Record("portal_action_recorded", p, _case_name(p))


# ---------------------------------------------------------------- bills: confirm and correct


def _bill(d: Doer, bill_id: str) -> Document:
    stmt = select(Document).where(
        Document.client_id == d.client.id, practice.counted(d.session, d.client.id)
    )
    found = d.session.exec(stmt.where(Document.external_ref == bill_id)).first()
    if found is None and bill_id.startswith("doc-") and bill_id[4:].isdigit():
        found = d.session.exec(stmt.where(Document.id == int(bill_id[4:]))).first()
    if found is None:
        raise Refused(404, f"no bill {bill_id!r} here")
    return found


def _latest_extraction(d: Doer, document: Document) -> Extraction:
    stmt = (
        select(Extraction)
        .where(Extraction.document_id == document.id)
        .order_by(Extraction.version.desc())
    )
    found = d.session.exec(stmt).first()
    if found is None:
        raise _no("this bill has not been read yet")
    return found


def _question(d: Doer, bill_id: str, field_name: str | None = None) -> dict[str, Any] | None:
    """The unanswered question about this bill, if there is one."""
    answered = {
        t.data.get("proposal_id")
        for t in d.taps(EVER)
        if t.type in ("capture_corrected", "capture_confirmed")
    }
    for p in d.proposals():
        q = p.get("question")
        if not q or p["id"] in answered or q["billId"] != bill_id:
            continue
        if field_name is None or q["field"] == field_name:
            return p
    return None


def _correct(d: Doer, document: Document, changes: dict[str, str]) -> Extraction:
    """A new version of what was READ from the bill. The stored original never changes."""
    old = _latest_extraction(d, document)
    fields = dict(old.fields)
    for name, value in changes.items():
        if name not in fields or name == "line_items":
            raise Refused(422, f"{name!r} is not a field that can be corrected")
        if name.endswith(("_amount", "_value")):
            try:
                value = f"{Decimal(value):.2f}"
            except InvalidOperation:
                raise Refused(422, f"{name} must be an amount") from None
        elif name == "invoice_date":
            try:
                value = date.fromisoformat(value).isoformat()
            except ValueError:
                raise Refused(422, "invoice_date must be yyyy-mm-dd") from None
        entry = fields[name] if isinstance(fields[name], dict) else {}
        fields[name] = {**entry, "value": value, "uncertain": False}
    new = Extraction(
        document_id=document.id,
        version=old.version + 1,
        doc_type=old.doc_type,
        fields=fields,
        model_name="person",
        prompt_version="correction",
    )
    d.session.add(new)
    d.session.flush()
    evaluate_extraction(
        d.session,
        new.id,
        d.packs,
        evaluated_on=d.packs.settings_date(),
        actor_type=ActorType.USER,
        actor_id=str(d.user.id),
    )
    return new


def _answer_match(d: Doer, document: Document, field_name: str, answer: str) -> Record:
    bill_id = document.external_ref or f"doc-{document.id}"
    asked = _question(d, bill_id, field_name)
    if asked is None:
        raise _no("there is no open question about this bill and record")
    if d.role not in asked["approverRoles"]:
        raise Refused(403, f"only {' or '.join(asked['approverRoles'])} can answer this")
    if answer not in ("same", "different"):
        raise Refused(422, "answer 'same' or 'different'")
    record = d.session.get(ReturnRecord, int(field_name.split(":", 1)[1]))
    append_event(
        d.session,
        chain_id=doc_chain_id(document.id),
        client_id=d.client.id,
        event_type=AuditEventType.MATCH_ANSWERED,
        actor_type=ActorType.USER,
        actor_id=str(d.user.id),
        payload={
            "document_id": document.id,
            "record_no": record.invoice_no,
            "same": answer == "same",
            "on": d.day,
        },
    )
    if answer == "same":
        _learn_from(d, document, record)
    data = {"proposal_id": asked["id"], "bill_id": bill_id, "field": field_name, "value": answer}
    return Record("capture_corrected", data=data)


def _learn_from(d: Doer, document: Document, record: ReturnRecord) -> None:
    """If the confirmed pair differs only in how the number is written, offer to remember it."""
    number = str((_latest_extraction(d, document).fields.get("invoice_number") or {}).get("value"))
    tolerances = d.packs.resolve(
        TOLERANCES, d.packs.settings_date(), evaluated_on=d.packs.settings_date()
    )
    pattern = numbering.derive(number, record.invoice_no, tolerances)
    gstin = record.supplier_gstin
    key = f"numbering:{gstin.upper()}"
    if pattern is None or not learning.worth_proposing(d.session, d.client.id, key, pattern):
        return
    period = period_of(record.invoice_date)

    def offer(event_id: int) -> None:
        run_answer(
            d.session,
            d.client,
            period,
            d.day,
            f"answer:{event_id}",
            d.packs,
            d.settings,
            d.runtime,
            lambda ctx: learning.propose(
                ctx, gstin, pattern, number, record.invoice_no, f"a-{event_id}"
            ),
        )

    d.then = offer


def _answer_gstin(d: Doer, document: Document, asked: dict[str, Any], value: str) -> Record:
    """The bookkeeper's answer about a GSTIN that fails its check."""
    if d.role not in asked["approverRoles"]:
        raise Refused(403, f"only {' or '.join(asked['approverRoles'])} can answer this")
    case = d.session.exec(
        select(Passport).where(
            Passport.client_id == d.client.id, Passport.subject_ref == f"gstin:bill:{document.id}"
        )
    ).one()
    if case.state == PassportState.CLOSED:
        raise _no("this case is closed")
    bill_id = document.external_ref or f"doc-{document.id}"
    data = {"proposal_id": asked["id"], "bill_id": bill_id, "field": "supplier_gstin"}
    record = Record("capture_corrected", case, _case_name(case), period=case.period)

    if value == "printed_wrong":
        record.data = {**data, "value": "printed_wrong"}

        def draft(event_id: int) -> None:
            run_answer(
                d.session,
                d.client,
                case.period,
                d.day,
                f"answer:{event_id}",
                d.packs,
                d.settings,
                d.runtime,
                lambda ctx: corrected_bill_request(ctx, case),
            )

        d.then = draft
        return record

    # read wrong: take the number the person typed, or the one on the supplier list
    gstin = value.strip().upper()
    if value == "read_wrong":
        name = (_latest_extraction(d, document).fields.get("supplier_name") or {}).get("value")
        suppliers = d.session.exec(select(Supplier).where(Supplier.client_id == d.client.id))
        match = next((s for s in suppliers if s.name.casefold() == str(name).casefold()), None)
        if match is None:
            raise Refused(422, "send the GSTIN printed on the bill as the value")
        gstin = match.gstin
    corrected = _correct(d, document, {"supplier_gstin": gstin})
    if gstin_check_failed(d.session, corrected.id):
        raise Refused(422, "that GSTIN also fails its check")
    d.close(case, ClosedReason.NOT_AN_ISSUE)
    reconcile(
        d.session,
        d.client,
        case.period,
        d.day,
        d.packs,
        actor_type=ActorType.USER,
        actor_id=str(d.user.id),
    )
    record.data = {**data, "value": "read_wrong", "gstin": gstin}
    return record


def _answer_use(d: Doer, document: Document, value: str) -> Record:
    """For sale, or for the shop floor?"""
    bill_id = document.external_ref or f"doc-{document.id}"
    asked = _question(d, bill_id, "use")
    if asked is None:
        raise _no("there is no open question about what this bill's goods are for")
    if d.role not in asked["approverRoles"]:
        raise Refused(403, f"only {' or '.join(asked['approverRoles'])} can answer this")
    if value not in ca_routing.OPTIONS:
        raise Refused(422, "answer 'for_sale' or 'shop_floor'")
    data = {"proposal_id": asked["id"], "bill_id": bill_id, "field": "use", "value": value}
    if value == "for_sale":  # the CA's own question, if there is one, stays theirs to answer
        return Record("capture_corrected", data=data)

    bills, _ = invoice_bills(d.session, d.client.id, d.day, d.packs, d.packs.settings_date())
    bill = next(b for b in bills if b.entry.id == document.id)
    gone = withdrawn_flags(d.session, d.client.id, d.day)
    stmt = select(CaFlag).where(CaFlag.client_id == d.client.id, CaFlag.document_id == document.id)
    if not any(f.id not in gone for f in d.session.exec(stmt)):
        ca_routing.raise_flag(d.session, d.client.id, bill, d.day, f"use-{bill_id}", d.packs)
    gstin = bill.entry.gstin.upper()
    pattern = {
        "supplier_gstin": gstin,
        "hsn": sorted(ca_routing.settings(d.packs)["ask_use_hsn"]),
    }
    if learning.worth_proposing(d.session, d.client.id, f"route-ca:{gstin}", pattern):
        period = period_of(bill.entry.day)

        def offer(event_id: int) -> None:
            run_answer(
                d.session,
                d.client,
                period,
                d.day,
                f"answer:{event_id}",
                d.packs,
                d.settings,
                d.runtime,
                lambda ctx: ca_routing.offer_rule(ctx, bill, f"a-{event_id}"),
            )

        d.then = offer
    return Record("capture_corrected", data=data)


def _capture_corrected(d: Doer, a: m.CaptureCorrected) -> Record:
    document = _bill(d, a.bill_id)
    if a.field.startswith("return_record:"):
        return _answer_match(d, document, a.field, a.value)
    if a.field == "use":
        return _answer_use(d, document, a.value)
    asked = _question(d, a.bill_id, a.field)
    if asked and asked["kind"] == "confirm_reading" and a.field == "supplier_gstin":
        return _answer_gstin(d, document, asked, a.value)
    _correct(d, document, {a.field: a.value})
    return Record("capture_corrected", data={"bill_id": a.bill_id, "field": a.field,
                                             "value": a.value})  # fmt: skip


def _capture_confirmed(d: Doer, a: m.CaptureConfirmed) -> Record:
    """ "The reading is right." If we asked about this bill's GSTIN, that means it is printed
    wrong."""
    document = _bill(d, a.bill_id)
    _latest_extraction(d, document)
    asked = _question(d, a.bill_id, "supplier_gstin")
    if asked and asked["kind"] == "confirm_reading" and d.role in asked["approverRoles"]:
        return _answer_gstin(d, document, asked, "printed_wrong")
    return Record("capture_confirmed", data={"bill_id": a.bill_id})


# ---------------------------------------------------------------- the CA, deposit, closing


def _ca_decided(d: Doer, a: m.CaDecided) -> Record:
    stmt = select(CaFlag).where(CaFlag.client_id == d.client.id, CaFlag.external_ref == a.flag_id)
    flag = d.session.exec(stmt).first()
    if (
        flag is None
        or flag.raised_on > d.day
        or flag.id in withdrawn_flags(d.session, d.client.id, d.day)
    ):
        raise Refused(404, "no such question for the CA on this date")
    if a.option not in {o["id"] for o in flag.options}:
        raise Refused(422, f"{a.option!r} is not an option of this question")
    record_ca_decision(d.session, flag, d.user, a.option, a.note, d.day, time=d.time)
    data = {"flag_id": a.flag_id, "option": a.option, "note": a.note}
    return Record("ca_decided", period=flag.period, data=data)


def _signed_off(d: Doer, a: m.SignedOff) -> Record:
    stmt = select(ImportBatch).where(
        ImportBatch.client_id == d.client.id,
        ImportBatch.kind == ImportKind.GSTR_2B.value,
        ImportBatch.period == a.period,
        ImportBatch.received_on <= d.day,
    )
    if d.session.exec(stmt).first() is None:
        raise _no("the month's GSTR-2B has not arrived, so the figures are not final")
    return Record("signed_off", period=a.period, data={"note": a.note})


def _deposit_confirmed(d: Doer, a: m.DepositConfirmed) -> Record:
    if any(t.type == "deposit_confirmed" and t.data.get("period") == a.period
           for t in d.taps(EVER)):  # fmt: skip
        raise _no("the deposit is already confirmed")
    return Record("deposit_confirmed", period=a.period, data={"period": a.period})


def _case_closed(d: Doer, a: m.CaseClosed) -> Record:
    p = d.open_passport(a.case_id)
    note = a.note.strip()
    if p.type == PassportType.RATE_MISMATCH:
        revised = d.session.exec(
            select(PassportDocument).where(
                PassportDocument.passport_id == p.id,
                PassportDocument.role != DocumentRole.ORIGINAL.value,
            )
        ).first()
        if revised is None and not note:
            raise _no(
                "link the supplier's revised invoice or credit note, or write why you accept the "
                "printed rate"
            )
        d.close(p, ClosedReason.RESOLVED if revised else ClosedReason.OVERRIDDEN)
    elif p.state == PassportState.READY_TO_SIGN:
        d.close(p, ClosedReason.RESOLVED)
    else:
        raise _no("only a case that is ready to sign can be closed")
    return Record("case_closed", p, _case_name(p), data={"note": note})


def _step_undone(d: Doer, a: m.StepUndone) -> Record:
    items = {
        i["id"]: i for run in stored_runs(d.session, d.client.id, d.day) for i in run.result["feed"]
    }
    item = items.get(a.feed_id)
    if item is None:
        raise Refused(404, "no such step on this date")
    if any(t.type == "step_undone" and t.data.get("feed_id") == a.feed_id for t in d.taps(EVER)):
        raise _no("this step is already undone")
    passport = d.passport(item["caseId"]) if item.get("caseId") else None
    if item["level"] == "L2":
        raise _no("a step that needed a person's OK is not undone this way")
    if item["kind"] == "rule_applied":
        if not _unroute(d, a.feed_id):
            _unmatch(d, a.feed_id)
    elif item["level"] == "L1":
        # only a change we can really reverse: "ready to sign" goes back to being checked
        if item["kind"] != "case_verified" or passport.state != PassportState.READY_TO_SIGN:
            raise _no("this step cannot be undone")
        d.move(passport, PassportState.RECHECKING)
    return Record("step_undone", passport, item.get("caseId"), data={"feed_id": a.feed_id})


def _unroute(d: Doer, feed_id: str) -> bool:
    """Take a bill off the CA's list again, if a rule put it there. False: not that kind of step."""
    stmt = select(AuditEvent).where(
        AuditEvent.client_id == d.client.id,
        AuditEvent.event_type == AuditEventType.CA_ROUTED.value,
    )
    routed = next(
        (e.payload for e in d.session.exec(stmt) if e.payload["feed_id"] == feed_id), None
    )
    if routed is None:
        return False
    flag = d.session.get(CaFlag, routed["flag_id"])
    if ca_decision(d.session, flag, EVER) is not None:
        raise _no("the CA has already answered about this bill")
    append_event(
        d.session,
        chain_id=doc_chain_id(routed["document_id"]),
        client_id=d.client.id,
        event_type=AuditEventType.CA_ROUTE_UNDONE,
        actor_type=ActorType.USER,
        actor_id=str(d.user.id),
        payload={
            "document_id": routed["document_id"],
            "flag_id": flag.id,
            "on": d.day,
            "undid": routed["rule_key"],
            "rule_version": routed["rule_version"],
        },
    )
    period = flag.period

    def follow_up(event_id: int) -> None:
        run_answer(
            d.session,
            d.client,
            period,
            d.day,
            f"answer:{event_id}",
            d.packs,
            d.settings,
            d.runtime,
            lambda ctx: learning.after_undo(ctx, routed),
        )

    d.then = follow_up
    return True


def _unmatch(d: Doer, feed_id: str) -> None:
    """Take back a match a learned rule made; the question about that pair comes back."""
    applied = learning.application(d.session, d.client.id, feed_id)
    if applied is None:
        raise _no("this step cannot be undone")
    document = d.session.get(Document, applied["document_id"])
    append_event(
        d.session,
        chain_id=doc_chain_id(document.id),
        client_id=d.client.id,
        event_type=AuditEventType.MATCH_ANSWERED,
        actor_type=ActorType.USER,
        actor_id=str(d.user.id),
        payload={
            "document_id": document.id,
            "record_no": applied["record_no"],
            "same": False,
            "on": d.day,
            "undid": applied["rule_key"],
            "rule_version": applied["rule_version"],
        },
    )
    record = d.session.get(ReturnRecord, applied["record_id"])
    period = period_of(record.invoice_date)

    def ask_again(event_id: int) -> None:
        run_answer(
            d.session,
            d.client,
            period,
            d.day,
            f"answer:{event_id}",
            d.packs,
            d.settings,
            d.runtime,
            lambda ctx: learning.after_undo(ctx, applied),
        )

    d.then = ask_again


# ---------------------------------------------------------------- learned rules


def _rule_decided(d: Doer, ref: str, verb: str) -> Record:
    rule = learning.find(d.session, d.client.id, ref, d.day)
    if rule is None:
        raise Refused(404, "no such rule on this date")
    if rule is not learning.find(d.session, d.client.id, ref, EVER):
        raise _no("this rule has changed since that date")
    changes: dict[str, Any] = {"effective_on": d.day}
    mine = {"by": d.user.id, "on": d.day, "time": d.time}
    if verb == "rule_declined":
        if rule.status == LearnedRuleStatus.DECLINED:
            raise _no("this rule is already declined")
        changes["status"] = LearnedRuleStatus.DECLINED.value
    elif verb == "rule_accepted":
        if rule.status != LearnedRuleStatus.PROPOSED:
            raise _no("this rule is not waiting to be accepted")
        waits = rule.changes_tax_outcome
        status = LearnedRuleStatus.AWAITING_CA if waits else LearnedRuleStatus.ACTIVE
        changes["status"] = status.value
        changes |= {f"accepted_{k}": v for k, v in mine.items()}
    else:
        if rule.status != LearnedRuleStatus.AWAITING_CA:
            raise _no("this rule is not waiting for the CA")
        changes["status"] = LearnedRuleStatus.ACTIVE.value
        changes |= {f"ca_approved_{k}": v for k, v in mine.items()}
    learning.add_version(d.session, rule, **changes)
    data = {"rule_id": ref, "proposal_id": f"prop-{rule.decision_id}"}
    return Record(verb, data=data)


HANDLERS: dict[str, Callable[[Doer, Any], Record]] = {
    "proposal_approved": lambda d, a: _decide_proposal(d, a.proposal_id, True, a.edited_text),
    "proposal_skipped": lambda d, a: _decide_proposal(d, a.proposal_id, False, None),
    "message_opened": _message_opened,
    "message_sent": _message_sent,
    "call_chosen": _call_chosen,
    "unknown_decided": lambda d, a: _unknown_decided(d, a.case_id, a.choice),
    "unknown_decision_undone": _unknown_undone,
    "portal_action_recorded": _portal_done,
    "capture_confirmed": _capture_confirmed,
    "capture_corrected": _capture_corrected,
    "ca_decided": _ca_decided,
    "signed_off": _signed_off,
    "deposit_confirmed": _deposit_confirmed,
    "case_closed": _case_closed,
    "step_undone": _step_undone,
    "rule_accepted": lambda d, a: _rule_decided(d, a.rule_id, "rule_accepted"),
    "rule_declined": lambda d, a: _rule_decided(d, a.rule_id, "rule_declined"),
    "rule_ca_approved": lambda d, a: _rule_decided(d, a.rule_id, "rule_ca_approved"),
}


def allowed_roles(d: Doer, action_type: str) -> list[str]:
    today = d.packs.settings_date()  # who may act is today's policy, whatever date is filed
    value = d.packs.resolve(MATRIX_PACK, today, evaluated_on=today).value
    roles = list(value["actions"][action_type])
    if action_type == "case_closed":
        has_ca = d.session.exec(
            select(User).where(User.client_id == d.client.id, User.role == Role.ACCOUNTANT.value)
        ).first()
        if has_ca is None:
            roles += value["case_closed_without_ca"]
    return roles


def perform(d: Doer, action: Any) -> m.Recorded:
    """Check, record and apply one action. The caller commits."""
    handler = HANDLERS[action.type]
    # one action at a time per business, so two taps can't both pass the same check
    # (Postgres; SQLite ignores it)
    lock = select(Client.id).where(Client.id == d.client.id)
    d.session.exec(lock.with_for_update(key_share=True)).one()
    roles = allowed_roles(d, action.type)
    if d.role not in roles:
        raise Refused(403, f"only the {' or '.join(roles)} can do this")
    record = handler(d, action)

    period = record.period or (record.passport.period if record.passport else None)
    chain = (
        record.passport.ref
        if record.passport
        else f"period:{d.client.id}:{period or period_of(d.day.replace(day=1) - timedelta(days=1))}"
    )
    payload: dict[str, Any] = {
        "type": record.type,
        "by": d.user.slug,
        "on": d.day,
        "time": d.time,
        "data": record.data,
    }
    if record.case_id:
        payload["case_id"] = record.case_id
    if record.round:
        payload["round"] = record.round
    event = append_event(
        d.session,
        chain_id=chain,
        client_id=d.client.id,
        event_type=AuditEventType.ACTION_RECORDED,
        actor_type=ActorType.USER,
        actor_id=str(d.user.id),
        payload=payload,
    )
    d.session.flush()
    if d.then:
        d.then(event.id)
    return m.Recorded(by=d.user.slug, at=d.day.isoformat(), time=d.time)
