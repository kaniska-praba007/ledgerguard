import assert from "node:assert/strict";
import crypto from "node:crypto";
import fs from "node:fs";
import path from "node:path";
import test from "node:test";
import { fileURLToPath } from "node:url";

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
