# S3-ca-pack: Ready for your CA — November pack (`/[locale]/pack`)

Lane: C · Issue: #__ · Author: Antigravity · Date: 2026-12-13

## Goal
Add a single printable, 390px-friendly `"Ready for your CA: {month} pack"` document at `/[locale]/pack` (visible to `owner`, `family`, `bookkeeper`, and `ca`), backed solely by `useStory()` + `fetchFigureTrace()` (plus read-only `/api/audit/verify` status when available) with zero browser money maths, Print (`window.print()`), shared CA JSON export (`<business>-<period>-ca-pack.sample.json`), and links from Owner Home (`KhataScreen`) and the CA workspace (`PassportScreen`) after sign-off.

## Scenarios and requirements covered
- Storyboard scenes: 1/5/6/7 (CA & owner review pack, audit chain verification, sign-off summary)
- Scenarios / requirements: NS-04, NS-10, NS-12, NS-25, NS-26; RQ-11, RQ-16, RQ-22; K5, K6, K7
- Compliance & visual rules:
  - No backend changes, no `web/src/lib/story/types.ts` changes, no new npm dependencies.
  - Zero browser money maths: every amount renders directly from `StorySnapshot` (`month.*`, `bills.*`, `cases.*`, `caFlags.*`) and `FigureTrace`.
  - No GSTR-3B table numbers on any figure.
  - Kaaval: `KaavalIcon` (small 2D mark only, no 3D poses, with `// TODO(mascot)` comment) because `/pack` is a formal document.
  - 4 languages (`en`, `ta`, `kn`, `hi`) with English default and `NEEDS NATIVE REVIEW` markers on new `ta`/`kn`/`hi` strings.

## Contracts touched
None. Reuses existing `StorySnapshot` (`useStory()`), `FigureTrace` (`fetchFigureTrace` in `web/src/lib/api/story.ts`), and `AuditVerifyOut` (`paths["/api/audit/verify"]` in `web/src/lib/api-types.ts`). Zero changes to `backend/`, `schemas/`, or `web/src/lib/story/types.ts`.

## Steps
1. **Shared CA pack export helper & audit verify helper (`web/src/lib/story/ca-pack.ts`, `web/src/lib/api/story.ts`, `web/src/components/story/PassportScreen.tsx`)**
   - Extract the JSON export builder and browser download trigger from `PassportScreen.tsx` (`exportCaPackJson(story, trace, log, signedOff)`) into `web/src/lib/story/ca-pack.ts` with filename `<business>-<period>-ca-pack.sample.json` (using slugified `story.business.id` + `story.month.period`, e.g. `sri-murugan-2026-11-ca-pack.sample.json`).
   - Update `PassportScreen.tsx` to use the shared helper so both `/ca` and `/pack` produce identical JSON and filename (`<business>-<period>-ca-pack.sample.json`).
   - Add `fetchAuditVerify(chain)` in `web/src/lib/api/story.ts` calling `GET /api/audit/verify?chain=...` (read-only, typed from `AuditVerifyOut` in `web/src/lib/api-types.ts`, never touching `types.ts`) and derive `auditChainId` safely from existing `dc-<client>-<yyyy>-<mm>-...` `decisionId` refs (`period:<client>:<period>`) when in live mode.
   - *Check:* `npm run lint` and `npm run build` in `C:\dev\lg-pack\web`.

2. **Printable `/[locale]/pack` document (`web/src/app/[locale]/pack/page.tsx`, `web/src/components/story/CaPackScreen.tsx`, `web/src/app/globals.css`)**
   - Add Next.js route `web/src/app/[locale]/pack/page.tsx` rendering `<CaPackScreen />`.
   - Wrap `CaPackScreen` with `useRoleGuard(["owner", "family", "bookkeeper", "ca"])`, `<ComplianceLine />`, and `<MockGate>` (never creating a custom mascot component).
   - Top `.no-print` action bar: Back link (to `HOME_BY_ROLE[me.role]`), `LanguageSwitcher`, `Print` button (`window.print()`), and `Download JSON` button (`exportCaPackJson(...)`).
   - Single A4-friendly, `390px`-responsive document sheet (`max-w-4xl` on screen, clean full-width A4 print layout via `@page` / `print:` utilities in `globals.css`):
     1. **Document header:** Existing `<KaavalIcon className="size-5 shrink-0" />` with `// TODO(mascot)` comment, title `"Ready for your CA: {month} pack"`, business name & GSTIN, period, as-of date, and `"Sample data · simulated filing · not advice"`.
     2. **The four numbers with their trace lines:** `Output tax` (`taxCollected`), `Matched in GSTR-2B` (`creditConfirmed`), `Missing / stuck` (`stuck`), and `Payable` (`toPay`, with `estimate` vs `final_2b` basis), each listing the bills / return records from `FigureTrace` (`trace.*.lines` in live mode; linked `story.bills` / `story.cases` references in mock mode, with zero arithmetic in the browser and zero GSTR-3B table numbers).
     3. **Credit waiting (`0457`):** Bill `0457` (`chase`), supplier, amount at stake, current stage/status (chase opened, supplier said added, missed cutoff, or verified/recovered on `verifiedOn`).
     4. **CA decisions:** Resolved `caFlags` & closed `rateCases` showing who decided (`personById`), when (`on`, `time`), choice/option, and note.
     5. **Held items still open:** Any undecided `caFlags` (`sms-007` shop-floor tiles bill), held `rateCases` (`A-045`), or undecided/open `unknown_record` (`₹7,200` IMS-only ceramic tiles record) clearly distinguished and marked as held for CA/owner action.
     6. **Sign-off line:** `"Signed off by {name}, {date} {time}"` (e.g. `"Signed off by Prakash, <date time>"`) when `realSignOff || story.close?.caSignedOff` exists, otherwise `"Not signed off yet"`.
     7. **Audit status:** Displays live `/api/audit/verify?chain=...` verification result (`ok`, event count, or break reason) with a clickable link to `${ENV.apiUrl}/api/audit/verify?chain=...` when available (and an honest sample/offline note in mock mode or if unavailable).
     8. **Footer:** `"LedgerGuard prepares and checks. Your CA files GSTR-3B."`
   - *Check:* Verify A4 print preview (`@media print`, `.no-print` hidden) and `390px` mobile layout with zero horizontal overflow.

3. **Navigation links & 4-locale i18n (`web/src/components/story/KhataScreen.tsx`, `web/src/components/story/PassportScreen.tsx`, `web/messages/story/{en,ta,kn,hi}.ts`)**
   - Owner home (`KhataScreen.tsx`): add one small, isolated `"Your {month} pack"` link (`href="/pack"`, e.g. `"Your November pack"`) next to the Activity link so merges stay clean.
   - CA workspace (`PassportScreen.tsx`): show a `"Ready for your CA: {month} pack"` / `"Open {month} pack"` link (`href="/pack"`) once `signed` is true (after sign-off).
   - Add all new `pack` keys and link labels to `en.ts`, `ta.ts`, `kn.ts`, and `hi.ts` (English default; `NEEDS NATIVE REVIEW` on `ta`, `kn`, `hi`).
   - *Check:* `npm run lint` (`eslint` + `scripts/check-i18n.mjs`) and `npm run build` in `C:\dev\lg-pack\web`.

## Out of scope
- Any backend endpoint changes, audit chain generation changes, or `web/src/lib/story/types.ts` edits.
- GSTR-3B table categorization (`4A(5)` etc.) or tax-eligibility conclusions.
- Any 3D mascot poses on `/pack`.

## Risks / open questions
- **Worktree `node_modules`:** `C:\dev\lg-pack\web` is a fresh git worktree, so `npm ci` (or symlinking/installing existing packages without touching `package-lock.json`) is needed inside `C:\dev\lg-pack\web` before running `lint`/`build`.
- **Audit chain in live mode:** `GET /api/audit/verify?chain=period:<client_id>:<period>` derives `<client_id>` from `dc-<client>-...` `decisionId`s in `story.feed`/`story.proposals`; if no `dc-*` ID is present yet (e.g., mock mode or early date before checks), `/pack` degrades honestly without failing page load.
- **Note on `.agents/rules/ledgerguard.md`:** That path is not present in this repository (`AGENTS.md` is at the repo root); this plan follows `AGENTS.md` and the constraints in your request.
