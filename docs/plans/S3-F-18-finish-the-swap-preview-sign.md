# S3-F-18-finish-the-swap-preview-sign plan

Lane: C · Issue: #89 · Author: Codex/Antigravity · Date: 2026-12-14

## Goal
Complete F-18 (`#89`) on `origin/main` so production Vercel talks cleanly to the live Render API by default (`NEXT_PUBLIC_USE_MOCK=false`), removes `MockGate` cleanly in favor of `LiveSnapshotBoundary` (while preserving Door A offline Prototype & Story Mode), fixes live `/documents` session identity sync, adds the missing `cutoff_check` i18n key across all 4 locales, resolves React hydration `#418` mismatches on header session controls, and enables the `keep-warm.yml` 10-minute cron.

## Scenarios and requirements covered
NS-01..NS-14, RQ-01..RQ-08, K1..K7

## Contracts touched
None. Zero changes to `schemas/`, backend API models, or `web/src/lib/story/types.ts`.

## What going live means
- Direct route loads (`/en/khata`, `/ta/needs`, etc.) and Door B (`Try the sample shop`) talk directly to `NEXT_PUBLIC_API_URL` (`https://ledgerguard-api-q81c.onrender.com`) with Neon PostgreSQL persistence, hash-chained audit verification, Gemini/Groq processing, and real rule-pack evaluations.
- Door A (`View the prototype`) stays intact for zero-network offline walkthroughs and 7-chapter Story Mode (`#115`).
- Free-tier Render cold starts (~37s observed after idle) are mitigated by enabling the 10-minute cron in `.github/workflows/keep-warm.yml` (requires GitHub repo variable `RENDER_URL`).

## Steps
1. Replace `web/src/components/story/MockGate.tsx` with `LiveSnapshotBoundary.tsx` across `OwnerShell.tsx`, `DeskShell.tsx`, `CaPackScreen.tsx`, and `ConnectionsScreen.tsx` (removing all `MockGate` references).
2. Sync `web/src/lib/api/documents.ts` with active sample session `personId` and live numeric `clientId` (derived from active snapshot `bill.id`/`decisionId` or `session`, falling back to `ENV.demoClientId` / `ENV.demoPersonId`), and pass active identity from `StoryProvider.tsx`.
3. Add missing `story.agent.run.cutoff_check` translations in `en.ts`, `ta.ts`, `kn.ts`, and `hi.ts` (non-English marked `NEEDS NATIVE REVIEW`) so live `/activity` renders `11 Dec` plan rows without `MISSING_MESSAGE`.
4. Guard `SessionHeaderControls.tsx` chip label and badge styles on `hydrated` (matching `data-session-mode`, `showDemoToggle`, `showStoryButton`) to eliminate React hydration mismatch `#418`.
5. Uncomment `schedule: cron: "*/10 * * * *"` in `.github/workflows/keep-warm.yml` and update `docs/CONTEXT_MAP.md`.
6. Add unit tests in `web/tests/f18-swap.test.mjs` proving: no `MockGate` imports remain, `cutoff_check` exists in all 4 locales, `documents.ts` syncs live `clientId`/`personId` with fallback, and `SessionHeaderControls` gates mode chip rendering on `hydrated`.
7. Verify with `node --test tests/*.test.mjs`, `npm run lint` (`eslint` + `check-i18n.mjs`), `npm run build`. User runs `just smoke-live` and Vercel/Render env verification after merge.

## Out of scope
- Running `smoke_live.py` on live Render before merge (would reset demo copy and unlink existing Telegram chat).
- Backend API/schema/contract changes (`routes.py` `/passports*` S1 501 stubs remain untouched).
- Switching Vercel or Render dashboard env vars directly (done in external dashboards; documented in verification checklist).

## Risks / open questions
- GitHub repository variable `RENDER_URL` is currently unset; `.github/workflows/keep-warm.yml` scheduled runs will fail until `RENDER_URL` (`https://ledgerguard-api-q81c.onrender.com`) is configured in repository settings.
- Live Render `/health/deep` currently reports `model: { configured: true, reachable: false }`; owner should verify `GEMINI_API_KEY` / `GEMINI_MODEL_EXTRACT` on Render during sign-off.
