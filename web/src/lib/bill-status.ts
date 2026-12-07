import type { components } from "@/lib/api-types";

export type BillStatusKey = "uploaded" | "reading" | "checked" | "needs_you";

export type RuleStatus = components["schemas"]["RuleStatus"];
export type ResultsOut = components["schemas"]["ResultsOut"];

export interface DeriveBillStatusInput {
  /** Results returned by GET /documents/{id}/results, or null if not yet processed (404). */
  results?: ResultsOut | null;
  /** True while a run has been asked for and we are still waiting for it. */
  processingStarted?: boolean;
}

/**
 * Single source of truth mapping API document/result data to one of the four
 * owner-facing status chips: Uploaded, Reading, Checked, Needs you.
 */
export function deriveBillStatus(input: DeriveBillStatusInput): BillStatusKey {
  const { results, processingStarted } = input;

  if (processingStarted || results?.status === "PROCESSING") {
    return "reading";
  }
  if (!results) {
    return "uploaded";
  }
  // A failed run needs the owner even when an earlier run's rule results are still there.
  if (results.status === "FAILED" || results.rule_results.length === 0) {
    return "needs_you";
  }
  const hasIssue = results.rule_results.some(
    (r) => r.status === "FAIL" || r.status === "UNCERTAIN"
  );
  return hasIssue ? "needs_you" : "checked";
}
