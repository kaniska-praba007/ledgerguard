import assert from "node:assert/strict";
import test from "node:test";

import enStory from "../messages/story/en.ts";
import taStory from "../messages/story/ta.ts";
import knStory from "../messages/story/kn.ts";
import hiStory from "../messages/story/hi.ts";
import {
  buildMockTraceSteps,
  consumeSseChunk,
  mergeTraceStep,
} from "../src/lib/voice/ask-stream.ts";

test("1. consumeSseChunk parses split SSE frames cleanly", () => {
  const chunk1 = 'event: step\ndata: {"id":"scope_guard","status":"done"}\n\nevent: step\ndata: {"id":"retrieve';
  const r1 = consumeSseChunk("", chunk1);
  assert.equal(r1.events.length, 1);
  assert.equal(r1.events[0].event, "step");
  assert.equal(JSON.parse(r1.events[0].data).id, "scope_guard");

  const chunk2 = '_snapshot","status":"done"}\n\nevent: answer\ndata: {"lang":"en","text":"₹31,600"}\n\n';
  const r2 = consumeSseChunk(r1.rest, chunk2);
  assert.equal(r2.rest, "");
  assert.equal(r2.events.length, 2);
  assert.equal(JSON.parse(r2.events[0].data).id, "retrieve_snapshot");
  assert.equal(r2.events[1].event, "answer");
  assert.equal(JSON.parse(r2.events[1].data).text, "₹31,600");
});

test("2. mergeTraceStep updates running step in place and appends new milestones in order", () => {
  let steps = mergeTraceStep([], { id: "scope_guard", status: "running" });
  steps = mergeTraceStep(steps, { id: "scope_guard", status: "done", passed: true });
  steps = mergeTraceStep(steps, {
    id: "facts_retrieved",
    status: "done",
    totalFacts: 2,
    facts: [{ ref: "case:case-0457", label: "Missing", value: "₹9,000" }],
  });
  assert.deepEqual(
    steps.map((s) => `${s.id}:${s.status}`),
    ["scope_guard:done", "facts_retrieved:done"]
  );
  assert.equal(steps[1].facts?.[0].value, "₹9,000");
});

test("3. buildMockTraceSteps builds scope refusal or 5-step verified trace", () => {
  const mockStory = {
    month: { period: "2026-11" },
    bills: [{ id: "sms-001" }],
    cases: [{ id: "case-0457" }],
    proposals: [{ id: "p1" }],
  };
  const refused = buildMockTraceSteps(
    mockStory,
    {
      lang: "en",
      text: "Please ask your CA.",
      citations: [],
      refused: { reason: "itc_eligibility" },
      aiWritten: { model: "template", provider: "none", promptId: "p-ask-02", promptVersion: 2, fallback: true, facts: [] },
    },
    "en"
  );
  assert.equal(refused.length, 1);
  assert.equal(refused[0].passed, false);

  const ok = buildMockTraceSteps(
    mockStory,
    {
      lang: "en",
      text: "₹31,600",
      citations: ["figure:2026-11:to_pay"],
      aiWritten: {
        model: "template",
        provider: "none",
        promptId: "p-ask-02",
        promptVersion: 2,
        fallback: true,
        facts: [{ ref: "figure:2026-11:to_pay", label: "To pay", value: "₹31,600" }],
      },
    },
    "en"
  );
  assert.deepEqual(
    ok.map((s) => s.id),
    ["scope_guard", "retrieve_snapshot", "facts_retrieved", "draft_model", "verifier"]
  );
  assert.equal(ok[2].facts?.length, 1);
});

test("4. voice and live trace assistant keys exist in all 4 locales", () => {
  for (const [loc, pack] of [
    ["en", enStory],
    ["ta", taStory],
    ["kn", knStory],
    ["hi", hiStory],
  ]) {
    assert.ok(pack.assistant.micStart, `missing micStart in ${loc}`);
    assert.ok(pack.assistant.traceStreaming, `missing traceStreaming in ${loc}`);
    assert.ok(pack.assistant.traceSteps?.verifierPassed, `missing verifierPassed in ${loc}`);
  }
});
