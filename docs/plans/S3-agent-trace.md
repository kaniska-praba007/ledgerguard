# S3-agent-trace plan

Lane: C · Issue: post-freeze S3 · Author: agent · Date: 2026-12-14

## Goal
Build a read-only expandable vertical Agent Trace view ("How Kaaval handled this bill") with a recorded-run Replay mode, opened on demand from owner case pages and Activity items, supporting both live backend data and Prototype mock mode with zero backend, contract, or `types.ts` changes.

## Scenarios and requirements covered
- Inspectability of every agent step and exception passport (`K5` Decision Card, `K7` verifier, audit chain)
- Honours `AGENTS.md`: no invented statistics or confidence, `sample` loader 1.0 confidences suppressed, `L2`/`L3` labels explicit, UNVERIFIED packs marked, no ITC eligibility claims
- Story Mode Chapter 4 link to the `case-0457` trace (`/case/case-0457?trace=1`)

## Contracts touched
None. Reuses existing backend endpoints and generated types (`src/lib/api-types.ts`) plus `src/lib/story/types.ts` and `src/lib/api/story.ts` without modifying `schemas/`, backend API models, backend routes, `web/src/lib/story/types.ts`, or `web/src/lib/api-types.ts`.

## Data Sources & Field Mapping

### Live / Sample-Backend Mode
Fetched **only when the trace view is opened** (short per-session cache; `429` handled via `StoryStatusBanner` with `Retry-After`; `404` on `/documents/{id}/results` for sample bills handled quietly):
1. **Already in `useStory()` snapshot:** `Bill` (`sha256`, `invoiceNumber`, `invoiceDate`, `total`, `tax`), `UploadRecord` (`at`, `by`, `fileName`, `sha256`), `Case` (`kind`, `amountAtStake`, `printedTax`, `ruleTax`, `rulePack`, `events`), `FeedItem` (`id`, `at`, `time`, `kind`, `actor`, `summary`, `decisionId`, `caseId`, `evidenceRefs`, `level`, `params`), and `Proposal` (`why`, `decisionId`, `decided`, `draft`).
2. **Resolved on open:**
   - `GET /documents?client_id=...` → match bill's `DocumentOut` by `doc-<id>` or matching `sha256` (`channel`, `uploaded_at`, `sha256`).
   - `GET /documents/{id}/results?client_id=...` → only used when document exists and `channel !== "sample"`; on `404` (expected for `sample` bills), omit silently.
   - `GET /api/decisions/{decision_id}` (`DecisionView`) → `agent`, `autonomyLevel`, `inputs`, `ruleRef`, `approval`, `explanation` (`aiWritten`), `model` (`name`, `promptId`, `promptVersion`, `runtime`, `fallback`), `summary`, `amount`.
   - `GET /decision-cards/{decision_id}?client_id=...` or person header (`DecisionCardOut` in `api-types.ts`) → `ts`, `autonomy_level`, `inputs.rule_pack_versions`, `rationale`, `verifier` (`schema_ok`, `citations_valid`, `action_in_allowed_set`, `linter_ok`, `arithmetic_recomputed`), `model` (`name`, `prompt_version`, `runtime`, `fallback`, `prompt_sha256`), `hash`, `prev_hash`.
   - `GET /api/audit/verify?chain=...` (`doc:{docId}` or `passport:{ref}`/`case` chain when known) → `ok`, `events` (`"Chain verified ✓ (N events)"`), never inventing missing chains or hashes.

### Prototype (Mock) Mode
Reads only from `useStory()` (`Bill`, `UploadRecord`, `Case`, `FeedItem`, `Proposal`, `DECISIONS[decisionId]`). Clearly renders a shorter trace labelled **"Replay of the recorded run"**, omitting backend-only fields (`model`, `runtime`, `/results` per-field confidence, granular verifier booleans, `hash`, `/audit/verify`).

### Rules Enforced Per Step
1. **Received / File:** Channel (when `DocumentOut.channel` exists), uploader & date (`UploadRecord.by`, `UploadRecord.at`, or `DocumentOut.uploaded_at`), shortened `sha256` (with full hash in title/detail). Omitted if not present.
2. **Reader & Classifier:**
   - If `DocumentOut.channel === "sample"` (or sample bill with `404` on `/results`): show *"Sample bill, loaded directly (not read by the model)"* with **no** confidence shown.
   - If uploaded bill (`channel !== "sample"`) and `/results` succeeds: show `doc_type`, per-field confidence, and `uncertain` flags from `ResultsOut.fields`.
3. **Rules & Reconciliation:**
   - From `ResultsOut.rule_results` (uploaded bills) and `DecisionCardOut.inputs.rule_pack_versions` / `RateCase.rulePack` / `FeedItem` / `Case`: list rules with pack id, version, and status (`VERIFIED` / `UNVERIFIED`).
   - For `case-0457`: state *"Not in GSTR-2B"* from case facts/rule ref; never display or invent a 2B match tier.
   - Exception type and monetary impact (`amountAtStake`, `printedTax` vs `ruleTax`) formatted with existing `rupees()`.
4. **Agent Decision & Autonomy:**
   - Show fixed plain-English meaning per level:
     - `L0`: *"Recorded only"*
     - `L1`: *"Done, can undo"*
     - `L2`: *"Needs a person's OK"*
     - `L3`: *"Never automatic"*
   - Reason shown **only** from `Proposal.why` or `DecisionCardOut.rationale.claims[]` if present.
   - Model vs code: if `prompt_id` matches `p-*-note-*`, `"none"`, or no model name exists → *"Code only"*; otherwise show `model.name` + runtime (`Local` / `Lyzr`) + *"fallback used"* badge when `fallback === true`.
5. **Draft & Verifier Check:**
   - Use `DecisionCardOut.verifier` booleans where available:
     - `arithmetic_recomputed` → *"Numbers checked by code"*
     - `schema_ok` → *"Format matches Decision Card rules"*
     - `citations_valid` → *"All claims linked to evidence"*
     - `action_in_allowed_set` → *"Action allowed for this role"*
     - `linter_ok` → *"No banned wording"*
   - In Prototype or if raw card is absent, show only `DecisionView.verifier` (`passed` / `rejected`). Include `aiWritten.facts` / template id when present.
6. **Human Sign-off & Audit Chain:**
   - Approver name + date/time from `DecisionView.approval` / `Proposal.decided` / `CaseEvent` / `RateCase.passportClosed`.
   - Shortened `DecisionCardOut.hash` (plus `prev_hash` when present) and `/api/audit/verify` result (`"Chain verified ✓ (N events)"` or failure reason), omitted cleanly if unavailable.

## Steps
1. **Read & fetch helpers (`web/src/lib/api/story.ts` + `web/src/lib/story/trace.ts`):**
   - Add typed fetch helpers for `/decision-cards/{decisionId}` (using `components["schemas"]["DecisionCardOut"]` from `api-types.ts`) and reuse `getDocument` / `listDocuments` / `getResults` / `fetchDecision` / `fetchAuditVerify`.
   - Build a pure `buildAgentTrace(...)` synthesizer + `resolveCaseDecisions(...)` mapper (linking `Case`, `Bill`, `FeedItem[]`, `Proposal[]` for both `case-0457`, `A-045` / `rate-hosur-004`, `ims-tiles`, and individual Activity items) plus unit test `web/tests/agent-trace.test.mjs` covering:
     - Sample `case-0457` & `rate-hosur-004` never showing confidence `1.0` and suppressing 404 `/results`
     - Uploaded bill showing `doc_type`, field confidence & `uncertain`
     - `p-matcher-note-01` → *"Code only"* vs LLM model + runtime + fallback
     - Granular verifier booleans (`arithmetic_recomputed` → *"Numbers checked by code"*)
     - Prototype mode minimal card output without invented fields.
2. **Trace UI & Replay (`web/src/components/story/AgentTraceSheet.tsx`):**
   - Render vertical expandable step list inside `KaavalSheet` (responsive `390px` & `1440px`, accessible `<button aria-expanded>` steps, reduced-motion safe).
   - Add `"Replay"` / `"Replay again"` button that steps through recorded items one by one (~700ms interval, skip/show-all option, respects `prefers-reduced-motion`), always badged *"Replay of the recorded run"*.
   - Loading spinner & `StoryStatusBanner` (with Retry) on API error / `429 Retry-After`.
3. **Entry points & URL support:**
   - Activity items (`web/src/components/story/AgentParts.tsx` `FeedRow`): add *"See how Kaaval handled this"* trigger alongside `WhyStep` when `item.decisionId` or `item.caseId` is present.
   - Case pages (`ChaseScreen.tsx`, `CaptureScreen.tsx`, `UnknownScreen.tsx`, `ClosedScreen.tsx`): add *"See how Kaaval handled this"* button (`data-tour="agent-trace"`) opening `AgentTraceSheet` for that case, and auto-open when `?trace=1` is present on `/case/[caseId]` (so Story Mode Chapter 4 links directly to `/case/case-0457?trace=1`).
4. **4-language copy (`web/messages/story/en.ts`, `ta.ts`, `kn.ts`, `hi.ts`):**
   - Add `story.trace` (`trace` section) keys in `en.ts` and translations with `// NEEDS NATIVE REVIEW` markers in `ta.ts`, `kn.ts`, `hi.ts` so `check-i18n.mjs` passes.
5. **Verification:**
   - `node --test web/tests/*.test.mjs`, `npm run lint`, `npm run build` in `web/`, `pytest tests/test_s2_contract.py` in `backend/`, and responsive browser check (`390px` & `1440px`) on both Prototype mode and live sample `0457` & `A-045` plus Replay walkthrough.

## Out of scope
- Any changes to `backend/`, `schemas/`, `web/src/lib/story/types.ts`, or `web/src/lib/api-types.ts`.
- Adding classifier confidence or GSTR-2B `match_tier` to backend responses (omitted cleanly where unexposed).
- Invoking live LLMs during trace or Replay.

## Risks / open questions
- `GET /decision-cards/{decision_id}` enforces `sample_person` on the card's `client_id` and returns `DecisionCardOut` without `/api` prefix (unlike `/api/decisions/{id}`); we should verify `storyFetchJson("/decision-cards/...", personId)` works identically against the deployed API and handle 401/404 gracefully if a step has no card row (e.g., feed items without `decisionId`).
- `/documents/{id}/results` uses `client_id` query param (`getResults` in `src/lib/api/documents.ts`); when switching sample businesses dynamically, ensure we pass the current `story.business.id` / numeric `client_id` cleanly (or omit `/results` if only slug is known and not mapped in `listDocuments`).
