# S3-F-10: CA workspace — the tiles decision, A-045 release and sign-off plan

Lane: C · Issue: #87 · Author: Antigravity · Date: 2026-12-12

## Goal
Wire `/ca` and `/ca/passport/[id]` (`PassportScreen`) to the live `StorySnapshot`, `FigureTrace` (`GET /api/businesses/{id}/figures/{period}/trace`), `DecisionView` (`GET /api/decisions/{id}`), and `POST /api/businesses/{id}/actions` (`ca_decided`, `case_closed`, `signed_off`) without calling `GET /passports*`, covering the tiles decision (`sms-007`), A-045 release (`rate-hosur-004`), and period sign-off in English at 1440px desktop (and responsive on narrow screens), while keeping mock mode working.

## Scenarios and requirements covered
- Storyboard scene: 6 (The CA decides — Prakash opens tiles bill `sms-007`, picks `"Not blocked"`, Ramesh's figures update to ₹62,600 / ₹28,000; views A-045 28% vs 18% with notification citation and releases it with `case_closed`; signs off the period)
- Scenarios / requirements: NS-26, NS-30; K6, K7; L2 recorded approval (who + date + time); never conclude ITC eligibility or write "blocked" before the CA's decision

## Contracts touched
None. `web/src/lib/story/types.ts` is left untouched so `backend/tests/test_s2_contract.py` stays green. Backend-added optional fields (`CaFlag.decision`, `RateCase.events`) are typed via client-only extensions (`LiveCaFlag`, `CaFlagDecision`, `LiveRateCase`) in `web/src/lib/api/story.ts`.

No new dependencies are needed.

## Steps
1. **Add synthetic HTML bill asset for `sms-007` (`web/public/sample-bills/sms-007.html`)**
   - Copy `data/synthetic/sms-2026-11/sms-007.html` byte-for-byte so `BillImage` renders the original synthetic tiles invoice (`imageUrl: "/sample-bills/sms-007.html"`) with its SHA-256 (`2ae9635e8332c6c89eaefd4bd61e0a4329d7ff2200b57499bb0744eb3e0c406a`) without a 404.
   - *Check:* Verify SHA-256 matches `manifest.json` and `/sample-bills/sms-007.html` loads cleanly.

2. **Add client-only CA types and mock `case_closed` support (`web/src/lib/api/story.ts`, `web/src/lib/mock/story/store.ts`, `web/src/lib/mock/story/actions.ts`, `web/src/lib/mock/story/passport.ts`)**
   - In `web/src/lib/api/story.ts`, export `CaFlagDecision`, `LiveCaFlag`, and `LiveRateCase` matching `backend/app/api/models/story.py` (`CaFlag.decision`, `RateCase.events`).
   - In `web/src/lib/mock/story/passport.ts`, replace the pre-decision `"Blocked credit..."` text on `p5-own-shop-tiles` with `"Held for the CA's decision — potential s.17(5)(d) restriction if capitalised"`, and guard undefined cases/flags so empty states never crash.
   - In `web/src/lib/mock/story/store.ts` and `actions.ts`, record `case_closed` in mock state so mock mode supports A-045 release too.
   - *Check:* `npm.cmd --prefix web run build` (TypeScript strict) and verify no `"blocked"` status copy remains outside the CA's selectable options.

3. **Build live-wired `PassportScreen` for the three scoped items (`web/src/components/story/PassportScreen.tsx`, `web/messages/story/{en,ta,kn,hi}.ts`)**
   - Read `story`, `act`, `acting`, `businessId`, `effectivePersonId`, `resetGeneration`, and `StoryStatusBanner` from `useStory()` (never the mock-only `act` import).
   - Fetch `FigureTrace` via `fetchFigureTrace(businessId, effectivePersonId, story.month.period, story.asOf)` (and `DecisionView` via `fetchDecision` where `decisionId` exists on `feed`/`events`), showing trace lines and rule-pack `UNVERIFIED` badges from the API with zero browser money arithmetic.
   - Scope the CA flag list to `story.caFlags` (tiles `p5-own-shop-tiles`, linked to `story.bills` `sms-007` when present, showing `"Held for the CA's decision"` until decided, `UNVERIFIED` pack status, amounts, `ca_decided` form + recorded who/when) and `rateCases(story)` (A-045 `rate-hosur-004`, showing `hosur-004` original + lines, 28% vs 18%, `gst.tax_rates_demo` pack `UNVERIFIED` badge + `Notification No. 9/2025` citation, `case_closed` release form requiring a note accepting the printed rate, and `passportClosed` who/when). Show `StoryEmpty` (`"No decisions waiting"`) when no items exist.
   - Wire Sign-off (`signed_off`): disabled while any `caFlag` lacks a decision (or before `gov_list`), enabled once all flags are decided; detect real sign-off from `story.feed` (`person_acted` with `signed_off`) or `story.close?.caSignedOff` so signing off on 14 Dec immediately displays `"Signed off by {name}, {date} {time}"`.
   - Keep `exportJson` and `window.print()` working from live `story`, `trace`, and recorded decisions.
   - Add required `passport.*` i18n keys across `en.ts`, `ta.ts`, `kn.ts`, and `hi.ts` (marking new `ta`/`kn`/`hi` strings `NEEDS NATIVE REVIEW`).
   - *Check:* `npm.cmd --prefix web run lint` (`eslint` + `check-i18n.mjs`) and `npm.cmd --prefix web run build`.

4. **Verify on Vercel preview (1440px desktop & 390px phone)**
   - Step to `14 Dec` as Prakash (`/en/ca`), confirm:
     - Tiles (`sms-007`, ₹3,600) shows evidence, rule + `UNVERIFIED` pack status, amounts, and `"Held for the CA's decision"`; picking `"Not blocked"` with a note records who/when and moves `/khata` numbers to ₹62,600 / ₹28,000.
     - A-045 (`rate-hosur-004`) shows 28% vs 18% and Notification No. 9/2025 citation; closing with a note records `case_closed` with who/when and updates figures.
     - Sign-off stays disabled while a flag is undecided, then records `signed_off` with who/when.

## Out of scope
- Closing other cases (`case-0457`, `ims-tiles`), `rule_ca_approved`, and interactive case-note editing (F-23).
- Calling `GET /passports*` (returns 501).
- Shared shell/header/provider changes (`DemoLayer`, `HeaderDate`, `StoryProvider`).

## Risks / open questions
- **Real sign-off on `14 Dec`:** `snapshot.close` is `null` before `2026-12-20` in `backend/app/passports/snapshot.py`, so `PassportScreen` must read the `signed_off` `person_acted` event from `story.feed` to show the recorded sign-off immediately on `14 Dec`.
- **Tiles bill (`sms-007`) `DecisionView`:** `CaFlag` does not carry a `decisionId` field directly; `PassportScreen` shows the `caFlags` evidence, `sms-007` bill lines/SHA-256, `FigureTrace` lines/packs (`UNVERIFIED`), and any matching `DecisionView` if linked via `feed`.
