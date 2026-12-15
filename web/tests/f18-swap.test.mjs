import assert from "node:assert/strict";
import fs from "node:fs";
import path from "node:path";
import test from "node:test";
import { fileURLToPath } from "node:url";

import enStory from "../messages/story/en.ts";
import taStory from "../messages/story/ta.ts";
import knStory from "../messages/story/kn.ts";
import hiStory from "../messages/story/hi.ts";
import {
  buildDocumentApiUrl,
  resolveDocumentClientId,
  resolveDocumentPersonId,
  setLiveDocumentContext,
} from "../src/lib/api/document-context.ts";
import { ENV } from "../src/lib/env.ts";

const WEB_DIR = path.resolve(path.dirname(fileURLToPath(import.meta.url)), "..");
const REPO_DIR = path.resolve(WEB_DIR, "..");

test("1. MockGate is removed and LiveSnapshotBoundary wraps story shells", () => {
  assert.equal(
    fs.existsSync(path.join(WEB_DIR, "src", "components", "story", "MockGate.tsx")),
    false,
    "MockGate.tsx must be deleted"
  );
  assert.equal(
    fs.existsSync(path.join(WEB_DIR, "src", "components", "story", "LiveSnapshotBoundary.tsx")),
    true,
    "LiveSnapshotBoundary.tsx must exist"
  );

  for (const rel of [
    "OwnerShell.tsx",
    "DeskShell.tsx",
    "CaPackScreen.tsx",
    "ConnectionsScreen.tsx",
  ]) {
    const src = fs.readFileSync(
      path.join(WEB_DIR, "src", "components", "story", rel),
      "utf8"
    );
    assert.equal(src.includes("MockGate"), false, `${rel} must not reference MockGate`);
    assert.equal(
      src.includes("LiveSnapshotBoundary"),
      true,
      `${rel} must use LiveSnapshotBoundary`
    );
  }
});

test("2. React components do not call synchronous isMockActive() during render (prevents #418 hydration mismatches)", () => {
  const componentsDir = path.join(WEB_DIR, "src", "components");
  const stack = [componentsDir];
  while (stack.length > 0) {
    const dir = stack.pop();
    for (const entry of fs.readdirSync(dir, { withFileTypes: true })) {
      const full = path.join(dir, entry.name);
      if (entry.isDirectory()) {
        stack.push(full);
      } else if (entry.name.endsWith(".tsx") || entry.name.endsWith(".ts")) {
        const src = fs.readFileSync(full, "utf8");
        assert.equal(
          src.includes("isMockActive"),
          false,
          `${path.relative(WEB_DIR, full)} must use useSession()/useStory() mockActive instead of isMockActive()`
        );
      }
    }
  }
});

test("3. cutoff_check plan run translation exists in all four locales", () => {
  for (const [locale, msg] of [
    ["en", enStory],
    ["ta", taStory],
    ["kn", knStory],
    ["hi", hiStory],
  ]) {
    const label = msg.agent?.run?.cutoff_check;
    assert.equal(typeof label, "string", `Missing story.agent.run.cutoff_check in ${locale}`);
    assert.ok(label.trim().length > 0, `Empty story.agent.run.cutoff_check in ${locale}`);
  }
});

test("4. document-context resolves synced live clientId and personId with safe ENV fallback", () => {
  try {
    setLiveDocumentContext({ clientId: null, personId: null });
    assert.equal(resolveDocumentClientId(ENV.demoClientId), ENV.demoClientId);
    assert.equal(resolveDocumentPersonId(ENV.demoPersonId), ENV.demoPersonId);

    setLiveDocumentContext({ clientId: 7, personId: "lakshmi" });
    assert.equal(resolveDocumentClientId(ENV.demoClientId), "7");
    assert.equal(resolveDocumentPersonId(ENV.demoPersonId), "lakshmi");
    const url = new URL(
      buildDocumentApiUrl(ENV.apiUrl, ENV.demoClientId, "/documents")
    );
    assert.equal(url.pathname, "/documents");
    assert.equal(url.searchParams.get("client_id"), "7");
  } finally {
    setLiveDocumentContext({ clientId: null, personId: null });
  }
});

test("5. ENV.useMock defaults to false when unset and keep-warm cron is enabled", () => {
  assert.equal(ENV.useMock, "false");
  const keepWarm = fs.readFileSync(
    path.join(REPO_DIR, ".github", "workflows", "keep-warm.yml"),
    "utf8"
  );
  assert.match(keepWarm, /^\s+schedule:\s*\r?\n\s+-\s+cron:\s+"\*\/10 \* \* \* \*"/m);
});
