/**
 * The data contract: what every owner, bookkeeper and CA screen reads.
 *
 * Screens read only through `useStory()` (see `repo.ts`) and write only through `act()`.
 * Today both are filled from the sample business in `src/lib/mock/`. When the API is wired,
 * the same shapes come from the backend, so the screens don't change. The contract is
 * written up for the backend in docs/plans/S1-mock-v3.md ("Data contract").
 *
 * Money is a decimal string in rupees ("9000.00"). The browser never does money
 * arithmetic: every figure is either copied from a bill or produced by the rules
 * (AGENTS.md non-negotiable 1).
 */

export type Money = string;
/** ISO date, yyyy-mm-dd. */
export type IsoDate = string;
export type Lang = "ta" | "kn" | "hi" | "en";
export type PersonId = string;

/** Every figure on screen says where it came from. */
export interface Sourced<T> {
  value: T;
  source: string;
  /** A story figure that is not a measurement (shown with a "sample" mark). */
  illustrative?: boolean;
}

/** Where a piece of data came from. Shown as a badge wherever the data appears. */
export type DataBadge = "SAMPLE" | "USER_UPLOADED";

export interface Business {
  id: string;
  name: string;
  town: string;
  state: string;
  stateCode: string;
  gstin: string;
  scheme: "regular";
  filing: "monthly";
  /** Synthetic sample business (always true in the mock). */
  sample: boolean;
}

/** Who signs in and gets a home of their own. `family` helps the owner (e.g. photographs bills). */
export type Role = "owner" | "bookkeeper" | "ca" | "family";

export interface Person {
  id: PersonId;
  name: string;
  role: Role;
  /** Default language for this person; their own explicit choice always wins (see session). */
  lang: Lang;
}

export interface Supplier {
  id: string;
  name: string;
  city: string;
  state: string;
  gstin: string;
  /** The language the supplier's messages go out in (learned on first chase). */
  lang: Lang;
  /** null: open WhatsApp with the message only and let the owner pick the contact. */
  waNumber: string | null;
}

export interface BillLine {
  hsn: string;
  description: string;
  quantity: string;
  unit: string;
  unitPrice: Money;
  taxable: Money;
  cgst: Money;
  sgst: Money;
  igst: Money;
  cgstRate: string;
  sgstRate: string;
  igstRate: string;
}

export interface Bill {
  /** Manifest id, e.g. "hosur-013". */
  id: string;
  invoiceNumber: string;
  invoiceDate: IsoDate;
  supplierId: string;
  placeOfSupply: string;
  taxable: Money;
  cgst: Money;
  sgst: Money;
  igst: Money;
  tax: Money;
  total: Money;
  lines: BillLine[];
  /** The original, as stored (synthetic HTML rendering of the bill). */
  imageUrl: string;
  /** SHA-256 of the stored original (manifest `html_sha256`). */
  sha256: string;
  badge: DataBadge;
  source: string;
}

/** The khata page: the owner's month in four numbers. */
export interface MonthFigures {
  /** Tax period, yyyy-mm. */
  period: string;
  taxCollected: Money;
  creditConfirmed: Money;
  stuck: Money;
  toPay: Money;
  /** Cash to pay had the stuck bill reached the 2B by the cut-off. */
  toPayIfFixed: Money;
  /** Credit used had the stuck bill reached the 2B by the cut-off. */
  creditIfFixed: Money;
  /** Supplier filing cut-off for this period's 2B. */
  fixBy: IsoDate;
  /** Deposit and 3B due date. */
  payBy: IsoDate;
  /** Whether the numbers are final (2B out) or an estimate from the IMS/2A view. */
  basis: "estimate_ims" | "final_2b";
  /** The cases behind the "stuck" figure. */
  stuckCaseIds: string[];
  source: string;
}

/**
 * The month's fixed dates, for the timeline strip. In production these come from the
 * rule pack's timing windows (AGENTS.md non-negotiable 9), never from the UI.
 */
export type CalendarMarkKind =
  | "kaaval_check" // the 8th: Kaaval checks what suppliers have filed
  | "supplier_cutoff" // the 11th: supplier's last day for this month's list
  | "gov_list" // the 14th: the government's credit list (GSTR-2B)
  | "pay_by" // the 20th: deposit and 3B
  | "next_gov_list"; // next month's 14th: where a late fix shows up

export interface CalendarMark {
  date: IsoDate;
  kind: CalendarMarkKind;
}

export interface MonthCalendar {
  period: string;
  marks: CalendarMark[];
  source: string;
}

// ---------- Cases ----------

export type CaseKind = "supplier_chase" | "unknown_record" | "rate_mismatch";

export type ChaseStage =
  | "chase_now" // before the cut-off: one tap can still save this month's cash
  | "missed" // cut-off passed: pay now, back next month
  | "closed"; // the supplier's fix is in the government record

export type CaseEventKind =
  | "flagged"
  | "chase_opened"
  | "cutoff_missed"
  | "carried"
  | "rechase_opened"
  | "supplier_filed"
  | "verified"
  | "owner_decided"
  | "ca_decided"
  | "held"
  | "drafted"
  | "supplier_said"
  | "closed";

export interface CaseEvent {
  at: IsoDate;
  kind: CaseEventKind;
  /** English, for the CA's case log. */
  note: string;
  /** Evidence this event rests on (upload or bill id). */
  evidenceRef?: string;
  /** Set when a person acted (autonomy L2: user and time recorded). */
  by?: PersonId;
  time?: string;
}

/** A bill the supplier hasn't reported (supplier chase). */
export interface ChaseCase {
  id: string;
  kind: "supplier_chase";
  billId: string;
  supplierId: string;
  amountAtStake: Money;
  stage: ChaseStage;
  /** The cut-off that matters at the current date. */
  fixBy: IsoDate;
  /** The next 2B date the fix would appear in. */
  checkOn: IsoDate;
  /** s.16(4) last date to claim this credit. */
  lastClaimDate: IsoDate;
  /** Day the owner was first asked to chase. */
  chasedOn: IsoDate;
  /** The second reminder, once the case is past its first cut-off and closed. */
  rechasedOn?: IsoDate;
  /** The return in which credit that came back late is claimed. */
  claimReturnDue: IsoDate;
  /** Day the supplier filed (known only once verified). */
  fixedOn?: IsoDate;
  verifiedOn?: IsoDate;
  events: CaseEvent[];
  /** English notes behind "For your CA". */
  caNotes: string[];
}

export type OwnerImsChoice = "reject" | "pending" | "mine";

/** A record on the owner's GSTIN that matches no bill ("someone used your number"). */
export interface UnknownRecordCase {
  id: string;
  kind: "unknown_record";
  supplierLabel: string;
  supplierGstinMasked: string;
  supplierTown: string;
  description: string;
  taxable: Money;
  tax: Money;
  seenIn: string;
  seenOn: IsoDate;
  /** IMS deemed acceptance if nobody acts. */
  deemedAcceptOn: IsoDate;
  recommended: "reject";
  status: "awaiting_owner" | "owner_decided" | "deemed_accepted";
  decision?: OwnerImsChoice;
  /** Who decided and when. `assumed` marks the sample story's default, not a tap. */
  decided?: { on: IsoDate; by: PersonId; time?: string; assumed?: boolean };
  /** The bookkeeper recorded the owner's choice on the GST portal (IMS). */
  portalDone?: { on: IsoDate; by: PersonId; time?: string; assumed?: boolean };
  source: string;
}

/** A bill whose printed rate differs from the rule pack (held out of the four numbers). */
export interface RateCase {
  id: string;
  kind: "rate_mismatch";
  billId: string;
  hsn: string;
  printedRate: string;
  ruleRate: string;
  /** IGST at the printed rate (from the bill). */
  printedTax: Money;
  /** IGST at the rule rate. Display fixture until the TAX_RATE rule result carries it. */
  ruleTax: Money;
  rulePack: { id: string; version: number; status: "VERIFIED" | "UNVERIFIED"; effectiveFrom: IsoDate; citation: string };
  /** "closed": the CA closed the case (see `passportClosed`). */
  status: "held" | "closed";
  source: string;
  caNotes: string[];
  passportClosed?: Decided;
}

export type Case = ChaseCase | UnknownRecordCase | RateCase;

/** An accountant-only judgement (never concluded by the app). */
export interface CaFlag {
  id: string;
  title: string;
  detail: string;
  amount: Money;
  ruleRef: string;
  options: { id: string; label: string }[];
  source: string;
}

export type UploadKind = "IMS_2A_VIEW" | "GSTR_2B" | "BILLS" | "BANK_STATEMENT";

export interface UploadRecord {
  id: string;
  kind: UploadKind;
  /** Tax period, yyyy-mm. */
  period?: string;
  at?: IsoDate;
  by?: PersonId;
  badge?: DataBadge;
  fileName?: string;
  /** Roadmap items are shown as "coming soon", never as working samples. */
  roadmap?: boolean;
  /** Short English facts for the CA and bookkeeper; translated labels wrap them on screen. */
  findings?: string[];
}

export interface MonthClose {
  closedOn: IsoDate;
  ownerMinutes: Sourced<number>;
  /** The CA's sign-off assumed by the sample story (shown labelled), when nobody signed in the demo. */
  caSignedOff?: { on: IsoDate; by: PersonId };
}

/** The latest bill photographed or forwarded, waiting for the owner's read-back tap. */
export interface Capture {
  billId: string;
  /** The rate case raised on it, if any. */
  caseId?: string;
}

/** Everything a screen can show, as of one date. */
export interface StorySnapshot {
  asOf: IsoDate;
  /** The dates the sample data covers; outside them the UI says so. */
  dataWindow: { from: IsoDate; to: IsoDate };
  business: Business;
  people: Person[];
  suppliers: Supplier[];
  bills: Bill[];
  month: MonthFigures;
  calendar: MonthCalendar;
  cases: Case[];
  latestCapture: Capture | null;
  caFlags: CaFlag[];
  uploads: UploadRecord[];
  close: MonthClose | null;
  /** The CA's evidence pack for this month. */
  passportId: string;
  /** P3, the agentic layer. Optional: a screen shows nothing when absent. */
  plan?: PlanItem[];
  feed?: FeedItem[];
  proposals?: Proposal[];
  learnedRules?: LearnedRule[];
}

// ---------- The agentic layer (P3; shapes mirror backend/app/api/models/story.py) ----------

/**
 * The facts behind a plan, feed or proposal line, so the screen can write the line in the
 * reader's language. Ids point at records in the same snapshot; `caseId` and `ruleId` stay on
 * the item itself. The item's English text is for the CA's log.
 */
export interface LineParams {
  billId?: string;
  supplierId?: string;
  uploadId?: string;
  /** From the rules, never computed on screen. */
  amount?: Money;
  count?: number;
  /** The date the line talks about, e.g. a cut-off. */
  date?: IsoDate;
  /** Which chase reminder. */
  round?: 1 | 2;
  /** What a person did: an Action `type`. */
  action?: Action["type"];
  /** The option a person picked. */
  answer?: string;
}

/** The month's scheduled agent runs: 8th, 9th, 11th, 14th, 20th, next 14th. */
export type RunKind = "ims_check" | "chase" | "cutoff_check" | "gov_list" | "deposit" | "closure_check";

/** One scheduled run, ticked once it has run. */
export interface PlanItem {
  id: string;
  runKind: RunKind;
  dueOn: IsoDate;
  status: "due" | "done" | "waiting_data" | "skipped";
  ranOn?: IsoDate;
  /** English; the screen shows its own words for `runKind`. */
  summary: string;
  decisionIds: string[];
  params?: LineParams;
}

/** "rule_applied": a learned rule was used; the item carries `ruleId` and can be undone. */
export type FeedKind =
  | "bill_read"
  | "returns_matched"
  | "mismatch_found"
  | "message_drafted"
  | "reminder"
  | "figures_updated"
  | "case_verified"
  | "rule_learned"
  | "person_acted"
  | "rule_applied";

export interface FeedActor {
  type: "agent" | "person" | "system";
  /** Agent name (EXCEPTION, RESOLUTION, WATCHER, DOCUMENT) or a person id. */
  id: string;
}

/** What Kaaval (or a person) did. "Why did you do this?" opens `decisionId`. */
export interface FeedItem {
  id: string;
  at: IsoDate;
  time?: string;
  kind: FeedKind;
  actor: FeedActor;
  /** English, for the CA's log; the owner's screen builds its own line from kind and refs. */
  summary: string;
  caseId?: string;
  decisionId?: string;
  evidenceRefs: string[];
  /** The learned rule a `rule_applied` item used. */
  ruleId?: string;
  /** Autonomy of the step. L0–L1 can be undone; L2 carries its approval. */
  level?: "L0" | "L1" | "L2";
  /** Set when a person undid an L0–L1 step. */
  undone?: { by: PersonId; on: IsoDate; time: string };
  params?: LineParams;
}

/** One fact a text was written from. Code builds it; `ref` is what a citation names. */
export interface AiFact {
  ref: string;
  label: string;
  value: string;
}

/** The marker on text a model may have written. Show the facts under the text. */
export interface AiWritten {
  /** The model, or "template" when no model was called. */
  model: string;
  provider: string;
  promptId: string;
  promptVersion?: number;
  /** True: the text is the standard wording, not a model's. */
  fallback: boolean;
  facts: AiFact[];
}

export interface Draft {
  lang: Lang;
  text: string;
  factLine: string;
  templateId: string;
  aiWritten?: AiWritten;
}

export interface Decided {
  by: PersonId;
  on: IsoDate;
  time: string;
}

/**
 * "confirm_reading": low confidence asks one question with two big answers.
 * "confirm_match": the same shape, asking whether a government record is this bill.
 */
export type ProposalKind =
  | "send_chase"
  | "ims_action"
  | "upload_needed"
  | "remember_rule"
  | "close_case"
  | "confirm_reading"
  | "confirm_match";

/** Something Kaaval wants to do that needs a person (L2). Approving records who and when. */
export interface Proposal {
  id: string;
  at: IsoDate;
  agent: "EXCEPTION" | "RESOLUTION" | "WATCHER";
  kind: ProposalKind;
  caseId?: string;
  ruleId?: string;
  /** English, for the log; the screen builds its own line. */
  why: string;
  decisionId: string;
  draft?: Draft;
  approverRoles: Role[];
  status: "pending" | "approved" | "skipped";
  decided?: Decided;
  /** With `confirm_reading` or `confirm_match`: the bill, the field and the two answers. */
  question?: { billId: string; field: string; options: string[]; answer?: string };
  params?: LineParams;
}

/** A rule remembered after a correction. Never auto-applied before a person accepts it. */
export interface LearnedRule {
  id: string;
  version: number;
  title: string;
  scope: string;
  effect: string;
  changesTaxOutcome: boolean;
  status: "proposed" | "active" | "declined" | "awaiting_ca";
  proposedOn: IsoDate;
  proposedFrom: string;
  acceptedBy?: Decided;
  caApprovedBy?: Decided;
  source: string;
}

/**
 * `GET /api/decisions/{id}`: the parts of a Decision Card
 * (schemas/decision_card.schema.json) that "Why did you do this?" shows.
 */
export interface DecisionView {
  decisionId: string;
  agent: string;
  autonomyLevel: "L0" | "L1" | "L2";
  /** Ids of bills, uploads or cases the step read. */
  inputs: string[];
  /** Rule id and pack, for the CA. */
  ruleRef?: string;
  confidence: "high" | "low";
  verifier: "passed" | "rejected";
  approval?: Decided;
  /** "Why did you do this?" in the reader's language, written from the card only. */
  explanation?: Explanation;
  /** What wrote the step. */
  model?: DecisionModel;
  /** The step's English line. */
  summary?: string;
  /** The rupee amount the step was about, from the rules. */
  amount?: Money;
  /** The message the step wrote. */
  message?: Draft;
}

/** What wrote a step: a model, or the standard template (`fallback`). */
export interface DecisionModel {
  name: string;
  promptId: string;
  /** Absent when that exact prompt file is no longer in the library. */
  promptVersion?: number;
  runtime?: "local" | "lyzr";
  fallback: boolean;
}

/** The Explainer's answer to "Why?". `fallback`: the standard wording, not the model's. */
export interface Explanation {
  lang: Lang;
  text: string;
  templateId: string;
  fallback: boolean;
  aiWritten?: AiWritten;
}

export interface PromptRef {
  id: string;
  version: number;
  sha256: string;
}

/** What a tool can reach: only look, change something in the app, or affect someone outside. */
export type ToolKind = "read" | "internal" | "external";

/** `GET /api/agents`: one agent from the registry, so a screen can show who does what. */
export interface AgentInfo {
  /** e.g. "chaser" */
  id: string;
  /** e.g. "Chaser" */
  name: string;
  /** English. */
  job: string;
  /** The code on this agent's Decision Cards and feed items. */
  cardAgent: "DOCUMENT" | "EXCEPTION" | "RESOLUTION" | "WATCHER";
  tools: string[];
  /** The kind of each tool in `tools`, by name. */
  toolKinds: Record<string, ToolKind>;
  /** The most it may ever do; L3 does not exist. */
  maxLevel: "L0" | "L1" | "L2";
  prompts: PromptRef[];
  registryVersion: number;
}

// ---------- Actions (writes) ----------

/**
 * Everything a person can do. Each action is recorded with who and when (autonomy L2:
 * AGENTS.md non-negotiable 2). Nothing here files, pays or changes an original amount (L3).
 */
export type Action =
  | { type: "message_opened"; caseId: string; round: 1 | 2; lang: Lang }
  | { type: "message_sent"; caseId: string; round: 1 | 2 }
  | { type: "call_chosen"; caseId: string }
  | { type: "unknown_decided"; caseId: string; choice: OwnerImsChoice }
  | { type: "unknown_decision_undone"; caseId: string }
  | { type: "capture_confirmed"; billId: string }
  | { type: "deposit_confirmed"; period: string }
  | { type: "portal_action_recorded"; caseId: string }
  | { type: "ca_decided"; flagId: string; option: string; note: string }
  | { type: "signed_off"; period: string; note: string }
  // P3 (mirror PR #46)
  | { type: "capture_corrected"; billId: string; field: string; value: string }
  | { type: "proposal_approved"; proposalId: string; editedText?: string }
  | { type: "proposal_skipped"; proposalId: string }
  | { type: "rule_accepted"; ruleId: string }
  | { type: "rule_declined"; ruleId: string }
  | { type: "rule_ca_approved"; ruleId: string; note: string }
  // Undo a reversible (L0–L1) step from the feed.
  | { type: "step_undone"; feedId: string }
  // The CA, or the owner if no CA is linked, closes a case.
  | { type: "case_closed"; caseId: string; note: string };

// ---------- Supplier page (Simulated) ----------

export interface SupplierLinkOut {
  caseId: string;
  round: 1 | 2;
  token: string;
  path: string; // "/s/<token>"
}

export interface SupplierPageOut {
  caseId: string;
  round: 1 | 2;
  businessName: string;
  supplierName: string;
  billNo: string;
  billDate: string;
  total: Money | null;
  lang: Lang;
  simulated: boolean;
}

// ---------- A person's own chat app (S3) ----------

export type ChannelName = "telegram";

export interface LinkedChannel {
  channel: ChannelName;
  linkedAt: string; // ISO 8601 with offset
}

export interface MyChannels {
  available: ChannelName[]; // set up on the server; empty: show no "Connect" button
  linked: LinkedChannel[];
}

// One use, short-lived. Opening deepLink and pressing Start connects that chat.
export interface ChannelLinkCode {
  code: string;
  deepLink: string; // https://t.me/<bot>?start=<code>
  expiresAt: string;
}

// ---------- Ask Kaaval (S3) ----------

export type RefusalReason = "itc_eligibility" | "legal_advice" | "filing" | "out_of_scope";

export interface AskIn {
  question: string; // 1 to 500 characters
  lang?: Lang; // default: the person's language
}

export interface Refusal {
  reason: RefusalReason;
}

// From the business's own facts only. It never acts.
export interface Answer {
  lang: Lang;
  text: string; // in `lang`: the model's sentence, or the standard wording
  citations: string[]; // refs in aiWritten.facts that the answer rests on
  refused?: Refusal;
  aiWritten: AiWritten;
}

export interface VoiceTranscribeOut {
  transcript: string;
  lang: Lang;
  provider: string;
  model: string;
  latencyMs: number;
}

export interface VoiceSynthesizeIn {
  text: string;
  lang?: Lang;
}

export interface AskTraceFact {
  ref: string;
  label: string;
  value: string;
}

export type AskTraceStepId =
  | "scope_guard"
  | "retrieve_snapshot"
  | "facts_retrieved"
  | "draft_model"
  | "verifier";

export interface AskTraceStep {
  id: AskTraceStepId;
  status: "running" | "done";
  runtime?: string;
  model?: string;
  provider?: string;
  fallback?: boolean;
  decisionId?: string;
  cardHash?: string;
  passed?: boolean;
  reason?: RefusalReason;
  bills?: number;
  cases?: number;
  proposals?: number;
  period?: string;
  totalFacts?: number;
  facts?: AskTraceFact[];
  checks?: Record<string, boolean>;
}
