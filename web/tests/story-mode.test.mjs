import assert from "node:assert/strict";
import fs from "node:fs";
import path from "node:path";
import test from "node:test";
import { fileURLToPath } from "node:url";

import { MONTH_NOV, UNKNOWN_RECORD_PORTAL_ON } from "../src/lib/mock/sample/sri-murugan.ts";
import {
  STORY_STEPS,
  TOTAL_STORY_CHAPTERS,
  storyStepParams,
} from "../src/lib/story/story-steps.ts";
import enStory from "../messages/story/en.ts";

const WEB_DIR = path.resolve(path.dirname(fileURLToPath(import.meta.url)), "..");
const REPO_DIR = path.resolve(WEB_DIR, "..");

test("1. Story steps cover Chapters 1..7 with forward-only dates and Ch 4 trace link", () => {
  assert.ok(STORY_STEPS.length >= 12);
  const chapters = [...new Set(STORY_STEPS.map((s) => s.chapter))];
  assert.deepEqual(chapters, [1, 2, 3, 4, 5, 6, 7]);
  assert.equal(TOTAL_STORY_CHAPTERS, 7);

  for (let i = 1; i < STORY_STEPS.length; i += 1) {
    assert.ok(
      STORY_STEPS[i].demoDate >= STORY_STEPS[i - 1].demoDate,
      `Date moved backwards at step ${STORY_STEPS[i].id}: ${STORY_STEPS[i - 1].demoDate} -> ${STORY_STEPS[i].demoDate}`
    );
  }

  const ch4 = STORY_STEPS.filter((s) => s.chapter === 4);
  assert.ok(ch4.every((s) => s.demoDate === "2026-12-09"), "Option A: Ch 4 stays on 9 Dec");
  assert.ok(
    ch4.some((s) => s.route.includes("/case/case-0457") && s.route.includes("trace=1")),
    "Ch 4 links to the 0457 agent trace"
  );

  const ch5First = STORY_STEPS.find((s) => s.chapter === 5);
  assert.equal(ch5First?.demoDate, "2026-12-09");
  assert.equal(ch5First?.id, "ch5-approve");
});

test("2. No mock-only S-231 example exists in Story mode copy or steps", () => {
  const tourText = JSON.stringify(enStory.tour);
  assert.equal(tourText.includes("S-231"), false);
  assert.equal(tourText.includes("231"), false);
});

test("3. Every Story step titleKey and bodyKey resolves in en.ts", () => {
  const getKey = (obj, dotted) =>
    dotted.split(".").reduce((acc, part) => (acc && typeof acc === "object" ? acc[part] : undefined), obj);

  for (const step of STORY_STEPS) {
    const title = getKey(enStory.tour, step.titleKey);
    const body = getKey(enStory.tour, step.bodyKey);
    assert.equal(typeof title, "string", `Missing titleKey ${step.titleKey}`);
    assert.equal(typeof body, "string", `Missing bodyKey ${step.bodyKey}`);
    if (step.action) {
      assert.equal(typeof getKey(enStory.tour, step.action.labelKey), "string");
      assert.equal(typeof getKey(enStory.tour, step.action.doneKey), "string");
      assert.equal(typeof getKey(enStory.tour, step.action.waitingHintKey), "string");
    }
  }
});

test("4. storyStepParams derives names, amounts, and mock dates from the snapshot", () => {
  const snapDec10 = JSON.parse(
    fs.readFileSync(
      path.join(REPO_DIR, "backend", "tests", "fixtures", "mock_v3", "snapshot-2026-12-10.json"),
      "utf8"
    )
  );
  const params = storyStepParams(snapDec10, "en", {
    novToPay: MONTH_NOV.toPay,
    novIfFixed: MONTH_NOV.toPayIfFixed,
    portalExpectedOn: UNKNOWN_RECORD_PORTAL_ON,
  });
  assert.equal(params.ownerName, "Ramesh");
  assert.equal(params.toPay, "₹31,600");
  assert.equal(params.creditConfirmed, "₹59,000");
  assert.equal(params.stuck, "₹9,000");
  assert.equal(params.novToPay, "₹31,600");
  assert.equal(params.novIfFixed, "₹22,600");
  assert.ok(String(params.cutoffDate).includes("11 Dec"));
  assert.ok(String(params.govListDate).includes("14 Dec"));
  assert.ok(String(params.seenOn).includes("10 Dec"));
  assert.ok(String(params.decidedOn).includes("10 Dec"));
  assert.ok(String(params.portalOn).includes("11 Dec"));
});
