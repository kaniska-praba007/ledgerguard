/**
 * The story contract: what every owner, munim and CA screen reads.
 *
 * Today `useStory()` fills it from the offline fixtures in `src/lib/mock/story/`.
 * When the API is wired, the same shapes come from the backend (passports, decision
 * cards, uploads), so the screens don't change.
 *
 * Money is a decimal string in rupees ("9000.00"). The browser never does money
 * arithmetic: every figure is either copied from a bill or produced by the rules
 * (AGENTS.md non-negotiable 1).
 */

export type Money = string;
/** ISO date, yyyy-mm-dd. */
export type IsoDate = string;
export type Lang = "ta" | "kn" | "hi" | "en";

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
  name: string;
  town: string;
  state: string;
  stateCode: string;
  gstin: string;
  scheme: "regular";
  filing: "monthly";
}

export interface Person {
  id: "ramesh" | "karthik" | "lakshmi" | "prakash";
  name: string;
  role: "owner" | "son" | "munim" | "ca";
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
  source: string;
}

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
  | "held";

export interface CaseEvent {
  at: IsoDate;
  kind: CaseEventKind;
  /** English, for the CA's case log. */
  note: string;
  /** Evidence this event rests on (upload or bill id). */
  evidenceRef?: string;
  /** Set when a person acted (autonomy L2: user and time recorded). */
  by?: Person["id"];
  time?: string;
}

/** A bill the supplier hasn't reported (supplier chase). */
export interface ChaseCase {
  id: string;
  billId: string;
  supplierId: string;
  amountAtStake: Money;
  stage: ChaseStage;
  /** The cut-off that matters at the current story date. */
  fixBy: IsoDate;
  /** The next 2B date the fix would appear in. */
  checkOn: IsoDate;
  /** s.16(4) last date to claim this credit. */
  lastClaimDate: IsoDate;
  /** Day the supplier filed (known only once verified). */
  fixedOn?: IsoDate;
  verifiedOn?: IsoDate;
  events: CaseEvent[];
}

/** A record on the owner's GSTIN that matches no bill ("someone used your number"). */
export interface UnknownRecord {
  id: string;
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
  source: string;
}

export type OwnerImsChoice = "reject" | "pending" | "mine";

/** A bill whose printed rate differs from the rule pack (held out of the four numbers). */
export interface RateCase {
  id: string;
  billId: string;
  hsn: string;
  printedRate: string;
  ruleRate: string;
  /** IGST at the printed rate (from the bill). */
  printedTax: Money;
  /** IGST at the rule rate. Display fixture until the TAX_RATE rule result carries it. */
  ruleTax: Money;
  rulePack: { id: string; version: number; status: "VERIFIED" | "UNVERIFIED"; effectiveFrom: IsoDate; citation: string };
  status: "held";
  source: string;
}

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
  by?: Person["id"];
  badge?: DataBadge;
  fileName?: string;
  /** Roadmap items are shown as "coming soon", never as working samples. */
  roadmap?: boolean;
  /** Short English facts for the CA and munim; translated labels wrap them on screen. */
  findings?: string[];
}

export interface MonthClose {
  closedOn: IsoDate;
  ownerMinutes: Sourced<number>;
}

/** Everything a screen can show, as of one story date. */
export interface StorySnapshot {
  asOf: IsoDate;
  business: Business;
  people: Person[];
  suppliers: Supplier[];
  bills: Bill[];
  month: MonthFigures;
  chase: ChaseCase;
  unknownRecord: UnknownRecord | null;
  rateCase: RateCase;
  caFlags: CaFlag[];
  uploads: UploadRecord[];
  close: MonthClose | null;
}
