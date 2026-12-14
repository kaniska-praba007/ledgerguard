import assert from "node:assert/strict";
import fs from "node:fs";
import path from "node:path";
import test from "node:test";
import { fileURLToPath } from "node:url";

import {
  buildAgentTraceSteps,
  isCodeOnlyStep,
  resolveTraceContext,
} from "../src/lib/story/trace.ts";

const WEB_DIR = path.resolve(path.dirname(fileURLToPath(import.meta.url)), "..");
const REPO_DIR = path.resolve(WEB_DIR, "..");

function sampleSnapshot() {
  return JSON.parse(
    fs.readFileSync(
      path.join(REPO_DIR, "backend", "tests", "fixtures", "mock_v3", "snapshot-2026-12-14.json"),
      "utf8"
    )
  );
}

test("1. isCodeOnlyStep identifies -note- prompts, none, and synthetic-manifest", () => {
  assert.equal(isCodeOnlyStep("p-matcher-note-01", "gemini-2.5-flash"), true);
  assert.equal(isCodeOnlyStep("p-ca-note-01", "gemini-2.5-flash"), true);
  assert.equal(isCodeOnlyStep("none", "synthetic-manifest"), true);
  assert.equal(isCodeOnlyStep("p-chase-r1-01", null), true);
  assert.equal(isCodeOnlyStep("p-chase-r1-01", "gemini-2.5-flash"), false);
});

test("2. Sample bill case-0457 hides 1.0 confidence, omits match_tier, and formats verifier + audit hash", () => {
  const story = sampleSnapshot();
  const ctx = resolveTraceContext(story, { kind: "case", caseId: "case-0457" });
  assert.equal(ctx.bill?.invoiceNumber, "0457");
  assert.ok(ctx.decisionIds.length >= 1);

  const firstId = ctx.decisionIds[0];
  const steps = buildAgentTraceSteps({
    story,
    context: ctx,
    decisions: {
      [firstId]: {
        decisionId: firstId,
        agent: "RESOLUTION",
        autonomyLevel: "L2",
        inputs: ["hosur-013"],
        ruleRef: "MISSING_IN_IMS",
        confidence: "high",
        verifier: "passed",
        model: {
          name: "gemini-2.5-flash",
          promptId: "p-chase-r1-01",
          promptVersion: "v1",
          runtime: "local",
          fallback: true,
        },
      },
    },
    cards: {
      [firstId]: {
        decision_id: firstId,
        passport_id: 1,
        ts: "2026-12-09T08:00:00Z",
        agent: "RESOLUTION",
        autonomy_level: "L2",
        inputs: { evidence_ids: ["bill:hosur-013"], rule_pack_versions: { "gst.timing_windows": 1 } },
        proposed_action: { type: "DRAFT_SUPPLIER_QUERY" },
        confidence: "RULE_VERIFIED",
        verifier: {
          schema_ok: true,
          citations_valid: true,
          action_in_allowed_set: true,
          linter_ok: true,
          arithmetic_recomputed: true,
        },
        approval: { required: true },
        model: {
          name: "gemini-2.5-flash",
          prompt_version: "p-chase-r1-01",
          runtime: "local",
          fallback: true,
        },
        prev_hash: "0000aaaa1111bbbb2222cccc3333dddd",
        hash: "9999eeee8888ffff7777aaaa6666bbbb",
      },
    },
    document: {
      id: 1,
      client_id: 1,
      sha256: ctx.bill.sha256,
      mime: "text/html",
      size: 1200,
      original_filename: "hosur-013.html",
      channel: "sample",
      uploaded_at: "2026-11-30T09:00:00Z",
    },
    results: null,
    auditVerify: { chain: "period:1:2026-11", ok: true, events: 14 },
    mockActive: false,
  });

  const reader = steps.find((s) => s.kind === "reader");
  assert.ok(reader);
  assert.equal(reader.extractedFields, undefined);
  assert.equal(reader.facts[0]?.kind, "sampleDirect");

  const rules = steps.find((s) => s.kind === "rules");
  assert.ok(rules);
  assert.equal(rules.facts.find((f) => f.kind === "recon2b")?.value, "not_in_2b");
  assert.equal(JSON.stringify(steps).includes("match_tier"), false);

  const verifier = steps.find((s) => s.kind === "verifier");
  assert.ok(verifier?.verifierChecks?.some((c) => c.key === "arithmetic_recomputed" && c.ok));

  const decision = steps.find((s) => s.kind === "decision");
  assert.equal(decision?.facts.find((f) => f.kind === "execution")?.meta, "Local|fallback_used");

  const audit = steps.find((s) => s.kind === "approval_audit");
  assert.ok(audit?.facts.some((f) => f.kind === "decisionHash" && f.value.includes("…")));
  assert.ok(audit?.facts.some((f) => f.kind === "auditChain" && f.value === "ok" && f.meta === "14"));
});

test("3. Uploaded bill displays doc_type, field confidence + uncertain, and -note- prompt shows Code only", () => {
  const story = sampleSnapshot();
  const uploadedBill = {
    ...story.bills[0],
    id: "doc-99",
    badge: "USER_UPLOADED",
    sha256: "f".repeat(64),
  };
  const liveStory = {
    ...story,
    bills: [uploadedBill],
    feed: [
      {
        id: "f-up-1",
        at: "2026-12-10",
        time: "10:15",
        kind: "mismatch_found",
        actor: { type: "agent", id: "EXCEPTION" },
        summary: "Rate check failed",
        decisionId: "dc-1-dec-1",
        evidenceRefs: ["doc-99"],
        level: "L1",
      },
    ],
  };
  const ctx = resolveTraceContext(liveStory, { kind: "feed", feedId: "f-up-1" });
  const steps = buildAgentTraceSteps({
    story: liveStory,
    context: ctx,
    decisions: {
      "dc-1-dec-1": {
        decisionId: "dc-1-dec-1",
        agent: "EXCEPTION",
        autonomyLevel: "L1",
        inputs: ["doc-99"],
        ruleRef: "TAX_RATE",
        confidence: "high",
        verifier: "passed",
        model: { name: "none", promptId: "p-matcher-note-01", promptVersion: "1", runtime: "local", fallback: true },
      },
    },
    cards: {},
    document: {
      id: 99,
      client_id: 1,
      sha256: uploadedBill.sha256,
      mime: "image/jpeg",
      size: 2048,
      original_filename: "phone-bill.jpg",
      channel: "telegram",
      uploaded_at: "2026-12-10T10:14:00Z",
    },
    results: {
      document_id: 99,
      status: "DONE",
      doc_type: "INVOICE",
      extraction_id: 5,
      extraction_version: 1,
      decision_id: "doc-99-1",
      processed_at: "2026-12-10T10:14:30Z",
      fields: {
        invoice_number: { value: "INV-99", confidence: 0.94, uncertain: false },
        supplier_gstin: { value: "33ABCDE1234F1Z5", confidence: 0.62, uncertain: true },
      },
      rule_results: [
        {
          id: 1,
          rule_id: "GSTIN_CHECKSUM",
          status: "PASS",
          evidence_refs: {},
          pack_ref: { id: "gst.gstin_format", version: 1, status: "VERIFIED", hash: "abc" },
          valid_date: "2026-12-10",
          learned_at: "2026-12-10T10:14:30Z",
          evaluated_at: "2026-12-10T10:14:30Z",
          message: "Checksum passed",
          hedged: false,
        },
      ],
    },
    mockActive: false,
  });

  const reader = steps.find((s) => s.kind === "reader");
  assert.ok(reader?.extractedFields);
  assert.equal(reader.extractedFields.length, 2);
  assert.equal(reader.extractedFields[1].confidencePct, 62);
  assert.equal(reader.extractedFields[1].uncertain, true);

  const decision = steps.find((s) => s.kind === "decision");
  assert.equal(decision?.facts.find((f) => f.kind === "execution")?.value, "code_only");
});

test("4. Prototype mock mode stays compact and invents no live-only backend fields", () => {
  const story = sampleSnapshot();
  const ctx = resolveTraceContext(story, { kind: "case", caseId: "rate-hosur-004" });
  const steps = buildAgentTraceSteps({
    story,
    context: ctx,
    decisions: {
      "d-cement-read": {
        decisionId: "d-cement-read",
        agent: "EXCEPTION",
        autonomyLevel: "L0",
        inputs: ["hosur-004"],
        ruleRef: "TAX_RATE (gst.tax_rates_demo v3, UNVERIFIED)",
        confidence: "high",
        verifier: "passed",
      },
    },
    cards: {},
    mockActive: true,
  });

  assert.ok(steps.length >= 3);
  const decision = steps.find((s) => s.kind === "decision");
  assert.equal(decision?.facts.some((f) => f.kind === "execution"), false);
  assert.equal(steps.some((s) => s.kind === "approval_audit"), false);
  assert.equal(JSON.stringify(steps).includes("numbers checked"), false);
});
