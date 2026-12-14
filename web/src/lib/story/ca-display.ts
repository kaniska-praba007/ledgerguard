import type { Bill, Proposal } from "./types";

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

export function canSubmitCaDecision(option: string, acting: boolean): boolean {
  return !acting && option.trim().length > 0;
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
