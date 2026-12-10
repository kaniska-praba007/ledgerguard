/**
 * Sri Murugan Stores (SAMPLE): what Kanakku Kaaval's agents do in the story month.
 *
 * Every date here is a story date already in sri-murugan.ts (chase dates, uploads, the
 * government list days). Clock times are story times, ASSUMED for the demo. Decision ids
 * name the Decision Card each step would write (schemas/decision_card.schema.json).
 */
import type { DecisionView, IsoDate, RunKind } from "@/lib/story/types";

/** The month's plan (S2 RunKind): when each scheduled run happens. */
export const PLAN_RUNS: { id: string; runKind: RunKind; dueOn: IsoDate; summary: string; decisionIds: string[] }[] = [
  { id: "run-ims-8", runKind: "ims_check", dueOn: "2026-12-08", summary: "Check suppliers' filings (IMS) against your bills", decisionIds: ["d-ims-08"] },
  { id: "run-chase-9", runKind: "chase", dueOn: "2026-12-09", summary: "Draft reminders for bills missing from suppliers' returns", decisionIds: ["d-0457-draft-1"] },
  { id: "run-2b-14", runKind: "gov_list", dueOn: "2026-12-14", summary: "Read the November GSTR-2B and finalise the figures", decisionIds: ["d-2b-14"] },
  { id: "run-deposit-20", runKind: "deposit", dueOn: "2026-12-20", summary: "Tax to pay ready for the 20th", decisionIds: [] },
  { id: "run-closure-14", runKind: "closure_check", dueOn: "2027-01-14", summary: "Check the December GSTR-2B for late bills", decisionIds: ["d-0457-verified"] },
];

export const RULE_TILES_ID = "rule-tiles-to-ca";
export const RULE_KAVERI_ID = "rule-kaveri-corrected-bill";

/**
 * Learned rules the agent proposes in the story. Neither changes a tax outcome: owner approval only.
 * A learned rule acts only inside the app (a list, a draft). Anything that leaves the app, such as
 * a message to a supplier, still needs the owner's OK every time: a rule may draft it, never send it.
 */
export const RULE_DEFS = {
  [RULE_TILES_ID]: {
    title: "Always put shop-floor tile bills in the CA's list to check (inside the app)",
    scope: "description:shop-floor tiles",
    effect: "route_to_ca",
    proposedOn: "2026-12-14",
    proposedFrom: "ca-flag:p5-own-shop-tiles",
  },
  [RULE_KAVERI_ID]: {
    title: "Kaveri's bills: when the rate differs, draft a corrected-bill request for the owner's OK (the rule never sends)",
    scope: "supplier:kaveri-agencies",
    effect: "draft_corrected_bill_request",
    proposedFrom: "case:rate-hosur-004",
  },
} as const;

/** The day Kaaval asks about the tiles on bill A-117 (with the 2B read). */
export const A117_QUESTION_ON = "2026-12-14";

/** What "Why did you do this?" shows for each step. */
export const DECISIONS: Record<string, DecisionView> = {
  "d-ims-08": { decisionId: "d-ims-08", agent: "EXCEPTION", autonomyLevel: "L0", inputs: ["upload-ims-nov", "upload-bills-nov"], ruleRef: "IMS_MATCH (gst.tolerances v2)", confidence: "high", verifier: "passed" },
  "d-0457-flag": { decisionId: "d-0457-flag", agent: "EXCEPTION", autonomyLevel: "L0", inputs: ["hosur-013", "upload-ims-nov"], ruleRef: "MISSING_IN_IMS; s.16(2)(aa) CGST Act", confidence: "high", verifier: "passed" },
  "d-a117-gstin": { decisionId: "d-a117-gstin", agent: "EXCEPTION", autonomyLevel: "L0", inputs: ["hosur-007"], ruleRef: "GSTIN_CHECKSUM (gst.gstin_format v1)", confidence: "high", verifier: "passed" },
  "d-0457-draft-1": { decisionId: "d-0457-draft-1", agent: "RESOLUTION", autonomyLevel: "L2", inputs: ["hosur-013", "case-0457"], ruleRef: "template p-chase-01", confidence: "high", verifier: "passed" },
  "d-cement-read": { decisionId: "d-cement-read", agent: "EXCEPTION", autonomyLevel: "L0", inputs: ["hosur-004"], ruleRef: "TAX_RATE (gst.tax_rates_demo v3, UNVERIFIED)", confidence: "high", verifier: "passed" },
  "d-tiles-ims": { decisionId: "d-tiles-ims", agent: "EXCEPTION", autonomyLevel: "L2", inputs: ["upload-ims-nov-refresh", "upload-bills-nov"], ruleRef: "UNKNOWN_IN_IMS", confidence: "high", verifier: "passed" },
  "d-0457-carried": { decisionId: "d-0457-carried", agent: "WATCHER", autonomyLevel: "L0", inputs: ["case-0457"], ruleRef: "GSTR-1 cut-off (gst.timing_windows v1)", confidence: "high", verifier: "passed" },
  "d-2b-14": { decisionId: "d-2b-14", agent: "WATCHER", autonomyLevel: "L0", inputs: ["upload-2b-nov"], ruleRef: "FIGURES_FROM_2B", confidence: "high", verifier: "passed" },
  "d-a117-use": { decisionId: "d-a117-use", agent: "EXCEPTION", autonomyLevel: "L1", inputs: ["hosur-007"], ruleRef: "HSN 6907: use not on the bill", confidence: "low", verifier: "passed" },
  "d-rule-tiles": { decisionId: "d-rule-tiles", agent: "EXCEPTION", autonomyLevel: "L1", inputs: ["hosur-007", RULE_TILES_ID], ruleRef: RULE_TILES_ID, confidence: "high", verifier: "passed" },
  "d-rule-kaveri": { decisionId: "d-rule-kaveri", agent: "RESOLUTION", autonomyLevel: "L1", inputs: ["rate-hosur-004"], ruleRef: RULE_KAVERI_ID, confidence: "high", verifier: "passed" },
  "d-0457-draft-2": { decisionId: "d-0457-draft-2", agent: "RESOLUTION", autonomyLevel: "L2", inputs: ["hosur-013", "case-0457"], ruleRef: "template p-chase-02", confidence: "high", verifier: "passed" },
  "d-0457-verified": { decisionId: "d-0457-verified", agent: "WATCHER", autonomyLevel: "L0", inputs: ["upload-2b-dec", "hosur-013"], ruleRef: "PRESENT_IN_2B", confidence: "high", verifier: "passed" },
};
