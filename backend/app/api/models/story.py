"""The story contract (S2, PR 1): what the owner, bookkeeper and CA screens read and write.

Pydantic mirror of `web/src/lib/story/types.ts`, which is the source of truth
(docs/plans/S1-mock-v3.md §5). The additions agreed in docs/plans/S2-backend-for-mock-v3.md §2.3
are marked ADDED: they are optional on the snapshot, so today's screens ignore them.

Wire rules, shared with the mock:
- JSON keys are camelCase, exactly as in types.ts.
- Money is a decimal string in rupees with two places ("9000.00"), never a float.
- Dates are ISO yyyy-mm-dd in IST; tax periods are yyyy-mm.
- An optional field (`fixedOn?` in TS) is omitted when unset, never sent as null. A field that TS
  types as `X | null` (`latestCapture`, `close`) is always present and may be null.
- Unknown keys are rejected on input, so drift between the two sides fails a test.

Nothing here files, pays or changes an original amount (L3 does not exist).
"""

from typing import Annotated, Any, Literal

from pydantic import (
    BaseModel,
    ConfigDict,
    Field,
    SerializerFunctionWrapHandler,
    StringConstraints,
    model_serializer,
)
from pydantic.alias_generators import to_camel

from app.api.models.common import PackRef

Money = Annotated[str, StringConstraints(pattern=r"^-?\d+\.\d{2}$")]
IsoDate = Annotated[str, StringConstraints(pattern=r"^\d{4}-\d{2}-\d{2}$")]
Period = Annotated[str, StringConstraints(pattern=r"^\d{4}-\d{2}$")]
# A percentage as printed ("18", "0.00", "2.5"): a rate, not money.
Rate = Annotated[str, StringConstraints(pattern=r"^\d+(\.\d+)?$")]
Lang = Literal["ta", "kn", "hi", "en"]
PersonId = str
Role = Literal["owner", "bookkeeper", "ca", "family"]
DataBadge = Literal["SAMPLE", "USER_UPLOADED"]


class Contract(BaseModel):
    model_config = ConfigDict(
        alias_generator=to_camel,
        populate_by_name=True,
        serialize_by_alias=True,
        extra="forbid",
    )

    @model_serializer(mode="wrap")
    def _omit_unset_optionals(self, handler: SerializerFunctionWrapHandler) -> dict[str, Any]:
        data = handler(self)
        for name, info in type(self).model_fields.items():
            if not info.is_required() and getattr(self, name) is None:
                data.pop(info.alias or name, None)
                data.pop(name, None)
        return data


class Sourced[T](Contract):
    """Every figure on screen says where it came from."""

    value: T
    source: str
    illustrative: bool | None = None


# ---------- Who and what ----------


class Business(Contract):
    id: str
    name: str
    town: str
    state: str
    state_code: str
    gstin: str
    scheme: Literal["regular"]
    filing: Literal["monthly"]
    sample: bool


class Person(Contract):
    id: PersonId
    name: str
    role: Role
    lang: Lang


class Supplier(Contract):
    id: str
    name: str
    city: str
    state: str
    gstin: str
    lang: Lang
    wa_number: str | None  # null: open WhatsApp with the message only


class BillLine(Contract):
    hsn: str
    description: str
    quantity: str
    unit: str
    unit_price: Money
    taxable: Money
    cgst: Money
    sgst: Money
    igst: Money
    cgst_rate: Rate
    sgst_rate: Rate
    igst_rate: Rate


class Bill(Contract):
    id: str  # manifest id for sample bills ("hosur-013"); "doc-<id>" otherwise
    invoice_number: str
    invoice_date: IsoDate
    supplier_id: str
    place_of_supply: str
    taxable: Money
    cgst: Money
    sgst: Money
    igst: Money
    tax: Money
    total: Money
    lines: list[BillLine]
    image_url: str
    sha256: str = Field(pattern=r"^[0-9a-f]{64}$")
    badge: DataBadge
    source: str


# ---------- The month ----------


class MonthFigures(Contract):
    """The khata page. Every figure comes from `rules/figures.py`, never from a model; the trace
    endpoint lists the records behind each one."""

    period: Period
    tax_collected: Money
    credit_confirmed: Money
    stuck: Money
    to_pay: Money
    to_pay_if_fixed: Money
    credit_if_fixed: Money
    fix_by: IsoDate
    pay_by: IsoDate
    basis: Literal["estimate_ims", "final_2b"]
    stuck_case_ids: list[str]
    source: str


CalendarMarkKind = Literal["kaaval_check", "supplier_cutoff", "gov_list", "pay_by", "next_gov_list"]


class CalendarMark(Contract):
    date: IsoDate
    kind: CalendarMarkKind


class MonthCalendar(Contract):
    period: Period
    marks: list[CalendarMark]
    source: str


# ---------- Cases ----------

ChaseStage = Literal["chase_now", "missed", "closed"]
CaseEventKind = Literal[
    "flagged",
    "chase_opened",
    "cutoff_missed",
    "carried",
    "rechase_opened",
    "supplier_filed",
    "verified",
    "owner_decided",
    "ca_decided",
    "held",
    # ADDED (S2 §2.3)
    "drafted",  # the agent drafted a message or proposal (links a Decision Card)
    "supplier_said",  # the supplier page response: evidence only, never closes a case
    "closed",  # a person closed the passport (decision D1)
]


class CaseEvent(Contract):
    at: IsoDate  # the business date the event belongs to
    kind: CaseEventKind
    note: str  # English, for the CA's case log
    evidence_ref: str | None = None
    by: PersonId | None = None  # set when a person acted (L2: user and time recorded)
    time: str | None = None  # HH:MM, IST
    decision_id: str | None = None  # ADDED: the Decision Card behind an agent event


class ClosedBy(Contract):
    """ADDED (decision D1): a person closed the passport after the 2B verified the bill."""

    on: IsoDate
    by: PersonId
    time: str


class ChaseCase(Contract):
    """Stage `closed` means the government record shows the bill (`verifiedOn`): the owner sees
    "credit is back". Closing the passport is a person's tap, recorded in `passportClosed`."""

    id: str
    kind: Literal["supplier_chase"]
    bill_id: str
    supplier_id: str
    amount_at_stake: Money
    stage: ChaseStage
    fix_by: IsoDate
    check_on: IsoDate
    last_claim_date: IsoDate
    chased_on: IsoDate
    rechased_on: IsoDate | None = None
    claim_return_due: IsoDate
    fixed_on: IsoDate | None = None
    verified_on: IsoDate | None = None
    events: list[CaseEvent]
    ca_notes: list[str]
    passport_closed: ClosedBy | None = None  # ADDED


OwnerImsChoice = Literal["reject", "pending", "mine"]


class OwnerDecision(Contract):
    on: IsoDate
    by: PersonId
    time: str | None = None
    assumed: bool | None = None


class UnknownRecordCase(Contract):
    id: str
    kind: Literal["unknown_record"]
    supplier_label: str
    supplier_gstin_masked: str
    supplier_town: str
    description: str
    taxable: Money
    tax: Money
    seen_in: str
    seen_on: IsoDate
    deemed_accept_on: IsoDate
    recommended: Literal["reject"]
    status: Literal["awaiting_owner", "owner_decided", "deemed_accepted"]
    decision: OwnerImsChoice | None = None
    decided: OwnerDecision | None = None
    portal_done: OwnerDecision | None = None
    source: str
    events: list[CaseEvent] | None = None  # ADDED: the case log, as for a chase


class RatePackRef(Contract):
    id: str
    version: int
    status: Literal["VERIFIED", "UNVERIFIED"]
    effective_from: IsoDate
    citation: str


class RateCase(Contract):
    id: str
    kind: Literal["rate_mismatch"]
    bill_id: str
    hsn: str
    printed_rate: Rate
    rule_rate: Rate
    printed_tax: Money
    rule_tax: Money  # from the TAX_RATE rule result, never computed on screen
    rule_pack: RatePackRef
    status: Literal["held", "closed"]  # "closed": the CA closed it (ADDED, S2 PR 5)
    source: str
    ca_notes: list[str]
    events: list[CaseEvent] | None = None  # ADDED
    passport_closed: ClosedBy | None = None  # ADDED (S2 PR 5)


Case = Annotated[ChaseCase | UnknownRecordCase | RateCase, Field(discriminator="kind")]


# ---------- CA, uploads, close ----------


class CaFlagOption(Contract):
    id: str
    label: str


class CaFlagDecision(Contract):
    """ADDED: the CA's recorded choice (L2: who and when)."""

    option: str
    note: str
    by: PersonId
    on: IsoDate
    time: str


class CaFlag(Contract):
    id: str
    title: str
    detail: str
    amount: Money
    rule_ref: str
    options: list[CaFlagOption]
    source: str
    decision: CaFlagDecision | None = None  # ADDED


UploadKind = Literal[
    "IMS_2A_VIEW",
    "GSTR_2B",
    "BILLS",
    "BANK_STATEMENT",
    # ADDED: the sales side, for "tax collected"
    "GSTR_1",
    "SALES_REGISTER",
]


class UploadRecord(Contract):
    id: str
    kind: UploadKind
    period: Period | None = None
    at: IsoDate | None = None
    by: PersonId | None = None
    badge: DataBadge | None = None
    file_name: str | None = None
    roadmap: bool | None = None
    findings: list[str] | None = None
    sha256: str | None = None  # ADDED: hash of the stored original


class SignOff(Contract):
    on: IsoDate
    by: PersonId


class MonthClose(Contract):
    closed_on: IsoDate
    owner_minutes: Sourced[int]
    ca_signed_off: SignOff | None = None


class Capture(Contract):
    bill_id: str
    case_id: str | None = None


class DataWindow(Contract):
    from_: IsoDate = Field(alias="from")
    to: IsoDate


# ---------- ADDED (S2 §2.3): the agentic layer ----------

RunKind = Literal["ims_check", "chase", "cutoff_check", "gov_list", "deposit", "closure_check"]
AutonomyLevel = Literal["L0", "L1", "L2"]  # L3 does not exist


class Decided(Contract):
    by: PersonId
    on: IsoDate
    time: str


class LineParams(Contract):
    """The facts behind a plan, feed or proposal line, so the screen can write the line in the
    reader's language. Ids point at records in the same snapshot; `caseId` and `ruleId` stay on
    the item itself. The item's English text is for the CA's log."""

    bill_id: str | None = None
    supplier_id: str | None = None
    upload_id: str | None = None
    amount: Money | None = None  # from the rules, never computed on screen
    count: int | None = None
    date: IsoDate | None = None  # the date the line talks about, e.g. a cut-off
    round: Literal[1, 2] | None = None  # which chase reminder
    action: str | None = None  # what a person did: an Action `type`
    answer: str | None = None  # the option a person picked


class PlanItem(Contract):
    """One scheduled agent run of the month, ticked when it has run (from `agent_runs`)."""

    id: str
    run_kind: RunKind
    due_on: IsoDate
    status: Literal["due", "done", "waiting_data", "skipped"]
    ran_on: IsoDate | None = None
    summary: str  # English, for the CA's log
    decision_ids: list[str]
    params: LineParams | None = None  # ADDED


FeedKind = Literal[
    "bill_read",
    "returns_matched",
    "mismatch_found",
    "message_drafted",
    "reminder",
    "figures_updated",
    "case_verified",
    "rule_learned",
    "person_acted",
    "rule_applied",  # a learned rule was used; the item carries `ruleId`
]


class FeedActor(Contract):
    type: Literal["agent", "person", "system"]
    id: str  # agent name (EXCEPTION, RESOLUTION, WATCHER, DOCUMENT) or person id


class FeedItem(Contract):
    """What Kaaval (or a person) did, read from audit events and Decision Cards."""

    id: str
    at: IsoDate
    time: str | None = None
    kind: FeedKind
    actor: FeedActor
    summary: str  # English, for the CA's log
    case_id: str | None = None
    decision_id: str | None = None  # "Why did you do this?" opens this card
    evidence_refs: list[str]
    rule_id: str | None = None  # the learned rule this step used
    level: AutonomyLevel | None = None  # L0 and L1 can be undone; L2 carries its approval
    undone: Decided | None = None  # set when a person undid an L0 or L1 step
    params: LineParams | None = None  # ADDED


class AiFact(Contract):
    """One fact a text was written from. Code builds it; `ref` is what a citation names."""

    ref: str  # e.g. "figure:2026-11", "case:A-117", a decision id
    label: str  # in the text's language
    value: str


class AiWritten(Contract):
    """ADDED (S3, PR 10): the marker on text a model may have written, with the facts under it."""

    model: str  # the model, or "template" when no model was called
    provider: str  # e.g. "gemini"; "none" when no model was called
    prompt_id: str
    prompt_version: int | None = None
    fallback: bool  # True: the text is the standard wording, not a model's
    facts: list[AiFact]


class Draft(Contract):
    lang: Lang
    text: str  # the message in the supplier's language (template-first, linted)
    fact_line: str  # the English fact line under it
    template_id: str  # e.g. p-chase-01.kn
    ai_written: AiWritten | None = None  # ADDED (S3)


ProposalKind = Literal[
    "send_chase",
    "ims_action",
    "upload_needed",
    "remember_rule",
    "close_case",
    "confirm_reading",  # low confidence: one question, two answers
    "confirm_match",  # is this government record the same bill? one question, two answers
]


class ProposalQuestion(Contract):
    """The question behind `confirm_reading` and `confirm_match`. It is answered with
    `capture_corrected`; for `confirm_match`, `field` is `return_record:<id>`."""

    bill_id: str
    field: str
    options: list[str] = Field(min_length=2, max_length=2)
    answer: str | None = None


class Proposal(Contract):
    """Something Kaaval wants to do that needs a person (L2). Approving it records who and when."""

    id: str
    at: IsoDate
    agent: Literal["EXCEPTION", "RESOLUTION", "WATCHER"]
    kind: ProposalKind
    case_id: str | None = None
    rule_id: str | None = None
    why: str  # English, for the CA's log
    decision_id: str
    draft: Draft | None = None
    approver_roles: list[Role]
    status: Literal["pending", "approved", "skipped"]
    decided: Decided | None = None
    question: ProposalQuestion | None = None  # only with `confirm_reading` and `confirm_match`
    params: LineParams | None = None  # ADDED


class LearnedRule(Contract):
    """A remembered rule, proposed after a correction. Versioned and attributed, never auto-applied;
    one that would change a tax outcome needs the CA's approval before it is active."""

    id: str
    version: int
    title: str  # English
    scope: str  # e.g. "supplier:kaveri-agencies", "description:shop-floor tiles"
    effect: str  # e.g. "route_to_ca", "ask_corrected_bill"
    changes_tax_outcome: bool
    status: Literal["proposed", "active", "declined", "awaiting_ca"]
    proposed_on: IsoDate
    proposed_from: str  # the event or case the correction came from
    accepted_by: Decided | None = None
    ca_approved_by: Decided | None = None
    source: str


class Explanation(Contract):
    """The Explainer's "Why?", written from the card's fields only."""

    lang: Lang
    text: str
    template_id: str  # the prompt it came from, e.g. p-why-01
    fallback: bool  # True: the standard template, not the model's text
    ai_written: AiWritten | None = None  # ADDED (S3)


class DecisionModel(Contract):
    """ADDED (S2 PR 5): what wrote the step, from the card's `model` block."""

    name: str  # the model, or "template" when no model was called
    prompt_id: str
    prompt_version: int | None = None  # None: that exact prompt file is no longer in the library
    runtime: Literal["local", "lyzr"] | None = None
    fallback: bool  # True: the standard template was used, not a model's text


class DecisionView(Contract):
    """The parts of a Decision Card (schemas/decision_card.schema.json) that
    "Why did you do this?" shows."""

    decision_id: str
    agent: str
    autonomy_level: AutonomyLevel
    inputs: list[str]  # ids of the bills, uploads or cases the step read
    rule_ref: str | None = None  # rule id and pack, for the CA
    confidence: Literal["high", "low"]
    verifier: Literal["passed", "rejected"]
    approval: Decided | None = None
    explanation: Explanation | None = None  # ADDED
    model: DecisionModel | None = None  # ADDED (S2 PR 5)
    # ADDED (S2 PR 5): from the step's audit event, because the card holds neither
    summary: str | None = None  # the step's English line
    amount: Money | None = None  # the rupee amount the step was about, from the rules
    message: "Draft | None" = None  # the message the step wrote


# ---------- ADDED (S2 PR 4): who does what ----------


class PromptRef(Contract):
    id: str
    version: int
    sha256: str


ToolKind = Literal["read", "internal", "external"]


class AgentInfo(Contract):
    """One agent from the registry (`GET /api/agents`), so a screen can show who does what."""

    id: str  # e.g. "chaser"
    name: str  # e.g. "Chaser"
    job: str  # English
    card_agent: Literal["DOCUMENT", "EXCEPTION", "RESOLUTION", "WATCHER"]  # the code on its cards
    tools: list[str]
    # per tool: looks only, changes something in the app, or affects someone outside
    tool_kinds: dict[str, ToolKind]
    max_level: AutonomyLevel  # the most it may ever do; L3 does not exist
    prompts: list[PromptRef]
    registry_version: int


# ---------- The snapshot ----------


class StorySnapshot(Contract):
    """Everything a screen can show, as of one date."""

    as_of: IsoDate
    data_window: DataWindow
    business: Business
    people: list[Person]
    suppliers: list[Supplier]
    bills: list[Bill]
    month: MonthFigures
    calendar: MonthCalendar
    cases: list[Case]
    latest_capture: Capture | None
    ca_flags: list[CaFlag]
    uploads: list[UploadRecord]
    close: MonthClose | None
    passport_id: str
    # ADDED (S2 §2.3)
    plan: list[PlanItem] | None = None
    feed: list[FeedItem] | None = None
    proposals: list[Proposal] | None = None
    learned_rules: list[LearnedRule] | None = None


# ---------- Actions (writes) ----------


class _Act(Contract):
    pass


class MessageOpened(_Act):
    type: Literal["message_opened"]
    case_id: str
    round: Literal[1, 2]
    lang: Lang


class MessageSent(_Act):
    type: Literal["message_sent"]
    case_id: str
    round: Literal[1, 2]


class CallChosen(_Act):
    type: Literal["call_chosen"]
    case_id: str


class UnknownDecided(_Act):
    type: Literal["unknown_decided"]
    case_id: str
    choice: OwnerImsChoice


class UnknownDecisionUndone(_Act):
    type: Literal["unknown_decision_undone"]
    case_id: str


class CaptureConfirmed(_Act):
    type: Literal["capture_confirmed"]
    bill_id: str


class DepositConfirmed(_Act):
    type: Literal["deposit_confirmed"]
    period: Period


class PortalActionRecorded(_Act):
    type: Literal["portal_action_recorded"]
    case_id: str


class CaDecided(_Act):
    type: Literal["ca_decided"]
    flag_id: str
    option: str
    note: str


class SignedOff(_Act):
    type: Literal["signed_off"]
    period: Period
    note: str


# ADDED (S2 §2.3)


class CaptureCorrected(_Act):
    """The person corrects what was READ from a bill (a new extraction version). The stored
    original never changes; an amount is never taken from voice without this confirmation."""

    type: Literal["capture_corrected"]
    bill_id: str
    field: str
    value: str


class ProposalApproved(_Act):
    type: Literal["proposal_approved"]
    proposal_id: str
    edited_text: str | None = None


class ProposalSkipped(_Act):
    type: Literal["proposal_skipped"]
    proposal_id: str


class RuleAccepted(_Act):
    type: Literal["rule_accepted"]
    rule_id: str


class RuleDeclined(_Act):
    type: Literal["rule_declined"]
    rule_id: str


class RuleCaApproved(_Act):
    type: Literal["rule_ca_approved"]
    rule_id: str
    note: str


class CaseClosed(_Act):
    """Decision D1: the CA, or the owner if no CA is linked, closes a verified case."""

    type: Literal["case_closed"]
    case_id: str
    note: str


class StepUndone(_Act):
    """Undo a reversible (L0 or L1) step from the feed. An L2 step is not undone this way."""

    type: Literal["step_undone"]
    feed_id: str


Action = Annotated[
    MessageOpened
    | MessageSent
    | CallChosen
    | UnknownDecided
    | UnknownDecisionUndone
    | CaptureConfirmed
    | DepositConfirmed
    | PortalActionRecorded
    | CaDecided
    | SignedOff
    | CaptureCorrected
    | ProposalApproved
    | ProposalSkipped
    | RuleAccepted
    | RuleDeclined
    | RuleCaApproved
    | CaseClosed
    | StepUndone,
    Field(discriminator="type"),
]


class Recorded(Contract):
    by: PersonId
    at: IsoDate  # the business date the action is filed under
    time: str  # HH:MM IST, wall clock


class ActionResult(Contract):
    snapshot: StorySnapshot
    recorded: Recorded


# ---------- Me ----------


class Prefs(Contract):
    lang: Lang


class Me(Contract):
    person: Person
    business_ids: list[str]
    prefs: Prefs
    demo: bool  # signed in with the demo header (sample businesses only), labelled on screen


# ---------- ADDED: imports, trace, runs, supplier page, demo ----------


class ImportOut(Contract):
    id: str
    kind: UploadKind
    period: Period
    received_on: IsoDate
    by: PersonId
    badge: DataBadge
    file_name: str
    sha256: str
    record_count: int
    findings: list[str]


TraceLineKind = Literal["sale", "return_record", "bill", "setoff_step", "hold"]


class TraceLine(Contract):
    ref: str  # sales record, return record, bill or case id
    kind: TraceLineKind
    label: str  # English
    igst: Money
    cgst: Money
    sgst: Money
    included: bool
    reason: str  # why it is in or out (e.g. "held: rate case rate-hosur-004")


class TraceFigure(Contract):
    value: Money
    lines: list[TraceLine]
    packs: list[PackRef]


class FigureTrace(Contract):
    """Every figure on the khata page, broken down into the records behind it."""

    period: Period
    as_of: IsoDate
    basis: Literal["estimate_ims", "final_2b"]
    tax_collected: TraceFigure
    credit_confirmed: TraceFigure
    stuck: TraceFigure
    to_pay: TraceFigure
    to_pay_if_fixed: TraceFigure
    credit_if_fixed: TraceFigure


class RunsResult(Contract):
    as_of: IsoDate
    ran: list[PlanItem]  # runs executed by this call, in date order
    already_done: list[str]  # plan item ids that had run before (the call is idempotent)


class SupplierResponseIn(Contract):
    choice: Literal["added", "something_wrong"]
    note: str | None = None


class SupplierResponseOut(Contract):
    """Recorded as evidence on the case (`supplier_said`). It never closes a case."""

    case_id: str
    recorded_on: IsoDate
    simulated: bool


class SupplierLinkOut(Contract):
    """The link the owner sends so the supplier can answer. `path` is a page of the web app."""

    case_id: str
    round: Literal[1, 2]
    token: str
    path: str


class SupplierPageOut(Contract):
    """What /s/<token> shows: the supplier's own bill and who is asking. Nothing else."""

    case_id: str
    round: Literal[1, 2]
    business_name: str
    supplier_name: str
    bill_no: str
    bill_date: IsoDate
    total: Money | None
    lang: Lang
    simulated: bool


class DemoResetOut(Contract):
    business_id: str  # the fresh copy; at most the last 10 copies are kept listed


# ---------- ADDED (S3, PR 10): Ask Kaaval ----------

RefusalReason = Literal["itc_eligibility", "legal_advice", "filing", "out_of_scope"]


class AskIn(Contract):
    question: Annotated[str, StringConstraints(strip_whitespace=True, min_length=1, max_length=500)]
    lang: Lang | None = None  # default: the person's language


class Refusal(Contract):
    reason: RefusalReason


class Answer(Contract):
    """An answer from the business's own facts. It never acts and changes nothing (L0)."""

    lang: Lang
    text: str  # in `lang`: the model's sentence, or the standard wording
    citations: list[str]  # refs in `ai_written.facts` that the answer rests on
    refused: Refusal | None = None
    ai_written: AiWritten


class VoiceTranscribeOut(Contract):
    """Verbatim speech-to-text transcript for user inspection before asking or acting."""

    transcript: str
    lang: Lang
    provider: str
    model: str
    latency_ms: int


class VoiceSynthesizeIn(Contract):
    """Text-to-speech request for short spoken replies (audio/wav)."""

    text: Annotated[str, StringConstraints(strip_whitespace=True, min_length=1, max_length=2500)]
    lang: Lang | None = None


class AskTraceFact(Contract):
    ref: str
    label: str
    value: str


class AskTraceStep(Contract):
    """Deterministic milestone streamed while Ask Kaaval checks books and drafts a reply."""

    id: Literal["scope_guard", "retrieve_snapshot", "facts_retrieved", "draft_model", "verifier"]
    status: Literal["running", "done"]
    runtime: str | None = None
    model: str | None = None
    provider: str | None = None
    fallback: bool | None = None
    decision_id: str | None = None
    card_hash: str | None = None
    passed: bool | None = None
    reason: RefusalReason | None = None
    bills: int | None = None
    cases: int | None = None
    proposals: int | None = None
    period: str | None = None
    total_facts: int | None = None
    facts: list[AskTraceFact] = []
    checks: dict[str, bool] = {}
