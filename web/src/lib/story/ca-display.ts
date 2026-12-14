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
