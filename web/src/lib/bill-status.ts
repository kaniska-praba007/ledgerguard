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

/**
 * Extracts a brief human-readable reason from the API's `ResultsOut` for rows marked
 * `"needs_you"`. Uses only fields already returned by the API (`rule_results[].message` or `error`).
 */
export function deriveBillNeedsReason(results?: ResultsOut | null): string | null {
  if (!results || deriveBillStatus({ results }) !== "needs_you") {
    return null;
  }
  const fail = results.rule_results.find((r) => r.status === "FAIL" && r.message.trim());
  if (fail) return fail.message.trim();
  const uncertain = results.rule_results.find((r) => r.status === "UNCERTAIN" && r.message.trim());
  if (uncertain) return uncertain.message.trim();
  if (results.status === "FAILED" && results.error?.trim()) {
    return results.error.trim();
  }
  return null;
}

/** Sorts `"needs_you"` bills first, preserving newest-first document id order within each group. */
export function sortBillEntries<T extends { doc: { id: number }; status: BillStatusKey }>(
  items: readonly T[]
): T[] {
  return [...items].sort((a, b) => {
    const aNeeds = a.status === "needs_you" ? 0 : 1;
    const bNeeds = b.status === "needs_you" ? 0 : 1;
    if (aNeeds !== bNeeds) return aNeeds - bNeeds;
    return b.doc.id - a.doc.id;
  });
}
