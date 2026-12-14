# S3-story-mode plan

Lane: C · Issue: post-freeze S3 · Author: agent · Date: 2026-12-14

## Goal
Turn the existing `KaavalTour` into a unified, data-driven interactive **Story mode** in Prototype (`mock`) mode, walking visitors forward-in-time across the seven chapters of Sri Murugan Stores' November GST month while preserving the visitor's chosen locale across persona changes, surfacing a **Demo controls** toggle in both Prototype and Sample shop headers, and keeping mock fixtures aligned with backend `month.py` when the CA chooses `"not_blocked"` on tiles (`₹62,600 / ₹28,000`).

## Scenarios and requirements covered
- Forward-only date walkthrough (Option A): `Ch 1 (9 Dec) → Ch 2 (9 Dec) → Ch 3 (9 Dec) → Ch 4 (9 Dec, + 0457 trace link) → Ch 5 (9 Dec approve → 10 Dec/11 Dec tiles IMS → 14 Dec CA tiles + A-045 + sign-off) → Ch 6 (14 Jan: 0457 confirmed + learned tiles rule) → Ch 7 (/pack)`
- NS-04 (IMS unknown record dates from mock data), R2 §9.2–9.4 (`₹31,600 → ₹22,600` baseline on `0457`, `₹62,600 / ₹28,000` after CA `"not_blocked"` on `p5-own-shop-tiles`), L2 human approval gating (`Tap Approve` / `Do it for me`, never auto-acting without a tap)
- Header `"Demo controls"` button in Prototype & Sample shop modes + `"Story mode"` button in Prototype mode header to restart anytime

## Contracts touched
None. No API, `web/src/lib/story/types.ts`, backend code, or `backend/tests/fixtures/mock_v3` files modified.

## Steps
1. **Mock snapshot parity (`web/src/lib/mock/story/snapshot.ts`):**
   - Keep initial `buildSnapshot` output byte-equivalent to `tests/fixtures/mock_v3`.
   - When `state.caDecisions["p5-own-shop-tiles"]` is `"not_blocked"` on/after its decision date, update `month` (`creditConfirmed: "62600.00"`, `toPay: "28000.00"`, `creditIfFixed: "71600.00"`, `toPayIfFixed: "19000.00"`) matching `backend/app/passports/month.py` and `test_s2_figures.py`.
   - When `state.caseClosed?.["rate-hosur-004"]` or `state.signedOff` is recorded on/after its date, reflect closed status on `RATE_CASE` and `close.caSignedOff`.
2. **Preserve visitor locale & session lifecycle (`SessionProvider.tsx`, `SessionHeaderControls.tsx`, `KaavalFeedbackProvider.tsx`):**
   - Clear `TOUR_SESSION_KEY` in `startPrototype()` and `leaveSession()`, and reset mock state cleanly on fresh prototype launch.
   - Preserve visitor's chosen UI locale across person switches inside Story Mode by syncing `chooseLang(nextPersonId, locale)` before `signInAs(nextPersonId)`.
   - Expose `"Story mode"` restart button (in `mock` mode) and `"Demo controls"` toggle (`mock` and `sample` modes) in `SessionHeaderControls.tsx`.
3. **Config-driven Story Steps (`web/src/lib/story/story-steps.ts`):**
   - Single typed array `STORY_STEPS` (`{ id, chapter, totalChapters, demoDate, personId, route, anchor, titleKey, bodyKey, ctaLabelKey?, action? }`).
   - All names, rupee amounts, and dates come from live mock `story` interpolation helpers (including `unknown.decided.on` / `unknown.portalDone.on`, `calendarDate()`, `month.toPay`, `month.toPayIfFixed`, `month.creditConfirmed`).
   - Action gates wait on the real mock UI state (`opened1`/approved for `case-0457`, `unknownChoice` for `ims-tiles`, `caDecisions["p5-own-shop-tiles"]` & `caseClosed["rate-hosur-004"]` & `signedOff` on `/ca`) and offer a `"Do it for me"` button executing the exact `act()` action.
   - Chapter 4 includes the step navigating to `/case/case-0457?trace=1` (`data-tour="agent-trace"`).
4. **Unified StoryTour UI (`web/src/components/story/KaavalTour.tsx` + `KaavalFeedbackProvider.tsx` + `data-tour` anchors):**
   - Replace the static 3-step modal with an anchored, non-blocking floating spotlight/card (responsive bottom dock at `390px`, floating card/dock at `1440px`, outlines & scrolls `[data-tour="<anchor>"]` into view, reduced-motion safe, full Back/Next/Skip/Do-it-for-me/Keyboard navigation).
   - Add `data-tour` attributes across `KhataScreen.tsx`, `ActivityScreen.tsx`, `OwnerShell.tsx`, `ChaseScreen.tsx`, `SendScreen.tsx`, `UnknownScreen.tsx`, `CaPackScreen.tsx` (and `/ca` anchored at route/container level).
5. **Copy & Verification (`messages/story/*.ts`, tests, Playwright/browser walk):**
   - Add `story.tour.*` keys to `en.ts`, `ta.ts`, `kn.ts`, `hi.ts` (`NEEDS NATIVE REVIEW`).
   - Run `node --test`, `npm run lint`, `npm run build`, backend `pytest tests/test_s2_snapshot_matches_mock.py tests/test_s2_contract.py`, and walk all 7 chapters at `390px` and `1440px`.

## Out of scope
- Running Story mode in live `sample` or `own` mode (strictly `mode === "mock"`).
- Changing any backend API, `types.ts`, or tax rule math.
- Adding mock-only `S-231` fixtures (Chapter 6 uses the real mock `rule-tiles-to-ca` learned rule + `0457` verification).

## Risks / open questions
- Ensure stepping backwards in Story Mode does not leave users stuck behind a missing action requirement if they revisit an earlier step (`Back` always works freely; completed actions naturally keep `Next` unlocked).
