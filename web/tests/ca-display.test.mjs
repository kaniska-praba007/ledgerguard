import assert from "node:assert/strict";
import crypto from "node:crypto";
import fs from "node:fs";
import path from "node:path";
import test from "node:test";
import { fileURLToPath } from "node:url";

import { formatINR } from "../src/lib/format.ts";
import {
  allCaHeldItemsDecided,
  canSubmitCaDecision,
  classifyCaLogEntry,
  classifySourceLabel,
  formatReconAmounts,
  initialCaDecisionOption,
  orderCaQueue,
  pickNextQueueItemId,
  reconBillKind,
  resolveSupplierFollowUp,
  uploadKindKey,
} from "../src/lib/story/ca-display.ts";

const WEB_DIR = path.resolve(path.dirname(fileURLToPath(import.meta.url)), "..");
const REPO_DIR = path.resolve(WEB_DIR, "..");

function sha256(filePath) {
  return crypto.createHash("sha256").update(fs.readFileSync(filePath)).digest("hex");
}

test("1. All 12 synthetic sample bills exist in web/public/sample-bills with matching SHA-256", () => {
  const manifestPath = path.join(REPO_DIR, "data", "synthetic", "sms-2026-11", "manifest.json");
  const manifest = JSON.parse(fs.readFileSync(manifestPath, "utf8"));

  for (const bill of manifest.bills) {
    const fileName = `${bill.id}.html`;
    const publicFile = path.join(WEB_DIR, "public", "sample-bills", fileName);
    const sourceFile = bill.id.startsWith("sms-")
      ? path.join(REPO_DIR, "data", "synthetic", "sms-2026-11", fileName)
      : path.join(REPO_DIR, "data", "synthetic", "d1-hosur", fileName);

    assert.equal(fs.existsSync(publicFile), true, `Missing ${publicFile}`);
    const actualSha = sha256(publicFile);
    assert.equal(actualSha, sha256(sourceFile), `Byte mismatch for ${fileName}`);
    if (bill.files?.html_sha256) {
      assert.equal(actualSha, bill.files.html_sha256, `Manifest SHA-256 mismatch for ${fileName}`);
    }
  }
});

test("2. Reconciliation formats bill total separately from IGST and CGST+SGST tax", () => {
  const bill0457 = formatReconAmounts(
    { total: "59000.00", igst: "9000.00", cgst: "0.00", sgst: "0.00" },
    formatINR
  );
  assert.equal(bill0457.totalText, "₹59,000");
  assert.equal(bill0457.taxText, "IGST ₹9,000");

  const intraBill = formatReconAmounts(
    { total: "11800.00", igst: "0.00", cgst: "900.00", sgst: "900.00" },
    formatINR
  );
  assert.equal(intraBill.totalText, "₹11,800");
  assert.equal(intraBill.taxText, "CGST ₹900 + SGST ₹900");
});

test("3. CA decision starts unselected and blocks save until CA picks an option", () => {
  const initial = initialCaDecisionOption();
  assert.equal(initial, "");
  assert.equal(canSubmitCaDecision(initial, false), false);
  assert.equal(canSubmitCaDecision("blocked", true), false);
  assert.equal(canSubmitCaDecision("blocked", false), true);
});

test("4. A-117 shows GSTIN held + GSTR-2B status instead of plain matched", () => {
  const kind = reconBillKind(
    { id: "hosur-007", invoiceNumber: "A-117", source: "data/synthetic/d1-hosur/manifest.json · hosur-007" },
    { chaseBillId: "hosur-013", rateBillId: "hosur-004", proposals: [] }
  );
  assert.equal(kind, "gstin_held");

  const normal = reconBillKind(
    { id: "sms-001", invoiceNumber: "N-101", source: "data/synthetic/sms-2026-11/manifest.json · sms-001" },
    { chaseBillId: "hosur-013", rateBillId: "hosur-004", proposals: [] }
  );
  assert.equal(normal, "matched");
});

test("5. Internal paths, expected rule FAIL, learning pair, and unknown_decided map to plain keys", () => {
  assert.equal(
    classifySourceLabel("data/synthetic/d1-hosur/manifest.json · hosur-007 (expected rule GSTIN_CHECKSUM: FAIL)"),
    "gstinCheck"
  );
  assert.equal(
    classifySourceLabel("data/synthetic/sms-2026-11/manifest.json · sms-008 (learning pair)"),
    "numberMatch"
  );
  assert.equal(
    classifySourceLabel("R2 §9 worked example (docs/research/02-how-gst-money-moves.md)"),
    "sampleRecord"
  );
  assert.equal(classifySourceLabel("WhatsApp bill photo"), null);

  const log1 = classifyCaLogEntry("ramesh: unknown_decided reject");
  assert.deepEqual(log1, { kind: "unknownDecided", choice: "reject" });

  const log2 = classifyCaLogEntry("Matched SMS-008 (learning pair) via data/synthetic/sms.json");
  assert.deepEqual(log2, { kind: "text", text: "Matched SMS-008" });

  assert.equal(uploadKindKey("IMS_2A_VIEW"), "IMS_2A_VIEW");
  assert.equal(uploadKindKey("CUSTOM_TYPE"), "other");
});

test("6. Passed supplier deadline shows Expired unless a newer reminder exists", () => {
  const chase = { id: "case-0457", fixBy: "2026-12-11" };
  const base = {
    chase,
    supplierLang: "kn",
    fallbackChase1: { factLine: "Reply by 11 Dec", body: "Round 1 draft" },
    fallbackChase2: { factLine: "Reply by 11 Jan", body: "Round 2 draft" },
  };

  const beforeCutoff = resolveSupplierFollowUp({ ...base, asOf: "2026-12-09", proposals: [] });
  assert.equal(beforeCutoff.round, 1);
  assert.equal(beforeCutoff.expired, false);
  assert.equal(beforeCutoff.deadline, "2026-12-11");

  const pastWithoutNewer = resolveSupplierFollowUp({ ...base, asOf: "2026-12-14", proposals: [] });
  assert.equal(pastWithoutNewer.round, 1);
  assert.equal(pastWithoutNewer.expired, true);
  assert.equal(pastWithoutNewer.deadline, "2026-12-11");

  const pastWithNewer = resolveSupplierFollowUp({
    ...base,
    asOf: "2026-12-14",
    proposals: [
      {
        id: "prop-0457-2",
        at: "2026-12-11",
        agent: "RESOLUTION",
        kind: "send_chase",
        caseId: "case-0457",
        why: "Missed November cutoff",
        decisionId: "d-2",
        draft: { lang: "kn", text: "Newer round 2 body", factLine: "Reply by 11 Jan", templateId: "p-chase-02" },
        params: { round: 2, date: "2027-01-11" },
        approverRoles: ["owner"],
        status: "pending",
      },
    ],
  });
  assert.equal(pastWithNewer.round, 2);
  assert.equal(pastWithNewer.expired, false);
  assert.equal(pastWithNewer.body, "Newer round 2 body");
  assert.equal(pastWithNewer.deadline, "2027-01-11");

  const closedCase = resolveSupplierFollowUp({
    ...base,
    chase: { ...chase, verifiedOn: "2027-01-14" },
    asOf: "2027-01-14",
    proposals: [],
  });
  assert.equal(closedCase.expired, false);
});

test("7. CA decision requires a non-empty note when note validation is enabled", () => {
  assert.equal(canSubmitCaDecision("not_blocked", false, ""), false);
  assert.equal(canSubmitCaDecision("not_blocked", false, "   "), false);
  assert.equal(canSubmitCaDecision("", false, "Verified against ledger"), false);
  assert.equal(canSubmitCaDecision("not_blocked", false, "Shop-floor stock confirmed"), true);
});

test("8. Queue orders awaiting-CA, then held-not-CA, then decided; auto-advance & sign-off gate both CA items", () => {
  const queue = orderCaQueue([
    { id: "decided-1", group: "decided" },
    { id: "gstin-hosur-007", group: "heldNotCa" },
    { id: "p5-own-shop-tiles", group: "awaitingCa" },
    { id: "rate-hosur-004", group: "awaitingCa" },
  ]);
  assert.deepEqual(
    queue.map((q) => q.id),
    ["p5-own-shop-tiles", "rate-hosur-004", "gstin-hosur-007", "decided-1"]
  );
  assert.equal(allCaHeldItemsDecided(queue), false);
  assert.equal(pickNextQueueItemId(queue, "p5-own-shop-tiles"), "rate-hosur-004");

  const afterTiles = orderCaQueue([
    { id: "p5-own-shop-tiles", group: "decided" },
    { id: "rate-hosur-004", group: "awaitingCa" },
    { id: "gstin-hosur-007", group: "heldNotCa" },
  ]);
  assert.equal(allCaHeldItemsDecided(afterTiles), false);
  assert.equal(pickNextQueueItemId(afterTiles, "rate-hosur-004"), "gstin-hosur-007");

  const afterBoth = orderCaQueue([
    { id: "p5-own-shop-tiles", group: "decided" },
    { id: "rate-hosur-004", group: "decided" },
    { id: "gstin-hosur-007", group: "heldNotCa" },
  ]);
  assert.equal(allCaHeldItemsDecided(afterBoth), true);
});
