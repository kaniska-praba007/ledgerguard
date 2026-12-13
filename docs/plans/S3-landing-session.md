# S3-landing-session plan

Lane: C · Issue: #89 (absorbs F-18) · Author: Antigravity · Date: 2026-12-13

## Goal
Make English the default entry route (`/` → `/en`), replace the root home redirect at `/[locale]` with a public three-door landing page (`View the prototype`, `Try the sample shop`, `Start your own shop`), and back runtime mode/session switching with a `sessionStorage`-persisted `SessionProvider` cleanly supporting both zero-API mock previews and the live API without changing `types.ts` or backend code.

## Scenarios and requirements covered
- Entry and routing across all persona flows (`F-01`–`F-18` / `#89`)
- Language switcher visible on every page (`en`, `ta`, `kn`, `hi`) with existing translations preserved
- `AGENTS.md` non-negotiables: zero API calls in mock mode, honest labels (`Prototype`, `Sample shop`, `Coming next`), zero ITC-eligibility conclusions

## Contracts touched
None. `web/src/lib/story/types.ts` and `backend/` remain untouched (`backend/tests/test_s2_contract.py` stays green). No new npm dependencies are introduced.

## Steps

1. **English default routing & root replacement**
   - **Files:** `web/src/i18n/routing.ts`, `web/src/app/[locale]/page.tsx`, `web/src/components/session/LandingScreen.tsx`
   - Change `routing.defaultLocale` from `"ta"` to `"en"` (keeping `localeDetection: false` and locales `["ta", "kn", "hi", "en"]` so `proxy.ts` sends `/` to `/en`).
   - Replace `HomeRouter` in `web/src/app/[locale]/page.tsx` with `LandingScreen` (so `/[locale]` always serves the landing page rather than redirecting immediately).
   - **Check:** Navigating to `/` redirects to `/en` and renders the three-door landing page; language switcher stays visible on `/en`, `/ta`, `/kn`, `/hi`.

2. **Runtime `SessionProvider` & `sessionStorage` persistence**
   - **Files:** `web/src/lib/session/session.ts`, `web/src/components/session/SessionProvider.tsx`, `web/src/lib/env.ts`, `web/src/lib/api/documents.ts`, `web/src/app/[locale]/layout.tsx`
   - Extend `SessionState` in `web/src/lib/session/session.ts` with `createBrowserStore(..., { storage: "session" })` holding:
     - `mode`: `"mock" | "sample" | "own" | null`
     - `personId`: `PersonId | null`
     - `businessId`: `string`
     - `locale`: `Lang`
     - `demoDate`: `StoryDate | null`
   - Add `SessionProvider` (mounted inside `web/src/app/[locale]/layout.tsx` wrapping `StoryProvider` and `DemoLayer`) exposing `{ session, effectiveMode, startPrototype, startSampleShop, setPersonId, setLocale, setDemoDate, leaveSession }`.
   - Keep `NEXT_PUBLIC_USE_MOCK` (`ENV.useMock`) strictly as the fallback default when no active session exists (`session.mode === null`). Update `isMockActive()` in `web/src/lib/env.ts` to read the active `sessionStorage` session mode at runtime (`"mock"` → `true`; `"sample"` / `"own"` → `false`), and switch the `ENV.useMock === "true"` checks in `web/src/lib/api/documents.ts` to `isMockActive()`.
   - `leaveSession()` clears session storage (`lg.session.v1`, demo state/story date overrides, cached traces/decisions) and routes back to `/[locale]` (`/` under current locale).
   - **Check:** Hard reload (`F5`) preserves `mode`, `personId`, `businessId`, `locale`, and `demoDate`; `"Leave session"` clears `sessionStorage` and returns to `/[locale]`.

3. **`StoryProvider`, `MockGate`, `DemoLayer`, and role guards read session mode at runtime**
   - **Files:** `web/src/components/story/StoryProvider.tsx`, `web/src/components/story/MockGate.tsx`, `web/src/lib/story/repo.ts`, `web/src/components/demo/DemoLayer.tsx`, `web/src/components/session/useRoleGuard.ts`
   - Read runtime mock status inside `StoryProvider`, `useStoryStatus()`, `act()`, and `MockGate` cleanly via `SessionProvider` / `isMockActive()`.
   - When `mode === "mock"`, `StoryProvider` never triggers `fetchMe`, `fetchSnapshot`, or `fetchDeepHealth` (zero API network requests). When switching from `"mock"` to `"sample"` via landing or `"Leave session"`, clear prior snapshot/trace/decision caches and activate live fetching for `businessId` and `effectivePersonId`.
   - Sync `SessionProvider.demoDate` with `storyStore` / `DemoLayer` date stepping (`setDemoDate`).
   - Update `useRoleGuard` so entering `"Prototype"` on `/en/khata` preserves the active landing `locale` unless the user explicitly switches language via `<LanguageSwitcher />` (while still redirecting unauthenticated `"sample"` visitors to `/start?next=...`).
   - **Check:** DevTools Network tab records zero API requests in `"mock"` mode across `/khata`, `/needs`, `/activity`, `/capture`, `/ca`, `/bills`; switching to `"sample"` triggers live snapshot fetch.

4. **Landing page & Start screen integration**
   - **Files:** `web/src/components/session/LandingScreen.tsx`, `web/src/components/session/StartScreen.tsx`
   - Render on `/[locale]`:
     - `<ComplianceLine />` at top + header with `LampGlyph`, `LedgerGuard`, and `<LanguageSwitcher />`
     - One-line promise + exact trust line (`"Never files · Asks your OK · Sends tax-rule questions to your CA"`)
     - Three doors:
       1. **View the prototype** → starts `mode: "mock"`, sets `personId: "ramesh"`, `demoDate: "2026-12-09"`, preserves landing `locale`, opens `/khata`.
       2. **Try the sample shop** → starts `mode: "sample"` (`businessId: ENV.demoBusinessId`), preserves landing `locale`, opens `/start` to pick Ramesh / Lakshmi / Prakash.
       3. **Start your own shop** → disabled button/card showing `"Coming next"`.
   - Enhance `StartScreen.tsx` top bar with visible `<LanguageSwitcher />`, current mode chip (`Sample shop` / `Prototype`), and `"Leave session"` link back to `/[locale]`.
   - **Check:** All three doors match behavior at `390px` and `1440px`; Door C is disabled and clearly labeled `"Coming next"`.

5. **Header mode chip & `"Leave session"` across app shells**
   - **Files:** `web/src/components/story/OwnerShell.tsx`, `web/src/components/story/DeskShell.tsx`, `web/src/components/story/ConnectionsScreen.tsx`, `web/src/components/AppHeader.tsx`
   - Display a compact mode chip in every shell header (`"Prototype"` for `mock`, `"Sample shop"` for `sample`) alongside `<LanguageSwitcher />` and a `"Leave session"` action (`leaveSession()` → `/[locale]`).
   - Ensure touch targets ≥ 44px on mobile and clean wrapping at `390px` and `1440px`.
   - **Check:** Mode badge (`Prototype` / `Sample shop`), language switcher, and `"Leave session"` are visible and functional on every authenticated/mock route.

6. **Additive i18n keys without altering existing translations**
   - **Files:** `web/messages/story/en.ts`, `web/messages/story/ta.ts`, `web/messages/story/kn.ts`, `web/messages/story/hi.ts`
   - Preserve every existing translation key/value untouched. Add only new `landing` and `session` keys (door labels, trust line, `Coming next`, `Prototype`, `Sample shop`, `Leave session`) across all four locales with `// NEEDS NATIVE REVIEW` comments on new `ta`, `kn`, `hi` strings so `scripts/check-i18n.mjs` passes.
   - **Check:** `git diff` confirms zero existing translation values changed; `npm.cmd --prefix web run lint` passes i18n parity check.

7. **Verification (`lint`, `build`, contract test, live/preview viewport check)**
   - Run `npm.cmd --prefix web run lint`, `npm.cmd --prefix web run build`, and `uv run --directory backend python -m pytest tests/test_s2_contract.py`.
   - Test in browser at `390×844` and `1440×900`: `/` redirects to `/en`, Door A (`Prototype`, 0 network calls), Door B (`Sample shop` → `/start` → Ramesh/Lakshmi/Prakash), Door C (`Coming next` disabled), page refresh keeps session & demo date, language switch works on every page, and `"Leave session"` clears `sessionStorage` and returns to `/[locale]`.

## Out of scope
- Real phone/OTP authentication or multi-tenant onboarding (`mode: "own"` remains disabled as `"Coming next"`).
- Changes to backend endpoints, Pydantic models, `web/src/lib/story/types.ts`, or existing translated copy.
- Visual redesign of internal story card contents beyond header mode chip, language switcher, and `"Leave session"` controls.

## Risks / open questions
- **Strict i18n key parity (`scripts/check-i18n.mjs`):** Existing translations remain completely untouched; new UI strings for `landing` and the header `session` chip/`"Leave session"` must exist in `en`, `ta`, `kn`, and `hi` story files so CI lint passes (marked `// NEEDS NATIVE REVIEW` in Indic files).
- **Direct deep link without session (e.g. `/en/khata` directly):** When no `sessionStorage` entry exists, `SessionProvider` falls back to `NEXT_PUBLIC_USE_MOCK` so existing preview URLs and direct route tests continue functioning seamlessly.
- **Worktree dependencies:** `npm.cmd --prefix C:\dev\lg-landing\web ci` will be run when building starts, since the fresh worktree does not have `node_modules` yet.
