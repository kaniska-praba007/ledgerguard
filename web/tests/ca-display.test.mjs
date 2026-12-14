import assert from "node:assert/strict";
import crypto from "node:crypto";
import fs from "node:fs";
import path from "node:path";
import test from "node:test";
import { fileURLToPath } from "node:url";

import { formatINR } from "../src/lib/format.ts";
import {
  canSubmitCaDecision,
  formatReconAmounts,
  initialCaDecisionOption,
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
