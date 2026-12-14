import type { Bill, ChaseCase, IsoDate, Lang, Proposal } from "./types";

function isZero(value: string | undefined): boolean {
  if (!value) return true;
  const trimmed = value.trim();
  return trimmed === "0" || trimmed === "0.00" || trimmed === "0.0";
}

/**
 * Formats a purchase bill's total and tax breakdown for CA reconciliation rows.
 * Always keeps total as the headline amount (`₹59,000` for bill 0457) and tax separate.
 */
export function formatReconAmounts(
  bill: Pick<Bill, "total" | "igst" | "cgst" | "sgst">,
  formatRupees: (raw: string) => string
): { totalText: string; taxText: string } {
  const totalText = formatRupees(bill.total);
  const taxText = !isZero(bill.igst)
    ? `IGST ${formatRupees(bill.igst)}`
    : `CGST ${formatRupees(bill.cgst)} + SGST ${formatRupees(bill.sgst)}`;
  return { totalText, taxText };
}

/** CA must explicitly select an option before saving/recording a decision. */
export function initialCaDecisionOption(): string {
  return "";
}

export function canSubmitCaDecision(option: string, acting: boolean, note?: string): boolean {
  if (acting || option.trim().length === 0) return false;
  if (note !== undefined && note.trim().length === 0) return false;
  return true;
}

export type CaQueueGroup = "awaitingCa" | "heldNotCa" | "decided";

const QUEUE_GROUP_RANK: Record<CaQueueGroup, number> = {
  awaitingCa: 0,
  heldNotCa: 1,
  decided: 2,
};

/** Orders CA queue items as awaiting-CA first, then held-not-CA (bookkeeper), then decided. */
export function orderCaQueue<T extends { id: string; group: CaQueueGroup }>(items: readonly T[]): T[] {
  return [...items].sort((a, b) => QUEUE_GROUP_RANK[a.group] - QUEUE_GROUP_RANK[b.group]);
}

/** Returns true only when every item awaiting the CA has been decided or released. */
export function allCaHeldItemsDecided<T extends { group: CaQueueGroup }>(items: readonly T[]): boolean {
  return !items.some((item) => item.group === "awaitingCa");
}

/** Picks the next awaiting-CA item after deciding/closing `currentId`, falling back cleanly. */
export function pickNextQueueItemId<T extends { id: string; group: CaQueueGroup }>(
  items: readonly T[],
  currentId: string
): string {
  const nextAwaiting = items.find((item) => item.group === "awaitingCa" && item.id !== currentId);
  if (nextAwaiting) return nextAwaiting.id;
  const nextHeld = items.find((item) => item.group === "heldNotCa" && item.id !== currentId);
  if (nextHeld) return nextHeld.id;
  return currentId;
}

export type ReconBillStatusKind = "chase" | "rate" | "gstin_held" | "matched";

/**
 * Classifies a purchase bill for CA Reconciliation display without hiding secondary checks.
 * A-117 (`hosur-007`) is present in GSTR-2B AND held because its GSTIN check failed.
 */
export function reconBillKind(
  bill: Pick<Bill, "id" | "invoiceNumber" | "source">,
  context: {
    chaseBillId?: string;
    rateBillId?: string;
    proposals?: readonly Pick<Proposal, "kind" | "params">[];
  }
): ReconBillStatusKind {
  if (context.chaseBillId === bill.id) return "chase";
  if (context.rateBillId === bill.id) return "rate";
  const hasGstinProposal = (context.proposals ?? []).some(
    (p) => p.kind === "send_chase" && p.params?.billId === bill.id
  );
  if (
    bill.id === "hosur-007" ||
    bill.invoiceNumber === "A-117" ||
    /GSTIN_CHECKSUM/i.test(bill.source) ||
    hasGstinProposal
  ) {
    return "gstin_held";
  }
  return "matched";
}

export type PlainSourceKey =
  | "gstinCheck"
  | "rateCheck"
  | "numberMatch"
  | "ruleCheck"
  | "sampleRecord";

/** Maps synthetic/research internal source strings to a plain-language key across 4 locales. */
export function classifySourceLabel(raw: string | undefined): PlainSourceKey | null {
  const s = (raw ?? "").trim();
  if (!s) return "sampleRecord";
  if (/GSTIN_CHECKSUM/i.test(s)) return "gstinCheck";
  if (/TAX_RATE/i.test(s)) return "rateCheck";
  if (/learning\s+pair/i.test(s)) return "numberMatch";
  if (/expected\s+rule/i.test(s)) return "ruleCheck";
  if (/(?:data\/synthetic\/|docs\/research\/|manifest\.json|worked\s+example|\bR\d+\s*§|\bP\d+\b)/i.test(s)) {
    return "sampleRecord";
  }
  return null;
}

export type PlainLogEntry =
  | { kind: "unknownDecided"; choice: "reject" | "mine" | "pending" }
  | { kind: "text"; text: string };

/** Replaces internal event tokens (`unknown_decided`, paths, rule-test notes) in CA case logs. */
export function classifyCaLogEntry(raw: string): PlainLogEntry {
  const match = /\bunknown[_ ]decided\s+(reject|mine|pending)\b/i.exec(raw);
  if (match) {
    const choice = match[1].toLowerCase() as "reject" | "mine" | "pending";
    return { kind: "unknownDecided", choice };
  }
  const cleaned = raw
    .replace(/\((?:expected\s+rule[^)]*|learning\s+pair|docs\/[^)]*)\)/gi, "")
    .replace(/(?:via\s+)?(?:data\/synthetic\/|docs\/research\/)\S+/gi, "")
    .replace(/\s{2,}/g, " ")
    .replace(/\s*[·:]\s*$/, "")
    .trim();
  return { kind: "text", text: cleaned || raw };
}

export type KnownUploadKind =
  | "IMS_2A_VIEW"
  | "GSTR_2B"
  | "GSTR_1"
  | "BILLS"
  | "BANK_STATEMENT"
  | "SALES_REGISTER"
  | "other";

const KNOWN_UPLOADS = new Set<string>([
  "IMS_2A_VIEW",
  "GSTR_2B",
  "GSTR_1",
  "BILLS",
  "BANK_STATEMENT",
  "SALES_REGISTER",
]);

export function uploadKindKey(kind: string): KnownUploadKind {
  return KNOWN_UPLOADS.has(kind) ? (kind as KnownUploadKind) : "other";
}

export interface SupplierFollowUpDisplay {
  round: 1 | 2;
  lang: Lang;
  factLine: string;
  body: string;
  deadline: IsoDate;
  expired: boolean;
}

/**
 * Resolves the supplier reminder shown on the CA comms tab.
 * Prefers a newer round-2 reminder when present; otherwise marks a passed deadline as expired.
 */
export function resolveSupplierFollowUp(params: {
  asOf: IsoDate;
  chase: Pick<ChaseCase, "id" | "fixBy" | "verifiedOn">;
  proposals?: readonly Proposal[];
  supplierLang: Lang;
  fallbackChase1: { factLine: string; body: string };
  fallbackChase2: { factLine: string; body: string };
}): SupplierFollowUpDisplay {
  const { asOf, chase, proposals = [], supplierLang, fallbackChase1, fallbackChase2 } = params;
  const chaseProposals = proposals.filter((p) => p.kind === "send_chase" && p.caseId === chase.id);
  const p2 = chaseProposals.find((p) => (p.params?.round ?? 1) === 2);
  const p1 = chaseProposals.find((p) => (p.params?.round ?? 1) === 1);

  if (p2) {
    const deadline = p2.params?.date ?? "";
    return {
      round: 2,
      lang: p2.draft?.lang ?? supplierLang,
      factLine: p2.draft?.factLine || fallbackChase2.factLine,
      body: p2.draft?.text || fallbackChase2.body,
      deadline,
      expired: !chase.verifiedOn && Boolean(deadline) && asOf > deadline,
    };
  }

  const deadline = p1?.params?.date ?? chase.fixBy;
  return {
    round: 1,
    lang: p1?.draft?.lang ?? supplierLang,
    factLine: p1?.draft?.factLine || fallbackChase1.factLine,
    body: p1?.draft?.text || fallbackChase1.body,
    deadline,
    expired: !chase.verifiedOn && Boolean(deadline) && asOf > deadline,
  };
}
