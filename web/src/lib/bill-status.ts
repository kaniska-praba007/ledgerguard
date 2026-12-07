import type { components } from "@/lib/api-types";

export type BillStatusKey = "uploaded" | "reading" | "checked" | "needs_you";

export type RuleStatus = components["schemas"]["RuleStatus"];
export type ResultsOut = components["schemas"]["ResultsOut"];

export interface DeriveBillStatusInput {
  /** Results returned by GET /documents/{id}/results, or null if not yet processed (404). */
  results?: ResultsOut | null;
  /** True while POST /documents/{id}/process is in flight or queued offline. */
  processingStarted?: boolean;
}

/**
 * Single source of truth mapping API document/result data to one of the four
 * owner-facing status chips: Uploaded, Reading, Checked, Needs you.
 */
export function deriveBillStatus(input: DeriveBillStatusInput): BillStatusKey {
  const { results, processingStarted } = input;

  if (results) {
    if (results.rule_results.length > 0) {
      const hasIssue = results.rule_results.some(
        (r) => r.status === "FAIL" || r.status === "UNCERTAIN"
      );
      return hasIssue ? "needs_you" : "checked";
    }
    if (results.doc_type === "NOT_INVOICE" || results.extraction_id === null) {
      return "needs_you";
    }
    return "reading";
  }

  if (processingStarted) {
    return "reading";
  }

  return "uploaded";
}
