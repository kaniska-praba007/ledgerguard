# S3-F-06: "What Kaaval did" on the live API: plan, feed, proposals, learned rules, Undo, Why

Lane: C · Issue: #88 · Author: Antigravity · Date: 2026-12-12

## Goal
Wire `/activity` ("What Kaaval did") and its desktop side panel (`ActivityPanel`) to render `plan`, `feed`, `proposals`, and `learnedRules` from the live `StorySnapshot` in the person's language using `kind` + `params`, wire `"Why did you do this?"` (`WhyStep`) to show `explanation`, `amount`, `message`, and model vs. standard wording from `GET /api/decisions/{id}`, and support `Undo` (`step_undone`) on L0–L1 steps while showing L2 approvals and any refusal reasons.

## Scenarios and requirements covered
- Storyboard scenes: 7 ("It learned": S-231 matched by itself on 14 Jan as `"Done by me"`, with `Undo` and `"Why?"`; if bill 0457 is verified on 14 Jan, case shows `"credit is back"`)
- Scenarios / requirements: NS-04, NS-10, NS-12, NS-25, NS-26, NS-27; RQ-11, RQ-16, RQ-22, RQ-23; K5, K6, K7

## Contracts touched
None. `PlanItem`, `FeedItem`, `Proposal`, `LearnedRule`, `LineParams`, `DecisionView`, `DecisionModel`, `Explanation`, and `StepUndone` already exist in `web/src/lib/story/types.ts` and `backend/app/api/models/story.py`, and `fetchDecision` (`GET /api/decisions/{id}`) already exists in `web/src/lib/api/story.ts`.

No new dependencies are needed.

## Steps
1. **Live `agentText.ts` & `params`-driven copy (`web/src/components/story/agentText.ts`, `web/messages/story/{en,ta,kn,hi}.ts`)**
   - Update `feedLine`, `proposalTitle`, `proposalWhy`, and `ruleTitle` to read `params` (`billId`, `supplierId`, `amount`, `count`, `date`, `round`, `action`, `answer`) in addition to `evidenceRefs`, guarding missing records (`suppliers.find(...)` instead of throwing) so live snapshot items never crash.
   - Support numbering learned rules (`effect === "normalise_invoice_no"`, e.g. S-212 / S-231) in `ruleTitle`, `proposalWhy` (`whyRuleMatch`), and `rule_applied` (`lines.appliedNumbering`: `"Matched bill {billNo} by itself using your numbering rule"`), alongside `route_to_ca` rules.
   - Add person-language lines for all `person_acted` actions emitted by `backend/app/passports/snapshot.py` (`proposal_approved`, `call_chosen`, `rule_accepted`, `rule_declined`, `unknown_decision_undone`, `capture_corrected` for `use` / `return_record:*` / `supplier_gstin`) so no English fallback leaks mid-flow.
   - Add all new i18n keys to `en.ts`, `ta.ts`, `kn.ts`, and `hi.ts` (marking new `ta`/`kn`/`hi` strings `NEEDS NATIVE REVIEW`).
   - *Check:* `npm.cmd --prefix web run lint` (includes `scripts/check-i18n.mjs`) and `npm.cmd --prefix web run build`.

2. **Full `DecisionView` in `WhyStep`, L0–L1 `Undo`, and `PlanList`/`RuleList` (`web/src/components/story/AgentParts.tsx`)**
   - Enhance `WhyStep` (`GET /api/decisions/{id}`):
     - Display `d.explanation?.text` with its `"AI-written"` vs `"Standard wording"` badge (`d.explanation?.aiWritten?.fallback ?? d.explanation?.fallback ?? d.model?.fallback`) and `d.explanation?.aiWritten?.facts` if present.
     - Display `d.amount` (formatted with `rupees(d.amount)`) when present.
     - Display `d.message` (text, `factLine`, and `AiWrittenBlock`) when present.
     - Show `approval ?? d.approval` for L2 steps, and model/prompt details (`d.model.name`, `d.model.promptId`, `d.model.promptVersion`) behind `<details>` alongside `d.ruleRef`.
   - Update `FeedRow`:
     - Show `Undo` (`step_undone`) on L0–L1 agent steps (`item.actor.type !== "person" && (item.level === "L0" || item.level === "L1") && !item.undone`), disabled while `acting` is true. (Server 403/409 refusal reasons surface via `MockGate`'s `actionError` banner in the person's language and change nothing.)
     - Keep L2 steps showing whose OK (`approval`) and never showing `Undo`.
   - Update `PlanList` to handle `waiting_data` / `skipped` statuses cleanly and `RuleList` to display `rule.title` safely for any learned rule kind plus `awaiting_ca` status.
   - *Check:* `npm.cmd --prefix web run lint` and `npm.cmd --prefix web run build`.

3. **`ActivityScreen` & `ActivityPanel` role-aware proposals and live polish (`web/src/components/story/ActivityScreen.tsx`)**
   - Use `needsForRole(story, me?.role)` when `me` is known (falling back to `pendingProposals(story)` only in mock before sign-in) so `/activity` and `ActivityPanel` match `/needs` and show urgency-ordered pending proposals for the signed-in role.
   - Ensure `approvalFinder(story)` matches both `proposal.decisionId` and case-level `chase_opened` / `rechase_opened` stamps when `proposal` wasn't matched by `decisionId`.
   - Ensure empty states on `ActivityScreen` (e.g., empty plan/feed before the 8th) use `StoryEmpty` cleanly.
   - *Check:* `npm.cmd --prefix web run lint` and `npm.cmd --prefix web run build`.

4. **Verification on Vercel preview**
   - Verify `/activity` and `/khata` on the PR's Vercel preview against the live Render API at 390px (phone) and 1440px (desktop):
     - Confirm `plan`, `feed`, `proposals`, and `learnedRules` render from the live snapshot in Tamil and English with no English mid-flow.
     - Open `"Why did you do this?"` on feed steps and confirm `GET /api/decisions/{id}` renders explanation, amount, message (where applicable), and `"AI-written"` / `"Standard wording"`.
     - Play Scene 7 (on 14 Jan after Scene 5 learning): confirm S-231 appears as `"Done by me"` (`rule_applied`), test `Undo` (`step_undone`) and `"Why?"`, test refusal on an un-undoable L0–L1 step (shows reason, changes nothing), and confirm mock mode still works unchanged.

## Out of scope
- Demo date stepper & `POST .../demo/reset` UI (F-17 — needed to step dates to 14 Jan in-app unless `?demo=1&d=2027-01-14` or backend date is already stepped).
- CA workspace (`F-10`) and Bookkeeper desk (`F-09`).
- Removing `MockGate` (`F-18`).

## Risks / open questions
- **Stepping to 14 Jan before F-17:** Until F-17 lands, testing Scene 7 on 14 Jan on the Vercel preview can use `?demo=1&d=2027-01-14` (since `StoryProvider` reads `as_of` from the demo-date state!).
- **`Undo` on L0 vs L1:** Showing `Undo` on all L0–L1 non-undone agent steps matches the acceptance criterion (`"Undo appears only on L0-L1 steps and shows the reason if refused"`), and the backend (`_step_undone` in `actions.py`) enforces which specific steps can actually be undone (returning `409` with a reason otherwise).
