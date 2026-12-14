# S3-ca-desk-v2 plan

Lane: C · Issue: post-freeze polish · Author: Antigravity · Date: 2026-12-14

## Goal
Redesign the CA Exception Passport (`/ca`) into a 1440px side-by-side work desk (`queue -> evidence -> decision`) with a slim top summary/sign-off strip and grouped tabs (`Review`, `Reconciliation`, `Figure trace`, `Audit`), still usable at 390px, merged off `origin/main` before 17:00 IST.

## Scenarios and requirements covered
- NS-10 (`A-117` GSTIN checksum fail held beside GSTR-2B status)
- NS-12 (`ca_decided`, `case_closed`, `signed_off` human-recorded decisions and L2 accountability)
- NS-26 (`A-045` cement rate mismatch release with required note and `UNVERIFIED` rule pack display)
- R8 / R9 (desk typography, "Held for the CA's decision" never pre-judged, Kaaval small head only, 4 languages with English default)

## Contracts touched
None. Zero changes to backend API, `web/src/lib/story/types.ts`, tax calculations, or `data/`.

## Steps
1. **Queue, validation & sorting helpers** (`web/src/lib/story/ca-display.ts`, `web/tests/ca-display.test.mjs`)
   - Extend `canSubmitCaDecision(option, acting, note)` so `option` starts empty and `note` is required when supplied (backward-compatible with existing 2-arg callers).
   - Add pure queue-ordering and auto-advance helpers (`orderCaQueue`, `pickNextQueueItemId`, `allCaHeldItemsDecided`) covering three ordered buckets:
     1) **Awaiting CA**: open `caFlags` (tiles ₹3,600 bill) and open `rateCases` (`A-045`),
     2) **Held (bookkeeper / other)**: bills with `gstin_held` (`A-117`: `"In GSTR-2B · held: GSTIN check failed"`, `"Bookkeeper to confirm"`),
     3) **Decided**: resolved `caFlags` and closed `rateCases`.
   - Unit-test all new helpers in `web/tests/ca-display.test.mjs` (`node --test`).

2. **Slim top strip & sign-off + pack link** (`web/src/components/story/PassportScreen.tsx`, `web/src/components/story/CaWorkspaceExtras.tsx`)
   - Replace the stacked header + 2-card KPI grid with one slim horizontal top strip (`1440px` single-row layout, wrapping cleanly at `390px`):
     - Business name, GSTIN, period, as-of date, `Sample` badge.
     - Inline KPIs: Payable, Matched in GSTR-2B, Credit waiting, Held count, `"Awaiting you: N"`.
     - Right cluster: Sign-off status pill, `/pack` link (`CA pack`) beside Sign off, and a **Sign off** trigger/popover (note + confirm) disabled with a clear visible reason until `allCaHeldItemsDecided && after2b` (requiring **both** tiles decision and `A-045` release).

3. **Tabs above the centre & collapsed trace/details** (`web/src/components/story/PassportScreen.tsx`, `web/src/components/story/CaWorkspaceExtras.tsx`)
   - Four tabs above the desk: `Review` (default), `Reconciliation`, `Figure trace`, `Audit`.
   - `Reconciliation`: reuse `CaReconciliationPanel` (0457 shows `₹59,000` total / `IGST ₹9,000` tax; `A-117` shows `"In GSTR-2B · held: GSTIN check failed"`).
   - `Figure trace`: move `TraceBreakdown` into the `Figure trace` tab and collapse each figure section (`Output tax`, `Matched in GSTR-2B`, `Credit waiting`, `Cash payable`) inside native `<details>` groups.
   - `Audit`: reuse `CaAuditAndCommsPanel` plus `Download JSON` and `Print` actions.

4. **3-column Review desk (`queue -> evidence -> decision`)** (`web/src/components/story/PassportScreen.tsx`)
   - **Left (`17.5rem`)**: Grouped queue buttons (`min-h-11`, `aria-current`, `focus-visible:ring-2 focus-visible:ring-brass`). Each row shows `supplier · bill no. · amount (total / tax) · status chip`. Uses `"Held for the CA's decision"` (never pre-judged) for open CA items and both statuses for `A-117`.
   - **Centre (`minmax(0, 1fr)`)**: Evidence for selected item:
     - Total and tax shown separately in header & line summary.
     - Highlighted discrepancy callout (rate 28% vs 18% on `A-045`; GSTIN check failed on `A-117`; question context on tiles).
     - Side-by-side original bill image (`<BillImage />` with zoom lightbox trigger) and extracted line items table.
     - GSTR-2B record row where present (`trace?.creditConfirmed.lines`).
     - Collapsed `<details>` section titled `Details` containing `<CaseLineageStrip />`, SHA-256 hash, plain source, rule pack versions, and `<PlainAssessmentSummary />` / decision record.
   - **Right (`19.5rem`)**: Decision / release panel:
     - Rule summary, citation, and `"rule not yet verified"` badge shown **once** here.
     - For `caFlags` & `rateCases`: options start with nothing pre-selected, note is **required**, who/when/note shown after saving, and saving auto-advances `selectedId` via `pickNextQueueItemId`.
     - For `held_not_ca` (`A-117`): read-only `"Bookkeeper to confirm"` notice (no CA decision controls).

5. **Translations (4 locales)** (`web/messages/story/en.ts`, `ta.ts`, `kn.ts`, `hi.ts`)
   - Add all new `story.passport` keys in `en`, `ta`, `kn`, `hi` (`NEEDS NATIVE REVIEW` marker kept on non-English files).

6. **Verification & PR**
   - `node --test web/tests/ca-display.test.mjs`
   - `npm --prefix web run lint` (`eslint` + `scripts/check-i18n.mjs`)
   - `npm --prefix web run build` (`next build --webpack` + TypeScript)
   - `uv run --directory backend python -m pytest tests/test_s2_contract.py tests/test_s3_channel_contract.py -q`
   - Preview check as Prakash on `2026-12-14` (`1440px` + `390px`) verifying tiles `"Not blocked"` -> Khata `₹62,600 / ₹28,000`, `A-045` release enabling Sign off only after both, `0457` `₹59,000` total / `₹9,000` tax, `A-117` both statuses, nothing pre-selected, and capture a `1440px` screenshot.
   - Open PR via `gh pr create --body` (never commit `pr-*.md`).

## Out of scope
- Any changes to backend tax math, API routes/schemas, `types.ts`, or synthetic sample data.
- Adding new npm or Python dependencies.
- Redesigning `/desk`, `/bills`, `/pack`, or owner Khata screens.

## Risks / open questions
- In offline mock mode (`story.bills` omits `sms-007`), tiles bill row falls back cleanly to flag metadata (`Shop-floor tiles bill`, `₹3,600`) while live preview shows `sms-007` (`HTH-094`) with its full bill image and lines.
- Strict 17:00 IST merge window: keep components modular inside `PassportScreen.tsx` / `CaWorkspaceExtras.tsx` to avoid multi-PR conflicts.
