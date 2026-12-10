// Every visible string must exist in all four locales, so no screen falls back to another
// language mid-flow. Checks the JSON chrome (messages/*.json) and the story copy
// (messages/story/*.ts, loaded with Node's built-in TypeScript type stripping):
//   - the same keys in ta, kn, hi as in en (keys starting with "_" are file notes);
//   - no empty strings;
//   - the same {placeholders} in each string as in English;
//   - every non-English file carries a NEEDS NATIVE REVIEW marker.
// Run: node scripts/check-i18n.mjs (part of `npm run lint`).
import { readFileSync } from "node:fs";
import { fileURLToPath, pathToFileURL } from "node:url";
import path from "node:path";

const root = path.resolve(path.dirname(fileURLToPath(import.meta.url)), "..");
const LOCALES = ["ta", "kn", "hi"];
const problems = [];

function flatten(obj, prefix = "", out = new Map()) {
  for (const [k, v] of Object.entries(obj)) {
    if (k.startsWith("_")) continue;
    const key = prefix ? `${prefix}.${k}` : k;
    if (v && typeof v === "object") flatten(v, key, out);
    else out.set(key, v);
  }
  return out;
}

/** ICU argument names: identifiers right after a top-level "{" (branch text inside is skipped). */
function placeholders(s) {
  const names = new Set();
  let depth = 0;
  for (let i = 0; i < s.length; i++) {
    const c = s[i];
    if (c === "{") {
      // Even depth opens an argument ({name} or {name, plural, …}); odd depth opens branch text.
      if (depth % 2 === 0) {
        const m = s.slice(i + 1).match(/^\s*([A-Za-z_]\w*)\s*[,}]/);
        if (m) names.add(m[1]);
      }
      depth++;
    } else if (c === "}") depth--;
  }
  return [...names].sort().join(",");
}

function compare(label, en, other, loc) {
  for (const [key, value] of en) {
    if (!other.has(key)) {
      problems.push(`${label} ${loc}: missing "${key}"`);
      continue;
    }
    const v = other.get(key);
    if (typeof v !== "string" || v.trim() === "") problems.push(`${label} ${loc}: empty "${key}"`);
    else if (typeof value === "string" && placeholders(value) !== placeholders(v))
      problems.push(`${label} ${loc}: "${key}" has {${placeholders(v)}}, English has {${placeholders(value)}}`);
  }
  for (const key of other.keys()) if (!en.has(key)) problems.push(`${label} ${loc}: extra "${key}"`);
  for (const [key, value] of en) if (typeof value !== "string" || value.trim() === "") problems.push(`${label} en: empty "${key}"`);
}

// JSON chrome
const json = (loc) => JSON.parse(readFileSync(path.join(root, "messages", `${loc}.json`), "utf8"));
const enJson = flatten(json("en"));
for (const loc of LOCALES) {
  const raw = json(loc);
  compare("messages/*.json", enJson, flatten(raw), loc);
  if (!String(raw._review ?? "").includes("NEEDS NATIVE REVIEW")) problems.push(`messages/${loc}.json: no "_review": "NEEDS NATIVE REVIEW…" note`);
}

// Story copy (TypeScript)
const story = async (loc) => (await import(pathToFileURL(path.join(root, "messages", "story", `${loc}.ts`)).href)).default;
const enStory = flatten(await story("en"));
for (const loc of LOCALES) {
  compare("messages/story/*.ts", enStory, flatten(await story(loc)), loc);
  const src = readFileSync(path.join(root, "messages", "story", `${loc}.ts`), "utf8");
  if (!src.includes("NEEDS NATIVE REVIEW")) problems.push(`messages/story/${loc}.ts: no NEEDS NATIVE REVIEW marker`);
}

if (problems.length) {
  console.error(`i18n check failed (${problems.length}):\n  ${problems.join("\n  ")}`);
  process.exit(1);
}
console.log(`i18n check passed: ${enJson.size} chrome keys and ${enStory.size} story keys in en, ta, kn, hi.`);
