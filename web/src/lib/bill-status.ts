export type BillStatusKey = "uploaded" | "reading" | "checked" | "needs_you";

export type RuleOutcomeStatus = "PASS" | "FAIL" | "UNCERTAIN";

export interface DeriveBillStatusInput {
  /** Rule statuses returned for this document, or null/undefined if no results exist yet. */
  ruleStatuses?: readonly RuleOutcomeStatus[] | null;
  /** Whether processing (/process) has been triggered for this document. */
  processingStarted?: boolean;
}

/**
 * Single source of truth mapping API document/result data to one of the four
 * owner-facing status chips: Uploaded, Reading, Checked, Needs you.
 */
export function deriveBillStatus(input: DeriveBillStatusInput): BillStatusKey {
  const { ruleStatuses, processingStarted } = input;

  if (ruleStatuses && ruleStatuses.length > 0) {
    const hasIssue = ruleStatuses.some(
      (status) => status === "FAIL" || status === "UNCERTAIN"
    );
    return hasIssue ? "needs_you" : "checked";
  }

  if (processingStarted) {
    return "reading";
  }

  return "uploaded";
}
