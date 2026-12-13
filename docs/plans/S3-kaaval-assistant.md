# S3-kaaval-assistant: 4-tile quick actions & second-skin Ask Kaaval dashboard assistant

Lane: C · Issue: #__ · Author: Antigravity · Date: 2026-12-13

## Goal
Reorganize Owner Home (`KhataScreen`) so Quick Actions form a 4-tile `grid-cols-2 sm:grid-cols-4` row (`Add bill`, `Activity`, `Nov pack`, `Connections`) without duplicate bottom-right link banners, and embed an interactive, second-skin **Ask Kaaval** assistant in the dashboard (plus a compact dock drawer on other owner pages) backed by `POST /api/businesses/{business_id}/ask` in live mode and grounded `StorySnapshot` facts in mock mode.

## Scenarios and requirements covered
- Storyboard / Requirements: Ask Kaaval (`L0` grounded Q&A with citations, compliance refusals, and direct deep-links to `L2` confirmation flows), Owner Home clarity.
- Non-negotiables (`AGENTS.md`):
  - Zero browser pass/fail rules or invented numbers; all figures come straight from `StorySnapshot` / server `Answer.aiWritten.facts`.
  - Never state ITC eligibility; eligibility/legal/filing questions return compliant refusals routing to CA/lawyer.
  - Assistant answers are strictly read/link (`L0`); any state-changing action opens the existing human approval screen (`L2`).
  - No new npm dependencies; `en`, `ta`, `kn`, `hi` copy with `NEEDS NATIVE REVIEW` on `ta`/`kn`/`hi`.

## Contracts touched
None. Reuses existing `AskIn`, `Answer`, `AiWritten`, `Refusal` types (`web/src/lib/story/types.ts`) and `POST /api/businesses/{business_id}/ask` (`backend/app/api/ask_routes.py`).

## Steps
1. **Plan & branch setup (`docs/plans/S3-kaaval-assistant.md`)**: Write slice plan on `feat/s3-khata-assistant`.
2. **Ask API & Mock client (`web/src/lib/api/story.ts`, `web/src/lib/mock/story/ask.ts`)**:
   - Add `postAsk(businessId, personId, body, asOf)` calling `POST /api/businesses/{business_id}/ask` (`StoryApiError` handles `429 Retry-After` and network errors).
   - Add `askMockStory(story, question, lang)` matching `Answer` shape with deterministic compliance refusals and snapshot-derived facts across `en`, `ta`, `kn`, `hi`.
3. **Second-skin Assistant UI (`web/src/components/story/KaavalAssistant.tsx`, `web/src/components/story/OwnerShell.tsx`)**:
   - Build shared `KaavalAssistant` component: proactive opening summary based on live `StorySnapshot` state, dynamic quick-question chips, free-text prompt form (with character bound `<= 500`), turn history, `AiWrittenBlock` attribution + expandable grounded facts, direct contextual action pills (e.g. jump to Bill `0457` chase approval, Tiles record question, CA Pack, or Activity), and `StoryStatusBanner` for errors / `429` countdown / kill switch.
   - Surface compact `Ask Kaaval` dock trigger + `KaavalSheet` in `OwnerShell` on non-`/khata` owner routes so Kaaval remains one tap away everywhere without overlapping the mobile nav.
4. **Owner Home layout & 4-tile grid (`web/src/components/story/KhataScreen.tsx`)**:
   - Expand `Purchase bills & records` quick-action row from `grid-cols-3` to `grid-cols-2 sm:grid-cols-4` (`Add bill`, `Activity`, `{monthShort} pack`, `Connections`).
   - Remove both trailing bottom-right link banners (`Open Kaaval Activity Centre` and `Your {month} pack`).
   - Render embedded `KaavalAssistant` in the bottom-left column of `KhataScreen`, balancing the left and right columns cleanly.
5. **Localization & verification (`web/messages/story/{en,ta,kn,hi}.ts`)**:
   - Add `story.assistant.*` and `story.khata.quickPack` keys cleanly across all 4 locales.
   - Run `npm run lint` (`eslint` + `check-i18n.mjs`) and `npm run build` (`next build --webpack` + TypeScript).

## Out of scope
- Real microphone STT/TTS audio streaming (deferred to the Sarvam/Telegram voice milestone).
- Any backend Python edits or contract changes.

## Risks / open questions
- Keep mobile dock placement (`bottom-20` on `< @3xl/app`, `bottom-5` on desktop) clear of sticky mobile nav tabs and `hidden` in print view (`.no-print`).
