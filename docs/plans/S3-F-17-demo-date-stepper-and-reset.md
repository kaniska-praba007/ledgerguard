# S3-F-17: Demo date stepper and reset on the live API plan

Lane: C · Issue: #83 · Author: Antigravity · Date: 2026-12-12

## Goal
Wire the Demo bar's date stepper (`9, 10, 11, 14, 20 Dec, 14 Jan`) and demo reset (`POST /api/businesses/{id}/demo/reset`) to the live API so presenters and judges can walk the full month story on a Vercel preview, gated strictly on `Me.demo` and `business.sample`.

## Scenarios and requirements covered
- Storyboard scenes: 3 (9 Dec chase), 5 (14 Dec government list), 7 (14 Jan learning & closure)
- Scenarios / requirements: D5 (demo reset creates a fresh copy, retires older copies with `410`), S3-frontend-app §3.10

## Contracts touched
None. `POST /api/businesses/{business_id}/demo/reset` (`DemoResetOut { businessId }`) already exists in `backend/app/api/story_routes.py` and `backend/app/api/models/story.py`. Client-only `DemoResetOut` is added in `web/src/lib/api/story.ts` (not `web/src/lib/story/types.ts`), keeping `backend/tests/test_s2_contract.py` unchanged and green.

No new dependencies are needed.

## Steps
1. **Add live demo reset API client (`web/src/lib/api/story.ts`)**
   - Add client-only `DemoResetOut` interface (`{ businessId: string }`) and `postDemoReset(businessId: string, personId: string): Promise<DemoResetOut>` calling `POST /api/businesses/${encodeURIComponent(businessId)}/demo/reset` with `X-Person-Id` and `StoryApiError` handling (`403`, `429`, `5xx`).
   - *Check:* `npm.cmd --prefix web run build` (TypeScript strict check).

2. **Persist active demo `businessId` across reloads and clear all caches on reset / `410` (`web/src/lib/demo/demo.ts`, `web/src/components/story/StoryProvider.tsx`, `web/src/components/story/StoryStates.tsx`, `web/src/components/story/FigureTraceSheet.tsx`, `web/src/components/story/AgentParts.tsx`, `web/src/components/story/SendScreen.tsx`)**
   - Confirmed in `backend/app/passports/businesses.py` (`find_business`) and `backend/app/passports/sample.py`: sample copies get `slug = "sri-murugan-run-{copy_no}"` and `sample_of = "sri-murugan"`, so `ENV.demoBusinessId` (`"sri-murugan"`) always resolves to the newest non-retired copy.
   - Store any post-reset `businessId` override in `sessionStorage` (`clearDemoBusinessId` / `setDemoBusinessId` helpers in `demo.ts`) so stepping or reloading within the same tab stays on the fresh copy while defaulting to `ENV.demoBusinessId`.
   - Clear the `sessionStorage` override on `410` and inside `StoryDemoReset` reload so clicking **Reload** after someone else's reset recovers onto `ENV.demoBusinessId`.
   - After a successful reset, clear `story` (`setStory(null)`), increment `resetGeneration`, clear module-level `traceCache` (`FigureTraceSheet.tsx`) and `decisionCache` (`AgentParts.tsx`), include `resetGeneration` + `businessId` in their cache keys, and re-run `fetchSupplierLink` in `SendScreen.tsx` when `businessId` changes so needs, activity, khata, and approvals never display stale data from the old copy.
   - Ensure `StoryProvider` continues sending `requestedAsOf` (`demo.on ? mockState.date : todayIso()`) on every snapshot, trace, and action call.
   - *Check:* `npm.cmd --prefix web run build` and manual check of `410` reload recovery.

3. **Enable `DemoLayer` and `DemoBar` in live mode when `Me.demo && business.sample` (`web/src/components/demo/DemoLayer.tsx`, `web/messages/story/{en,ta,kn,hi}.ts`)**
   - Run `applyDemoParams()` on mount in both mock and live modes (`?demo=1|0`, `?d=yyyy-mm-dd`).
   - Show `DemoLayer` / `DemoBar` when `hydrated && demo.on && (isMockActive() || (Boolean(meProfile?.demo) && Boolean(story?.business.sample)))` without calling `live.activate()` unless `demo.on` is active or a story route activates it.
   - While a date-step snapshot fetch or demo reset is running in live mode, show `"Kaaval is catching up"` (`catchingUp` in `en`, `ta`, `kn`, `hi`, marked `NEEDS NATIVE REVIEW` in `ta`/`kn`/`hi`) and disable stepper/reset controls until settled.
   - Wire the Reset button in live mode to `postDemoReset(businessId, effectivePersonId)`, switch `businessId` to the returned `res.businessId`, reset the story date to `DEFAULT_STORY_DATE` (`2026-12-09`), and surface any `403`/`429`/network error via `StoryStatusBanner`.
   - Keep mock mode (`isMockActive()`) calling `resetStory()` unchanged.
   - *Check:* `npm.cmd --prefix web run lint` (`eslint` + `check-i18n.mjs`) and `npm.cmd --prefix web run build`.

4. **Verify on Vercel preview**
   - Open the PR's Vercel preview against the live Render API (`?demo=1` or long-pressing the header date) at 390px and 1440px:
     - Step `9 Dec` → `14 Dec` → `14 Jan` and verify `"Kaaval is catching up"` shows while fetching and the khata/activity screens update for scenes 3, 5, and 7.
     - Click Reset (`POST .../demo/reset`) and verify `businessId` switches to the new copy at `9 Dec`; verify non-demo / non-sample sessions hide `DemoLayer`.

## Out of scope
- Backend changes to `demo/reset` or `snapshot`.
- Per-person isolated demo copies (B-07).
- Removing `MockGate` (F-18).

## Risks / open questions
- **Shared demo copy:** Until B-07, if another user resets the demo on Render, the current copy returns `410`; clearing the stored `businessId` override on `Reload` recovers cleanly onto the latest active copy.
- **Rate limits (`429`):** Rapid stepping or repeated resets hit backend rate limits; `MockGate` / `DemoBar` surface `StoryRateLimited` with `Retry-After` while keeping the last good snapshot visible.
