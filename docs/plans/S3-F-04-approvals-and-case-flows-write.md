# S3-F-04: Approvals and case flows write to the API

Lane: C · Issue: #86 · Author: Antigravity · Date: 2026-12-12

## Goal
Wire `act()` in `web/src/lib/story/repo.ts` to `POST /api/businesses/{businessId}/actions?as_of=` so owner approvals, case flows (chase, unknown record, rate mismatch, A-117 `gstin-hosur-007`), supplier links, and learning rules write to the live API with recorded user and time, while showing live `Proposal.draft` (with `AiWritten` markers and facts), `supplier_said` evidence, and `403`/`409` refusals without touching mock mode.

## Scenarios and requirements covered
- Storyboard scenes: 3 (approve 0457 chase, opens WhatsApp), 4 (supplier says added, case stays open), 5 (14 Dec `confirm_match` on `sms-008` and `confirm_reading` on `sms-007`, accept/decline rule, `step_undone` undo)
- Scenarios / requirements: NS-04, NS-10, NS-12, NS-25, NS-26, NS-27; RQ-11, RQ-16, RQ-22, RQ-23; K5, K6, K7

## Contracts touched
None on the backend. We only align `CaseEventKind` in `web/src/lib/story/types.ts` with the existing backend `CaseEventKind` union in `backend/app/api/models/story.py` (`"drafted" | "supplier_said" | "closed"`, which is not in `test_s2_contract.py`'s `UNIONS` list), and place client-only `ActionResult` / `Recorded` types in `web/src/lib/api/story.ts`.

No new dependencies are needed.

## Steps
1. **Live `act()` & `POST .../actions` + `GET .../supplier-link` (`web/src/lib/api/story.ts`, `web/src/components/story/StoryProvider.tsx`, `web/src/lib/story/repo.ts`, `web/src/lib/story/types.ts`)**
   - Add `Recorded` and `ActionResult` types and `postAction(businessId, personId, action, asOf?)` calling `POST /api/businesses/{businessId}/actions?as_of=` with `X-Person-Id`.
   - Add `fetchSupplierLink(caseId, personId, round?)` calling `GET /api/cases/{caseId}/supplier-link?round=`.
   - Update `StoryProvider` and `useStory()` so `act(action)` is `async` (`Promise<void>`), sends the action in live mode, replaces `story` with `result.snapshot`, and captures `403`/`409`/`429`/`410`/5xx errors in `actionError` (surfaced via `StoryStatusBanner` with `clearActionError`) without mutating `story`. Keep mock mode `applyAction` working unchanged.
   - Update `messageStatus` / snapshot-derived helpers (`liveMessageStatus`, `liveCaptureSaved`, `liveCallChosen`, `findSendProposal`) to read live `Proposal`, `CaseEvent`, and `FeedItem` state from `story` instead of mock `StoryState`.
   - Add `"drafted" | "supplier_said" | "closed"` to `CaseEventKind` in `web/src/lib/story/types.ts` so `ChaseCase.events` types `supplier_said` cleanly.
   - *Check:* `npm.cmd --prefix web run build` and `uv run --directory backend python -m pytest tests/test_s2_contract.py`.

2. **Proposal & Send flow with `Proposal.draft`, `AiWritten`, supplier link, and A-117 (`web/src/components/story/AgentParts.tsx`, `web/src/components/story/SendScreen.tsx`, `web/src/components/story/SentCheck.tsx`, `web/src/components/story/CaseScreen.tsx`)**
   - Enable `ProposalCard` write buttons in live mode (`canWrite = true`) and handle `act()` errors inline via `StoryStatusBanner`.
   - On `ProposalCard` for `send_chase`, support proposals without `caseId` (A-117 `gstin-${params.billId}`), call `act({ type: "proposal_approved", proposalId: p.id })` on Approve, and navigate to `caseHref.send(caseRef, round)` on success.
   - Update `SendScreen`:
     - Resolve the matching `send_chase` proposal by `caseId` or `gstin-${params.billId}` (`gstin-hosur-007`), and fall back to `billById` + `supplierById` when `caseById` is absent (`gstin-*`).
     - In live mode, display `proposal.draft` (`text`, `factLine`, `aiWritten` badge `"AI-written"` or `"Standard wording"` + `facts` list) alongside the owner-language meaning line (`gloss`).
     - Fetch `fetchSupplierLink(foundCaseId, effectivePersonId, round)` for `supplier_chase` cases so the `wa.me` text includes the supplier link (`${window.location.origin}${link.path}` unless already present), opening WhatsApp only on the owner's tap (`message_opened`).
     - Show `"Approved by {name}, {date}, {time}"` from `proposal.decided` / `chase_opened` once approved, and show `SentCheck` (`message_sent` -> `"Sent"`).
   - Update `CaseScreen` so `/case/gstin-hosur-007` opens `SendScreen` directly instead of `CaseNotFound`.
   - *Check:* `npm.cmd --prefix web run lint` and `npm.cmd --prefix web run build`.

3. **Case screens, Scene 4 `supplier_said`, `verifiedOn` closure, and Scene 5 actions (`web/src/components/story/ChaseScreen.tsx`, `web/src/components/story/ChaseTimeline.tsx`, `web/src/components/story/UnknownScreen.tsx`, `web/src/components/story/CaptureScreen.tsx`, `web/src/components/story/KhataScreen.tsx`, `web/src/components/story/ClosedScreen.tsx`, `web/src/components/story/MockGate.tsx`, `web/messages/story/{en,ta,kn,hi}.ts`)**
   - Render `actionError` in `MockGate` (or shell) using `StoryStatusBanner` so any `403`/`409`/`429`/`410` from `act()` displays the reason in the person's language and changes nothing.
   - On `ChaseScreen` / `ChaseTimeline` / `KhataScreen` / `ClosedScreen`:
     - Show closed state **only** when `chase.verifiedOn` is set.
     - Detect `supplier_said` events on `chase.events` and show `"Supplier says added"` (with `"Simulated"` mark) while keeping the case open.
     - Read live `call_chosen`, `message_opened`, `message_sent` from `story` (`events` / `proposals` / `feed`), and wire `call_chosen` button to `act()`.
   - On `UnknownScreen` (`unknown_decided`, `unknown_decision_undone`) and `CaptureScreen` (`capture_confirmed` for `rate_mismatch`, reading live `capture_confirmed` from `story.feed`), wire buttons to async `act()` with pending/disabled state while submitting.
   - Update `AgentParts.tsx` (`confirm_match` options `"same"` / `"different"`, `confirm_reading` `"for_sale"` / `"shop_floor"`, `rule_accepted` / `rule_declined`, `step_undone`) and `agentText.ts` to support live `params` and `rule_applied` undo.
   - Add all new i18n keys (`approvedBy`, `supplierSaidAdded`, `aiWritten`, `standardWording`, `factsLabel`, `matchSame`/`matchDifferent`, etc.) to `en.ts`, `ta.ts`, `kn.ts`, and `hi.ts` (marking new `ta`/`kn`/`hi` strings `NEEDS NATIVE REVIEW`).
   - *Check:* `npm.cmd --prefix web run lint` (includes `check-i18n.mjs`) and `npm.cmd --prefix web run build`.

4. **Verification on Vercel preview**
   - Deploy/open the PR's Vercel preview against the live Render API (`NEXT_PUBLIC_USE_MOCK=false`) at 390px and 1440px:
     - **Scene 3 (9 Dec):** Approve the 0457 chase; confirm it leaves `/needs`, shows `"Approved by Ramesh"` with the time, opens WhatsApp on tap (`message_opened`) with the supplier link, and `"Sent? Yes"` records `message_sent`.
     - **Scene 4:** Submit supplier reply `"Added it"` on `/s/<token>` (or API); confirm Ramesh's case shows `"supplier says added"` and stays open.
     - **Scene 5 (14 Dec):** Answer `confirm_match` (T-212 / S-212) and `confirm_reading` on `sms-007` (shop floor -> held for CA's decision), accept/decline the offered rule, and test `step_undone` on `rule_applied` on 14 Jan.
     - Confirm `403`/`409` displays the reason and changes nothing, and mock mode still works unchanged.

## Out of scope
- Demo date stepper & `POST .../demo/reset` UI (F-17).
- Full "What Kaaval did" feed/plan/learned-rules live polish (F-06).
- CA workspace (`ca_decided`, `case_closed`, `signed_off`) and Bookkeeper desk (`portal_action_recorded`, `/imports`) live screens (F-09, F-10).
- Standalone supplier page `/s/[token]` (F-08).

## Risks / open questions
- **A-117 (`gstin-hosur-007`) timing:** In the backend, the A-117 `send_chase` proposal only appears after the bookkeeper answers `confirm_reading` on `hosur-007` with `printed_wrong`. Until that tap exists on the live backend, `/case/gstin-hosur-007/send` can only be tested once that bookkeeper action has been recorded.
- **`Draft.lang` switching on `SendScreen`:** `Proposal.draft` from the backend carries a single `lang` and `text` (unlike mock `supplier-messages.ts` which had all 4 static languages). In live mode, `SendScreen` should default to `proposal.draft.lang` and display `proposal.draft.text` + `factLine`, while letting the owner edit the text locally before opening WhatsApp.
