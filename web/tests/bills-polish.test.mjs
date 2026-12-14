import assert from "node:assert/strict";
import test from "node:test";

import {
  deriveBillNeedsReason,
  deriveBillStatus,
  sortBillEntries,
} from "../src/lib/bill-status.ts";

function makeResult(overrides = {}) {
  return {
    document_id: 1,
    status: "DONE",
    error: null,
    doc_type: "INVOICE",
    extraction_id: 1,
    extraction_version: 1,
    decision_id: "dc-1",
    processed_at: "2026-12-09T09:00:00Z",
    fields: {},
    rule_results: [],
    ...overrides,
  };
}

function makeRule(status, message) {
  return {
    id: 1,
    rule_id: "GSTIN_CHECKSUM",
    status,
    expected: null,
    actual: null,
    evidence_refs: {},
    pack_ref: { id: "gst.gstin_format", version: 1, status: "VERIFIED", hash: "abc" },
    valid_date: "2026-11-12",
    learned_at: "2026-12-09T09:00:00Z",
    evaluated_at: "2026-12-09T09:00:00Z",
    message,
    hedged: false,
  };
}

test("deriveBillNeedsReason picks FAIL message over UNCERTAIN, falls back to results.error, and stays null otherwise", () => {
  const withFail = makeResult({
    rule_results: [
      makeRule("UNCERTAIN", "Could not check rate"),
      makeRule("FAIL", "Potential reconciliation issue: GSTIN structure looks wrong."),
    ],
  });
  assert.equal(deriveBillStatus({ results: withFail }), "needs_you");
  assert.equal(
    deriveBillNeedsReason(withFail),
    "Potential reconciliation issue: GSTIN structure looks wrong."
  );

  const withUncertain = makeResult({
    rule_results: [makeRule("UNCERTAIN", "Could not check the GSTIN: supplier_gstin has low confidence.")],
  });
  assert.equal(deriveBillNeedsReason(withUncertain), "Could not check the GSTIN: supplier_gstin has low confidence.");

  const withFailedRun = makeResult({ status: "FAILED", error: "Image could not be read" });
  assert.equal(deriveBillNeedsReason(withFailedRun), "Image could not be read");

  const withPass = makeResult({
    rule_results: [makeRule("PASS", "Taxable value plus tax equals total.")],
  });
  assert.equal(deriveBillStatus({ results: withPass }), "checked");
  assert.equal(deriveBillNeedsReason(withPass), null);
  assert.equal(deriveBillNeedsReason(null), null);
});

test("sortBillEntries puts needs_you first and orders remaining items newest id first", () => {
  const sorted = sortBillEntries([
    { doc: { id: 10 }, status: "checked" },
    { doc: { id: 3 }, status: "needs_you" },
    { doc: { id: 12 }, status: "uploaded" },
    { doc: { id: 8 }, status: "needs_you" },
    { doc: { id: 5 }, status: "reading" },
  ]);
  assert.deepEqual(
    sorted.map((x) => `${x.doc.id}:${x.status}`),
    ["8:needs_you", "3:needs_you", "12:uploaded", "10:checked", "5:reading"]
  );
});
