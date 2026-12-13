# S3-dashboard plan

Lane: C · Issue: none (UI polish phase 2 — 15-item Owner Action-First & CA Evidence-First IA) · Author: Antigravity · Date: 2026-12-13

## Goal
Implement the **Action-First Owner Home** and **Evidence-First CA Exception Workspace** across `/khata`, `/needs`, `/ca`, `/ca/passport/[id]`, and `OwnerShell`, resolving all 15 interaction, data-integrity, and trust-boundary items while keeping every figure bound strictly to `web/src/lib/story/types.ts`.

Mockup references: `docs/design/dashboard/owner-action-390.png`, `docs/design/dashboard/owner-action-ta-390.png`, `docs/design/dashboard/ca-evidence-1440.png` (prototypes in `mockups/owner-action-en.html`, `mockups/owner-action-ta.html`, `mockups/ca-evidence.html`).

## Scenarios and requirements covered
- Storyboard scenes: 1 (month anchor & ₹9,000 missing), 3 (0457 preview & approval), 5 (14 Dec 2B + needs), 6 (CA #P5 & #A-045 determination + sign-off), 7 (14 Jan closure & feed)
- Scenarios / requirements: NS-04, NS-10, NS-12, NS-25, NS-26; RQ-11, RQ-16, RQ-22; K5, K7

## Contracts touched
None. Every figure, timeline event, cause tag, and summary count derives from `web/src/lib/story/types.ts` and `web/src/lib/api/story.ts` (`backend/tests/test_s2_contract.py` untouched).

No new npm dependencies (`web/package.json` provides `lucide-react`, `@base-ui/react`, `shadcn`, `class-variance-authority`, `tw-animate-css`, `next-intl`). Custom duotone icons are inline SVGs in `web/src/components/icons/vocab.tsx`.

## Exact `types.ts` mappings & data-integrity rules
- **Owner Hero Anchor & Matched vs Eligible clarity:**
  - `month.toPay` (`₹31,600`) -> `Estimated GST payable` (`estimate_ims`) or `GST payable` (`final_2b`), with `month.payBy` (`20 Dec`).
  - `month.creditConfirmed` (`₹59,000`) -> **`₹59,000 matched in GSTR-2B`** (never `"ITC matched"` or `"eligible"`), paired with one explanation line: *"Matching confirms GSTN record correspondence; credit treatment follows GST rules."*
  - `month.stuck` (`₹9,000`) -> `Missing from GSTR-2B`.
  - One `"How was this calculated? →"` link opening `FigureTraceSheet` (`taxCollected` `₹90,600` as `Output tax`, `creditConfirmed`, `stuck`, `toPay`, `toPayIfFixed` `₹22,600`).
- **Kaaval Operations Card (Owner) — Separated Explanation, History, and Message Preview:**
  - Explanation: `ChaseCase` (`amountAtStake`, `billId` `0457`, `supplierId` `Nandi Paint Distributors`) -> *"Missing from November GSTR-2B"*.
  - History (`"What I've done"`): mapped strictly from `chase.events` + `story.feed` (`8 Dec checked`, `9 Dec Kannada draft`).
  - Pre-approval message preview: `prop0457.draft.text` (Kannada) + translation (`means` key in `web/messages/story/`), primary CTA **`Review, edit & approve`** -> `/case/[id]/send`, plus `"No message sent yet · Nothing leaves without your approval"`.
  - Positive caught-up state: when pending owner proposals & open items are zero, render `"You're all caught up. Kaaval is monitoring your pending bills."` + `nextCheckDate(story)`.
  - Accurate 2B period wording: *"Filings before cut-off are considered for the 14 Dec GSTR-2B; later filings carry forward"* (never guarantees inclusion).
- **CA Financial vs Workflow Header & `₹3,600` vs `₹7,756.98` Reconciliation:**
  - Financial row: `Output tax`, `Matched in GSTR-2B`, `Estimated GST payable`, and **`Excluded: A-045 ₹7,756.98 · P5 ₹3,600`** (renders each server string side-by-side so neither case is hidden and zero browser arithmetic is performed).
  - Workflow row: counts derived from `caFlags`, `rateCases`, `cases`, `feed` (`2 awaiting CA · 1 supplier follow-up · 9 checks done`) + workspace section links (`Exceptions`, `Documents`, `Reconciliation`, `Audit trail`).
- **CA Evidence-First 4-Stage Panel:**
  - Queue items display real snapshot metadata (`Blocks sign-off`, `Due 20 Dec` from `month.payBy`, `Flagged 9 Dec · 5d` from `feed`, `UNVERIFIED` badge) + distinct identifiers (`P5 · sms-007` vs `A-045 · hosur-004` vs `0457`).
  - `01 Source evidence`: expandable original bill (`BillImage` + SHA-256 + fields) and IMS / GSTR-2B record (`TraceBreakdown` lines).
  - `02 Kaaval's assessment & rule provenance`: replaces `L1`/`EXCEPTION` jargon with `Extraction: Complete`, `Matching: Confirmed`, `Rule: Unverified`, `Auto tax decision: None`, plus inspectable statutory citation & verification status.
  - `03 Arithmetic`: `CGST ₹1,800` + `SGST ₹1,800` = `₹3,600`, plus `"Not blocked"` delta preview (`₹62,600 / ₹28,000`).
  - `04 CA determination`: explicit reconciliation vs determination vs non-filing boundary, required rationale for material exceptions (`caFlags` + `rateCases`), and stamped actor/timestamp (`Prakash`). Zero developer metadata (`types.ts`) in UI.
- **Close Stamp:** Remove `"11 minutes of your time"` (`close.ownerMinutes`) from `ClosedStamp.tsx` & `KhataScreen.tsx`; render `close.closedOn`, `close.caSignedOff`, and L2 approval counts.

## Steps (aligned to P0 roadmap)
1. **P0-1 — Visual tokens, typography, header fix, and unified Kaaval entry (`web/src/app/[locale]/layout.tsx`, `web/src/app/globals.css`, `web/src/components/icons/vocab.tsx`, `web/src/components/story/OwnerShell.tsx`, `web/src/components/story/MicButton.tsx`, `web/src/components/story/HeaderDate.tsx`)**
   - Load `Newsreader`, `Plus Jakarta Sans`, `JetBrains Mono` alongside Noto Indic fonts (`next/font/google`). Retire `.khata-paper` green background & horizontal rules.
   - Separate Owner warm ivory (`#F7F4EE`) from CA slate-white (`#F8FAFC`); fix 390px header truncation (`Sri Murugan Stores, Hosur` cleanly readable, explicit language pill label).
   - Remove the `-mt-7` overlapping voice FAB; keep clean 4-tab mobile bottom nav (`Home`, `Needs`, `Khata`, `Activity`) + single unified **Talk to Kaaval** bar (voice + ask).
   - *Check:* `npm.cmd --prefix web run lint` and `npm.cmd --prefix web run build`; verify zero text overlap on `/needs` and `/activity` at `390×844`.

2. **P0-1 & P0-2 — Owner Action-First Home, Kaaval Timeline, Message Preview, and Caught-Up State (`web/src/components/story/KhataScreen.tsx`, `web/src/components/story/AgentParts.tsx`, `web/src/components/story/NeedsScreen.tsx`, `web/src/components/story/ClosedStamp.tsx`, `web/src/components/story/FigureTraceSheet.tsx`)**
   - Lead Home with `Estimated GST payable ₹31,600` (`Matched in GSTR-2B ₹59,000`, `Missing ₹9,000`, single `"How was this calculated? →"` link).
   - Build the separated Kaaval card (`Explanation` -> `"What I've done"` -> `Kannada draft + owner translation` -> `Review, edit & approve` CTA) + compact `3 November bills` summary (`View all →`).
   - Add positive all-caught-up empty state and remove `"11 minutes"` from `ClosedStamp.tsx` / `KhataScreen.tsx`. Add cause tags on `/needs` `ProposalCard`.
   - *Check:* `npm.cmd --prefix web run lint`, `npm.cmd --prefix web run build`; verify Tamil `390×844` fits above fold without truncation.

3. **P0-3 — CA Evidence-First Exception Review & Data Reconciliation (`web/src/components/story/PassportScreen.tsx`)**
   - Split CA top strip into Financial (`Excluded: A-045 ₹7,756.98 · P5 ₹3,600`) and Workflow (`2 awaiting CA · 1 supplier follow-up · 9 checks done`) + workspace tabs (`Exceptions`, `Documents`, `Reconciliation`, `Audit trail`).
   - Show real deadline/age badges in queue (`Blocks sign-off`, `Due 20 Dec`, `Flagged 9 Dec`), make `01 Source evidence` expandable (`BillImage`, SHA-256, IMS/2B match), replace `L1`/`EXCEPTION` jargon with `Kaaval's assessment` badges, enforce rationale on `CA determination`, and remove dev metadata.
   - *Check:* `npm.cmd --prefix web run lint`, `npm.cmd --prefix web run build`; verify P5 (`₹62,600 / ₹28,000`), A-045 closure, and Sign-off at `1440×900`.

4. **i18n & Docs (`web/messages/story/{en,ta,kn,hi}.ts`, `README.md`)**
   - Update all terminology across `en`, `ta`, `kn`, `hi` (`Estimated GST payable`, `Output tax`, `Matched in GSTR-2B`, `Missing from GSTR-2B`, `Amount under CA review`, `How was this calculated?`, caught-up state, review-status badges, non-guarantee 2B wording), marking new non-English strings `NEEDS NATIVE REVIEW`.
   - Document QRMP quarterly support under Next Steps in `README.md`.
   - *Check:* `npm.cmd --prefix web run lint` (`check-i18n.mjs`) and `npm.cmd --prefix web run build`.

## Out of scope
- Redesigning `ChaseScreen.tsx` or `SupplierPageClient.tsx` layouts.
- Backend API / `web/src/lib/story/types.ts` changes, QRMP cadence logic, or Sarvam STT/TTS integration.

## Risks / open questions
- **Kannada script in `layout.tsx`:** `Noto Sans Kannada` is already loaded in `layout.tsx`, so inline Kannada previews inside Tamil/English Owner Home render crisply without mixing English mid-flow.
- **Required CA rationale on P5:** Backend `ca_decided` accepts `note: str`; enforcing non-empty rationale on the client matches `rate_mismatch` UX while preserving API compatibility.
