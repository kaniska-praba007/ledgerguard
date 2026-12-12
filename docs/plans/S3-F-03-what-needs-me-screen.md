# S3-F-03: "What needs me" screen

Lane: C · Issue: #85 · Author: Antigravity · Date: 2026-12-12

## Goal
Add the `/needs` route and a `"What needs me"` block on `/khata` that list pending proposals and open questions (`confirm_reading`, `confirm_match`, `send_chase`, `ims_action`, `remember_rule`, etc.) whose `approverRoles` include the signed-in person's role, sorted most urgent first, with one primary action and `"Why?"` per item and an empty state showing the next check date from `snapshot.plan`.

## Scenarios and requirements covered
- Storyboard scenes: 3 (the chase), 5 (the two questions: `confirm_match` for S-212 / T-212 and `confirm_reading` for tiles)
- Scenarios / requirements: NS-04, NS-10, NS-12, NS-25, NS-26, NS-27; RQ-11, RQ-16, RQ-22, RQ-23; K5, K6, K7

## Contracts touched
None. `Proposal`, `ProposalKind` (`confirm_reading`, `confirm_match`, `send_chase`, `ims_action`, `remember_rule`, `close_case`, `upload_needed`), `PlanItem`, and `DecisionView` already exist in `web/src/lib/story/types.ts` and `backend/app/api/models/story.py`. Any client-only helpers stay in `web/src/lib/story/` or `web/src/lib/api/story.ts`.

No new dependencies are needed.

## Steps
1. **Selector & sorting helpers (`web/src/lib/story/repo.ts`)**
   - Add `needsForRole(story: StorySnapshot, role: Role | undefined): Proposal[]` that filters `(story.proposals ?? [])` to `p.status === "pending"` and `(!role || p.approverRoles.includes(role))`, sorted most urgent first (open questions & chases first, then by `p.at` ascending).
   - Add `nextCheckDate(story: StorySnapshot): IsoDate | undefined` returning the earliest `dueOn` from `story.plan` where `status !== "done" && status !== "skipped"` (or `dueOn >= story.asOf`).
   - *Check:* `npm.cmd --prefix web run build` (TypeScript strict check).

2. **Proposal & "Why?" rendering (`web/src/components/story/AgentParts.tsx`, `web/src/components/story/agentText.ts`, `web/src/lib/api/story.ts`)**
   - Add `fetchDecision(decisionId, personId)` in `web/src/lib/api/story.ts` calling `GET /api/decisions/{decisionId}` with `X-Person-Id`.
   - Update `WhyStep` in `AgentParts.tsx` so in live mode it lazily fetches `fetchDecision(decisionId, effectivePersonId)` when opened (using `StoryLoading` / `StoryStatusBanner` from `StoryStates.tsx` and falling back to `fallbackWhy` if provided), while keeping mock `decisionById` working in mock mode.
   - Extend `ProposalCard` and `useAgentText` to support `confirm_match` (two answer buttons, e.g. `yes` / `no` or `q.options`) alongside `confirm_reading`, `send_chase`, `ims_action`, and `remember_rule`, with one primary button and `"Why?"` per item.
   - Until F-04 wires `act()`, keep `send_chase` linking to `caseHref.send(...)` and disable direct-write buttons in live mode (`!canWrite`) with a short `"coming soon"` note in the person's language; mock mode continues calling `act()`.
   - *Check:* `npm.cmd --prefix web run lint` and `npm.cmd --prefix web run build`.

3. **`NeedsScreen`, `/needs` route, `/khata` block, and i18n (`web/src/components/story/NeedsScreen.tsx`, `web/src/app/[locale]/(owner)/needs/page.tsx`, `web/src/components/story/KhataScreen.tsx`, `web/src/components/story/OwnerShell.tsx`, `web/messages/story/{en,ta,kn,hi}.ts`)**
   - Create `NeedsScreen` rendering the urgency-ordered list of `ProposalCard`s, or `StoryEmpty` (`"Nothing needs you"` + next check date from `nextCheckDate(story)` when present).
   - Create `web/src/app/[locale]/(owner)/needs/page.tsx` rendering `<NeedsScreen />`.
   - Add a `"What needs me"` block on `KhataScreen` (showing pending items for `me?.role` with a link to `/needs`, or the empty state) and add `/needs` to `OwnerShell` navigation.
   - Add all new i18n keys to `en.ts`, `ta.ts`, `kn.ts`, and `hi.ts` (marking new `ta`/`kn`/`hi` strings `NEEDS NATIVE REVIEW`).
   - *Check:* `npm.cmd --prefix web run lint` (includes `check-i18n.mjs`) and `npm.cmd --prefix web run build`.

4. **Verification on Vercel preview**
   - Verify `/needs` and `/khata` on the PR's Vercel preview against the live Render API at 390px (phone) and 1440px (desktop) for storyboard scenes 3 (9 Dec chase) and 5 (14 Dec two questions).
   - Confirm mock mode (`NEXT_PUBLIC_USE_MOCK=true`) still works unchanged.

## Out of scope
- Wiring `act()` to `POST /api/businesses/{id}/actions` so approving/answering mutates the live backend (F-04).
- Demo date stepper & reset (F-17).
- Full "What Kaaval did" feed/plan/rules screen (F-06).

## Risks / open questions
- **Live writes before F-04:** Items only leave the list when the API's new snapshot says they are decided; since `act()` is disabled in live mode until F-04, direct-answer buttons on `/needs` will be disabled with a `"coming soon"` note in live mode and verified end-to-end once F-04 lands.
- **Urgency ordering:** `Proposal` does not have an explicit numeric priority field; ordering by kind (`confirm_reading` / `confirm_match` / `send_chase` / `ims_action` / `remember_rule` / `close_case` / `upload_needed`) then `at` ascending surfaces immediate decisions first.
