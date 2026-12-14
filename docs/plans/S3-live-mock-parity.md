# S3-live-mock-parity: Keep UI and initial state consistent across Prototype and Live Deploy

Lane: C · Issue: #__ · Author: Antigravity · Date: 2026-12-13

## Goal
Ensure the Prototype (`mode === "mock"`) and Live Sample Shop (`mode === "sample"`, backed by the deployed FastAPI service) render consistent initial dates, interaction state, and screen sections with zero mock-only UI omissions or live-only state regressions.

## Scenarios and requirements covered
- Cross-mode parity (`docs/plans/S1-mock-v3.md` / `test_s2_snapshot_matches_mock.py` frontend counterpart).
- Zero browser maths; trace summaries reuse `StorySnapshot` figures directly in mock mode and `fetchFigureTrace` in live mode.

## Contracts touched
None.

## Steps
1. **Align starting date & DemoBar stepper (`web/src/lib/session/session.ts`, `SessionProvider.tsx`, `StoryProvider.tsx`, `repo.ts`, `DemoLayer.tsx`)**:
   - Initialize `enterSampleSession` and `startSampleShop` at `DEFAULT_STORY_DATE` (`2026-12-09`) and keep `setStoryDate` synced so live Sample Shop opens on the same story day as Prototype (`2026-12-09`), reserving `todayIso()` for `"own"` mode.
   - Ensure `DemoBar` displays and steps the active story date uniformly across both modes.
2. **Fix live state reads on Home and Bookkeeper Desk (`web/src/lib/story/repo.ts`, `KhataScreen.tsx`, `UploadsScreen.tsx`)**:
   - Add `liveDepositConfirmed(story, state)` reading `story.feed` (`deposit_confirmed`) in live mode and `state.depositConfirmed` in mock mode; use it in `KhataScreen.tsx`.
   - Switch `UploadsScreen.tsx` from mock-only `messageStatus(state, ...)` to `liveMessageStatus(story, state, ...)`.
3. **Unify CA Workspace Figure Trace (`web/src/components/story/FigureTraceSheet.tsx`, `PassportScreen.tsx`)**:
   - Extract `buildMockFigureTrace(story)` from `FigureTraceSheet.tsx` and render the Figure Trace section on `PassportScreen.tsx` in both Prototype and Live modes so `/ca` layout matches across environments.
4. **Verify**: Run `npm --prefix web run lint` (`eslint` + `check-i18n.mjs`) and `npm --prefix web run build`.

## Out of scope
- Changing backend `test_s2_snapshot_matches_mock.py` fixture differences (backend extra proposals on `rate-hosur-004` / `A-117`).
