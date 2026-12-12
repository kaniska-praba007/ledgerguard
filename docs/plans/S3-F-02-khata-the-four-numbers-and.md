# S3-F-02: Khata — the four numbers and their "Why?" from the API

Lane: C · Issue: #82 · Author: Antigravity · Date: 2026-12-12

## Goal
Wire `/khata` (`KhataScreen`) and its "Why?" drawers to the live `snapshot.month` figures and `GET /api/businesses/{businessId}/figures/{period}/trace?as_of=` endpoint so every figure displays server-computed strings and its backing bills, records, and set-off steps, while keeping mock mode working unchanged.

## Scenarios and requirements covered
- Storyboard scenes: 1 (the khata, ₹9,000 stuck), 5 (final-list wording), 6 (numbers change to ₹62,600 and ₹28,000 after CA decision)
- Scenarios / requirements: NS-04, NS-10, NS-12, NS-25, NS-26, NS-27; RQ-11, RQ-16, RQ-22, RQ-23; K5, K6, K7

## Contracts touched
None. The required backend endpoint and models already exist in `backend/app/api/story_routes.py` (`get_trace`) and `backend/app/api/models/story.py` (`FigureTrace`, `TraceFigure`, `TraceLine`). Client-only TypeScript mirrors (`FigureTrace`, `TraceFigure`, `TraceLine`, `TraceLineKind`) will be placed in `web/src/lib/api/story.ts` rather than `web/src/lib/story/types.ts` so `backend/tests/test_s2_contract.py` stays green.

No new dependencies are needed.

## Steps
1. **Add trace API client and types (`web/src/lib/api/story.ts`)**
   - Add client-only types `TraceLineKind`, `TraceLine`, `TraceFigure`, `FigureTrace`, and `PackRef` matching `backend/app/api/models/story.py` (camelCase JSON).
   - Add `fetchFigureTrace(businessId, personId, period, asOf?)` calling `GET /api/businesses/{businessId}/figures/{period}/trace?as_of={asOf}` with `X-Person-Id` and `StoryApiError` handling.
   - *Check:* `npm.cmd --prefix web run build` (TypeScript strict check) and `uv run --directory backend python -m pytest tests/test_s2_contract.py`.

2. **Add `FigureTraceSheet` / `FigureWhyButton` for all four khata numbers (`web/src/components/story/FigureTraceSheet.tsx`, `web/src/components/story/WhyDrawer.tsx`)**
   - Build a reusable `FigureWhyButton` + `Sheet` that lazily fetches `fetchFigureTrace(businessId, effectivePersonId, month.period, story.asOf)` when opened in live mode (using `StoryLoading`, `StoryStatusBanner`, and `StoryEmpty` from `StoryStates.tsx`), and displays the `TraceFigure` lines (`label`, `ref`, `kind`, `igst`/`cgst`/`sgst` formatted as strings with no browser arithmetic, `included` badge, `reason`, and `packs`).
   - In mock mode (`isMockActive()`), derive a read-only `TraceFigure` from `story` or keep `WhyContent` for `stuck` so mock mode continues working unchanged.
   - For `stuck`, keep the case-level explanation (`WhyContent`) and link to the chase case alongside the trace lines.
   - *Check:* `npm.cmd --prefix web run lint` and `npm.cmd --prefix web run build`.

3. **Update `KhataScreen` for live snapshot & edge cases (`web/src/components/story/KhataScreen.tsx`, `web/messages/story/{en,ta,kn,hi}.ts`)**
   - Attach `"Why?"` triggers to all four `LedgerRow`s (`taxCollected`, `creditConfirmed`, `stuck`, `toPay`) backed by `FigureTrace`.
   - On `stuck`, show when it comes back (`chase.checkOn`) and link to `caseHref.open(chase.id)` when `!closed`.
   - Guard `stuckCase(story)` when `undefined` (and render `StoryEmpty` when `story.bills.length === 0` with `"Photograph your first bill"`).
   - Gate `<SampleMark />` on `story.business.sample`.
   - Ensure `month.basis === "estimate_ims"` shows `"Estimate until the 14th"` (`basisEstimate`) and `final_2b` shows `basisFinal`.
   - Add any new i18n keys to `en.ts`, `ta.ts`, `kn.ts`, and `hi.ts` (marking new `ta`/`kn`/`hi` strings `NEEDS NATIVE REVIEW`).
   - *Check:* `npm.cmd --prefix web run lint` (includes `scripts/check-i18n.mjs`) and `npm.cmd --prefix web run build`.

4. **Verification on Vercel preview**
   - Verify on the PR's Vercel preview against the live Render API at 390px (phone) and 1440px (desktop):
     - 14 Dec shows ₹90,600 / ₹59,000 / ₹9,000 / ₹31,600 from `snapshot.month`.
     - Clicking `"Why?"` on each of the four numbers lists the bills/records from `GET /api/businesses/sri-murugan/figures/2026-11/trace`.
     - After CA "not blocked" decision on `sms-007`, `/khata` shows ₹62,600 and ₹28,000.
     - Mock mode (`NEXT_PUBLIC_USE_MOCK=true`) still works unchanged.

## Out of scope
- Demo date stepper & reset wiring (F-17).
- Live write actions on `/case/[caseId]` (F-04) and CA workspace (F-10).
- Removing `MockGate` (F-18).

## Risks / open questions
- **Empty `stuckCaseIds`:** If a business or date has no open supplier chase in `stuckCaseIds`, `KhataScreen` previously did `stuckCase(story)!` and would crash; guarding `chase` prevents this.
- **No browser money math:** `TraceLine` exposes `igst`, `cgst`, `sgst` as separate `Money` strings; the UI must display non-zero tax components directly without adding them in the browser.
