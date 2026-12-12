# S3-F-08: Supplier page `/s/[token]` plan

Lane: C · Issue: #81 · Author: Antigravity · Date: 2026-12-12

## Goal
Build the standalone, unauthenticated `/s/[token]` supplier confirmation page (`GET /api/supplier-responses/{token}` and `POST /api/supplier-responses/{token}`) rendered in the supplier's API-returned `lang`, labelled `Simulated`, and recording the supplier's reply as evidence without exposing any other business data.

## Scenarios and requirements covered
- Storyboard scene: 4 (The supplier answers — Kannada supplier opens link and taps "Added it"; recorded as evidence, case remains open)
- Scenarios / requirements: NS-12, NS-30, NS-31; K7 (supplier reply is evidence only, never closes a case or states ITC eligibility)

## Contracts touched
None. `SupplierPageOut` and `SupplierLinkOut` already exist in `web/src/lib/story/types.ts` and `backend/app/api/models/story.py`. Client-only request/response types (`SupplierChoice`, `SupplierResponseIn`, `SupplierResponseOut`) live in `web/src/lib/api/supplier.ts` so `backend/tests/test_s2_contract.py` remains untouched and green.

No new dependencies are needed.

## Steps
1. **Allow `/s/<token>` without a locale prefix (`web/src/proxy.ts`)**
   - Update `config.matcher` to exclude `/s` and `/s/...` (`s(?:/|$)`) while keeping `/start` and all other localized routes handled by `next-intl`.
   - *Check:* `npm.cmd --prefix web run build` and verify `/s/<token>` does not redirect to `/ta/s/<token>`.

2. **Add standalone supplier API client (`web/src/lib/api/supplier.ts`)**
   - Add client-only types `SupplierChoice` (`"added" | "something_wrong"`), `SupplierResponseIn`, and `SupplierResponseOut`.
   - Add `fetchSupplierPage(token)` (`GET /api/supplier-responses/{token}`) and `submitSupplierResponse(token, body)` (`POST /api/supplier-responses/{token}`) without `X-Person-Id`, reusing `StoryApiError` and `Retry-After` parsing for `403`, `404`, `410`, `429`, `503`, and network/5xx errors.
   - *Check:* `npm.cmd --prefix web run build` (TypeScript strict check).

3. **Add four-language copy for the supplier page (`web/messages/story/{en,ta,kn,hi}.ts`)**
   - Add `supplierPage` keys across `en`, `ta`, `kn`, and `hi` (marking new Tamil, Kannada, and Hindi text `NEEDS NATIVE REVIEW`) covering: simulated badge, purpose prompt, bill summary fields (asking business, supplier name, bill number, date, total), optional note input, "Added it" and "Something's wrong" actions, thank-you / already-sent confirmation, bad/expired link (`404`/`410`/`403`/`503`), and one-line privacy notice.
   - *Check:* `npm.cmd --prefix web run lint` (`scripts/check-i18n.mjs` passes with zero missing keys or placeholder mismatches).

4. **Build the standalone `/s/[token]` layout and page (`web/src/app/s/layout.tsx`, `web/src/app/s/[token]/page.tsx`, `web/src/components/story/SupplierPageClient.tsx`)**
   - `web/src/app/s/layout.tsx`: sibling root layout to `web/src/app/[locale]/layout.tsx` (no `app/layout.tsx` exists, so each top-level segment provides `<html>` and `<body>`) with Noto fonts, `globals.css`, `robots: { index: false, follow: false }`, and `referrer: "no-referrer"`, without `StoryProvider`, `DemoLayer`, or `KillSwitchBanner`.
   - `SupplierPageClient`: fetches `SupplierPageOut` on mount, wraps rendered states in `NextIntlClientProvider` with `locale={lang}` and the matching `messages/story/{lang}` bundle so `StoryLoading`, `StoryError`, and `StoryRateLimited` from `StoryStates.tsx` render in `data.lang` without `StoryProvider`.
   - Displays only `businessName`, `supplierName`, `billNo`, `billDate` (`formatStoryDate`), and `total` (`rupees`, string display only, no arithmetic), labelled `Simulated`, with the one-line privacy notice and no kill-switch banner or other business data.
   - Supports one-tap `"Added it"` and `"Something's wrong"` submission (with optional note up to 500 chars), thank-you state on `200` (persisted per token in `sessionStorage` as a convenience) and on `409` (server-decided already answered), and error/429/bad-or-expired-link states.
   - *Check:* `npm.cmd --prefix web run lint`, `npm.cmd --prefix web run build`, probe `/s/test-token` (`200`, `noindex`, `no-referrer`), `/start` (`307` -> `/ta/start`), and `/en/khata` (`200`) on `next start`, and verify on Vercel preview at 390px and 1440px.

## Out of scope
- Showing `"supplier says added"` on the owner's `/case/[caseId]` view (covered in F-04).
- Backend changes to `supplier_page.py` or `story_routes.py`.
- Real supplier login or WhatsApp Cloud API delivery.

## Risks / open questions
- `GET /api/supplier-responses/{token}` does not return an `alreadyAnswered` boolean; persisting `{ choice, recordedOn }` per token in `sessionStorage` handles in-tab/session reloads cleanly while keeping fresh links interactive.
- Cold Render start may take ~1 minute on first load; `StoryLoading` shows the 5s waking message.
