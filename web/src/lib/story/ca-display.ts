import type { Bill } from "./types";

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
