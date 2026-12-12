# S3-F-01: Swap foundation — the web reads the live snapshot

Lane: C · Issue: #80 · Author: Antigravity · Date: 2026-12-12

## Goal
Replace the fixture-only read path in `web/src/lib/story/repo.ts` with a live API read path (`GET /api/businesses/sri-murugan/snapshot?as_of=` and `GET /api/me` with `X-Person-Id`) when `NEXT_PUBLIC_USE_MOCK=false`, backed by shared loading, error, rate-limit, reset, empty, kill-switch, sample-data, and data-window UI states, while keeping `NEXT_PUBLIC_USE_MOCK=true` working unchanged.

## Scenarios and requirements covered
- Storyboard scenes: all web scenes (1, 3, 4, 5, 6, 7) on Vercel preview
- Scenarios / requirements: NS-04, NS-10, NS-12, NS-25, NS-26, NS-27; RQ-11, RQ-16, RQ-22, RQ-23; K5, K6, K7

## Contracts touched
None. All required backend endpoints and models already exist:
- `GET /api/businesses/{business_id}/snapshot?as_of=` (`StorySnapshot` in `backend/app/api/models/story.py`, matching `web/src/lib/story/types.ts`)
- `GET /api/me` (`Me` in `backend/app/api/models/story.py`)
- `GET /health/deep` (`DeepHealth` in `backend/app/api/models/health.py`, returning `killSwitch: bool`)

No new dependencies are needed (uses native `fetch`, React context/hooks, and existing `lucide-react` / `next-intl`).

## Steps
1. **Live API client and typed errors (`web/src/lib/api/story.ts`, `web/src/lib/story/types.ts`, `web/src/lib/env.ts`)**
   - Add `Me`, `DeepHealth` (minimal `killSwitch: boolean`), and `StoryApiError` (carrying `status`, `detail`, `retryAfterSeconds?: number`) types.
   - Implement `fetchMe(personId)`, `fetchSnapshot(businessId, personId, asOf?)`, and `fetchDeepHealth()` against `ENV.apiUrl` with `X-Person-Id` header and `cache: "no-store"`.
   - Parse `Retry-After` header on `429`, `detail` on `403`/`409`/`410`/5xx.
   - Default `ENV.demoPersonId` fallback to `"ramesh"` if unset for the `sri-murugan` demo when `NEXT_PUBLIC_USE_MOCK=false` (keeping `"demo-owner"` or explicit env override intact if configured).
   - *Check:* `npm run build` (TypeScript strict check) and unit/smoke verification against local/live API.

2. **Shared Story provider and `useStory()` live/mock switch (`web/src/lib/story/repo.ts`, `web/src/components/story/StoryProvider.tsx`, `web/src/app/[locale]/layout.tsx`)**
   - Keep mock mode (`isMockActive() === true`) synchronous and identical to today.
   - In live mode (`isMockActive() === false`), mount `StoryProvider` in `web/src/app/[locale]/layout.tsx` so all `useStory()` consumers on a page share a single `GET /api/me` + `GET /api/businesses/sri-murugan/snapshot?as_of=` fetch and a single `GET /health/deep` fetch per page load.
   - Extend `StoryView` with `loading`, `waking` (true after 5 s while pending), `error` (`StoryApiError | Error | null`), `lastLoadedAt`, `retry()`, `killSwitch`, and `meProfile` (`Me | null`), while keeping `story` safe when loading/errored and preserving last good `story` on transient errors.
   - Update `MockGate.tsx` so live mode is no longer blocked by the "mock only" placeholder and instead renders shared loading/error states when `story` is not yet available.
   - Update `OwnerShell.tsx`, `DeskShell.tsx`, `ComplianceLine.tsx`, `HeaderDate.tsx`, `StartScreen.tsx`, `HomeRouter.tsx`, and `useRoleGuard.ts` to handle `story` being null during initial live load, and to show `SampleMark` / sample badge only when `story.business.sample` is `true` and the data-window notice when outside `story.dataWindow`.
   - *Check:* `npm run lint` and `npm run build`; verify mock mode (`NEXT_PUBLIC_USE_MOCK=true`) renders all story screens unchanged, and live mode (`NEXT_PUBLIC_USE_MOCK=false`) issues `GET /api/me`, `GET /api/businesses/sri-murugan/snapshot?as_of=`, and `GET /health/deep` once per load.

3. **Shared state components and i18n strings (`web/src/components/story/StoryStates.tsx`, `web/messages/*.json`)**
   - Create reusable components for:
     - `StoryLoading`: page-shaped skeleton; after 5 s displays `"Waking up, about a minute"`.
     - `StoryEmpty`: icon + one-line message in the person's language.
     - `StoryError`: `"Couldn't load"` + Retry button (and stale-data banner with timestamp when last good `story` is still displayed).
     - `StoryRefused`: 403/409 reason banner/alert in the person's language.
     - `StoryRateLimited`: 429 notice with `"Try again in N minutes"` derived from `Retry-After`.
     - `StoryDemoReset`: 410 `"The demo was reset"` with Reload button (`window.location.reload()`).
     - `KillSwitchBanner`: `"Kaaval is paused. Nothing new will be drafted."` shown when `GET /health/deep` returns `killSwitch: true`.
   - Add all new UI strings to `web/messages/en.json`, `ta.json`, `kn.json`, and `hi.json` (preserving `_review` markers).
   - *Check:* `npm run lint` (includes `scripts/check-i18n.mjs`) and `npm run build`.

4. **Verification on local + Vercel preview on a phone**
   - Run `just smoke-live <api>` against the Render API.
   - Deploy/open Vercel preview (`NEXT_PUBLIC_USE_MOCK=false`, `NEXT_PUBLIC_API_URL` = Render API, `NEXT_PUBLIC_DEMO_PERSON_ID=ramesh`) on a phone (390px) and desktop (1440px).
   - Verify:
     - Network tab shows `GET /api/businesses/sri-murugan/snapshot?as_of=` with `X-Person-Id`, `GET /api/me`, and `GET /health/deep` once per load.
     - Loading/waking, error/retry, 403/409, 429, 410, empty, kill-switch banner, `Sample data` mark, and outside-`dataWindow` notice all behave as specified.
     - Storyboard web scenes (1, 3, 4, 5, 6, 7) load cleanly on the preview.

## Out of scope
- Replacing `act()` writes (`POST /api/businesses/{id}/actions`) — covered by F-04.
- Demo date stepper & `POST .../demo/reset` wiring — covered by F-17.
- Screen-specific live wiring beyond the shared snapshot read path (Khata trace F-02, Needs F-03, Activity/decisions F-06, Uploads F-07/F-09, Supplier page F-08, CA workspace F-10, Telegram connect F-13, Go-live removal of `MockGate` F-18).

## Risks / open questions
- **Render cold start:** First request after idle can take ~60s; the 5s waking message in `StoryLoading` must not abort the fetch early.
- **CORS on Vercel preview:** The Vercel preview origin must be in the Render API's `CORS_ALLOWED_ORIGINS` before testing on a phone.
- **Person switching in live mode:** Until F-17/F-04 land, `sessionStore` may be empty on first visit; in live mode `StoryProvider` should fall back to `ENV.demoPersonId` (or `me.person.id` from `GET /api/me`) so `X-Person-Id` is always sent.
