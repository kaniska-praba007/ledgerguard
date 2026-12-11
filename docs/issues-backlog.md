# Issues backlog

The work left on LedgerGuard for **Person 1** and **Person 2**, in two parts: the **Prototype (15 Dec)**, which wires the finished backend into the web app for the 3-minute demo in [demo/storyboard.md](demo/storyboard.md), and **Later**. Screens are specified in [plans/S3-frontend-app.md](plans/S3-frontend-app.md).

Only the 10 prototype items are created as GitHub issues (milestone `Prototype`). Later items stay in this file until someone picks them up.

Each issue has two prompts to paste into any AI coding tool opened on this repository. The **planning prompt** writes a plan and waits. After you approve the plan, the **starting prompt** builds it and opens a PR.

Sizes: S is about half a day, M about a day, L about two days (ASSUMED estimates). In totals S = 1, M = 2, L = 4 points. Signed bill-image links are already merged (#76).

## Prototype (15 Dec)

Person 1: 5 issues, 12 points. Person 2: 5 issues, 8 points. The split follows the brief; F-01 and F-04 are the large ones.

### Day plan

| Day | Person 1 | Person 2 |
|---|---|---|
| Sat 12 | F-01 (merged by 14:00), then F-02 | F-08 first (needs no `X-Person-Id`, doesn't wait on F-01); then F-17 and F-13 after F-01; start F-10 |
| Sun 13 | F-03, F-04 | Finish F-10; then F-06 after F-04. **The whole storyboard walked on a Vercel preview by 21:00** |
| Mon 14 | F-18 live by 11:00; only fixes until 12:00 | Fixes |
| Repo owner | Fixes any contract gap the swap uncovers, the same day | |

If F-01 is late, F-08 and a local build of F-10 against the mock carry on; nothing else can start.

### Prototype issues

| ID | GitHub | Title | Owner | Size | Storyboard scenes | Depends on |
|---|---|---|---|---|---|---|
| F-01 | #80 | Swap foundation: the web reads the live snapshot | Person 1 | L | all web scenes (1, 3, 4, 5, 6, 7) | — |
| F-02 | #82 | Khata: the four numbers and their "Why?" from the API | Person 1 | M | 1 (the khata, ₹9,000 stuck), 6 (numbers change to ₹62,600 and ₹28,000), 5 (final-list wording) | F-01 |
| F-03 | #85 | "What needs me" screen | Person 1 | S | 3 (the chase), 5 (the two questions) | F-01 |
| F-04 | #86 | Approvals and case flows write to the API | Person 1 | L | 3 (approve, opens WhatsApp), 4 (supplier says added), 5 (answer both questions, accept the rule) | F-01 |
| F-18 | #89 | Finish the swap: preview sign-off, remove the mock gate, go live | Person 1 | S | all | F-02, F-03, F-04, F-06, F-08, F-10, F-13, F-17 |
| F-06 | #88 | "What Kaaval did" on the live API: plan, feed, proposals, learned rules, Undo, Why | Person 2 | M | 7 (it learned: Done by me, Undo, Why?) | F-01, F-04 |
| F-08 | #81 | Supplier page /s/[token] | Person 2 | M | 4 (the supplier page, Kannada) | — |
| F-10 | #87 | CA workspace: the tiles decision, the A-045 release and sign-off | Person 2 | M | 6 (the CA decides; A-045) | F-01 |
| F-13 | #84 | Connections: the Connect Telegram card | Person 2 | S | judge quick-start (link Telegram), scene 2 and 8 run on the linked bot | F-01 |
| F-17 | #83 | Demo date stepper and reset on the live API | Person 2 | S | 3, 5, 7 (9 Dec, 14 Dec, 14 Jan) | F-01 |

### Prototype: Person 1

### F-01: Swap foundation: the web reads the live snapshot

**Owner:** Person 1 · **Size:** L · **Milestone:** Prototype · **Depends on:** nothing  
**Storyboard scenes:** all web scenes (1, 3, 4, 5, 6, 7)  
**Labels:** `lane:C`, `enhancement` · **Plan file:** `docs/plans/S3-F-01-swap-foundation-the-web-reads.md`

**Why:** Every screen still reads fixtures. Nothing else can go live until the one read path and its loading and error states do.

**Acceptance criteria**
- [ ] With NEXT_PUBLIC_USE_MOCK=false, useStory() fetches GET /api/businesses/sri-murugan/snapshot?as_of= with the X-Person-Id header, and GET /api/me.
- [ ] Shared components exist for: loading (after 5 s says the server is waking), empty, error with Retry, 403/409 reason, 429 with Retry-After, 410 'demo was reset' with Reload.
- [ ] A kill-switch banner shows when GET /health/deep returns killSwitch true (fetched once per page load).
- [ ] The 'Sample data' mark shows when business.sample is true; the data-window notice shows outside dataWindow.
- [ ] Mock mode still works exactly as before.
- [ ] Checked on a Vercel preview on a phone against the live API.
- [ ] The storyboard scenes this serves (all web scenes (1, 3, 4, 5, 6, 7)) can be played on a Vercel preview.

<details><summary>Planning prompt</summary>

````text
You are working on LedgerGuard, in this repository. It turns a small business's bills into accountant-ready records and follows every GST discrepancy to human sign-off. It prepares and flags; it never files. The backend is FastAPI in backend/ (deployed on Render); the web app is Next.js in web/ (deployed on Vercel). The demo uses one synthetic business, id sri-murugan, with people ramesh (owner), lakshmi (bookkeeper) and prakash (CA), chosen by the X-Person-Id header.

Task F-01: Swap foundation: the web reads the live snapshot
Storyboard scenes: all web scenes (1, 3, 4, 5, 6, 7)
Why: Every screen still reads fixtures. Nothing else can go live until the one read path and its loading and error states do.
Done when:
- With NEXT_PUBLIC_USE_MOCK=false, useStory() fetches GET /api/businesses/sri-murugan/snapshot?as_of= with the X-Person-Id header, and GET /api/me.
- Shared components exist for: loading (after 5 s says the server is waking), empty, error with Retry, 403/409 reason, 429 with Retry-After, 410 'demo was reset' with Reload.
- A kill-switch banner shows when GET /health/deep returns killSwitch true (fetched once per page load).
- The 'Sample data' mark shows when business.sample is true; the data-window notice shows outside dataWindow.
- Mock mode still works exactly as before.
- Checked on a Vercel preview on a phone against the live API.
- The storyboard scenes this serves (all web scenes (1, 3, 4, 5, 6, 7)) can be played on a Vercel preview.

Read these first:
- AGENTS.md (its rules override anything else)
- docs/demo/storyboard.md (the 3-minute demo this work serves)
- docs/plans/S3-frontend-app.md (sections 1, 2, 4)
- web/src/lib/story/repo.ts
- web/src/lib/story/types.ts
- web/src/lib/env.ts
- web/src/components/story/MockGate.tsx
- docs/permissions.md

Then write a short plan to docs/plans/S3-F-01-swap-foundation-the-web-reads.md, using the headings in docs/plans/_TEMPLATE.md: goal, scenarios covered, contracts touched, steps (with the files and the test or check that proves each), out of scope, risks and open questions. Check the code before assuming an endpoint or field exists. Name any new dependency and why it is needed.

Do not write any code yet. Show me the plan and wait for my approval.
````

</details>

<details><summary>Starting prompt (after the plan is approved)</summary>

````text
You are working on LedgerGuard, in this repository. It turns a small business's bills into accountant-ready records and follows every GST discrepancy to human sign-off. It prepares and flags; it never files. The backend is FastAPI in backend/ (deployed on Render); the web app is Next.js in web/ (deployed on Vercel). The demo uses one synthetic business, id sri-murugan, with people ramesh (owner), lakshmi (bookkeeper) and prakash (CA), chosen by the X-Person-Id header.

The plan in docs/plans/S3-F-01-swap-foundation-the-web-reads.md is approved. Build it.

Task F-01: Swap foundation: the web reads the live snapshot
Storyboard scenes: all web scenes (1, 3, 4, 5, 6, 7)
Why: Every screen still reads fixtures. Nothing else can go live until the one read path and its loading and error states do.
Done when:
- With NEXT_PUBLIC_USE_MOCK=false, useStory() fetches GET /api/businesses/sri-murugan/snapshot?as_of= with the X-Person-Id header, and GET /api/me.
- Shared components exist for: loading (after 5 s says the server is waking), empty, error with Retry, 403/409 reason, 429 with Retry-After, 410 'demo was reset' with Reload.
- A kill-switch banner shows when GET /health/deep returns killSwitch true (fetched once per page load).
- The 'Sample data' mark shows when business.sample is true; the data-window notice shows outside dataWindow.
- Mock mode still works exactly as before.
- Checked on a Vercel preview on a phone against the live API.
- The storyboard scenes this serves (all web scenes (1, 3, 4, 5, 6, 7)) can be played on a Vercel preview.

Read AGENTS.md, docs/demo/storyboard.md and docs/plans/S3-F-01-swap-foundation-the-web-reads.md first. Run `git fetch`, then create the branch feat/F-01-swap-foundation-the-web-reads from origin/main.

Rules:
- Follow AGENTS.md. Rules decide pass/fail, never a model; the browser never does money arithmetic; anything that leaves the app needs a person's recorded OK; never state ITC eligibility.
- If an API model or schema changes, change web/src/lib/story/types.ts in the same PR (backend/tests/test_s2_contract.py fails otherwise), and run `just types` if the generated types change.
- No secrets in code, logs or chat. Never read or print .env files; .env.example lists the variable names.
- Synthetic data only: no real bills, people or GSTINs.
- No English mid-flow on Tamil, Kannada or Hindi screens. Mark new wording in those languages NEEDS NATIVE REVIEW.
- Ask before adding a dependency.
- CI must be green. For web changes run `npm run lint` and `npm run build` in web/. For backend changes run `just test` and `just lint`.

Commit, push, and open a pull request titled "F-01: Swap foundation: the web reads the live snapshot" that says what changed, how you checked it (for screens: on the Vercel preview, at phone and desktop width) and what is left. Do not merge it.
````

</details>

### F-02: Khata: the four numbers and their "Why?" from the API

**Owner:** Person 1 · **Size:** M · **Milestone:** Prototype · **Depends on:** F-01  
**Storyboard scenes:** 1 (the khata, ₹9,000 stuck), 6 (numbers change to ₹62,600 and ₹28,000), 5 (final-list wording)  
**Labels:** `lane:C`, `enhancement` · **Plan file:** `docs/plans/S3-F-02-khata-the-four-numbers-and.md`

**Why:** The home screen is the first thing a judge and an owner see; its figures must come from the rules, with their proof.

**Acceptance criteria**
- [ ] On 14 Dec /khata shows ₹90,600 tax collected, ₹59,000 credit confirmed, ₹9,000 stuck, ₹31,600 to pay, all from snapshot.month.
- [ ] 'Why?' on each number lists the bills and records from GET /api/businesses/sri-murugan/figures/2026-11/trace.
- [ ] basis estimate_ims shows 'Estimate until the 14th'; stuck says when it comes back and links to the case.
- [ ] After the CA's 'not blocked' decision the screen shows ₹62,600 and ₹28,000.
- [ ] The browser does no money arithmetic.
- [ ] The storyboard scenes this serves (1 (the khata, ₹9,000 stuck), 6 (numbers change to ₹62,600 and ₹28,000), 5 (final-list wording)) can be played on a Vercel preview.

<details><summary>Planning prompt</summary>

````text
You are working on LedgerGuard, in this repository. It turns a small business's bills into accountant-ready records and follows every GST discrepancy to human sign-off. It prepares and flags; it never files. The backend is FastAPI in backend/ (deployed on Render); the web app is Next.js in web/ (deployed on Vercel). The demo uses one synthetic business, id sri-murugan, with people ramesh (owner), lakshmi (bookkeeper) and prakash (CA), chosen by the X-Person-Id header.

Task F-02: Khata: the four numbers and their "Why?" from the API
Storyboard scenes: 1 (the khata, ₹9,000 stuck), 6 (numbers change to ₹62,600 and ₹28,000), 5 (final-list wording)
Why: The home screen is the first thing a judge and an owner see; its figures must come from the rules, with their proof.
Done when:
- On 14 Dec /khata shows ₹90,600 tax collected, ₹59,000 credit confirmed, ₹9,000 stuck, ₹31,600 to pay, all from snapshot.month.
- 'Why?' on each number lists the bills and records from GET /api/businesses/sri-murugan/figures/2026-11/trace.
- basis estimate_ims shows 'Estimate until the 14th'; stuck says when it comes back and links to the case.
- After the CA's 'not blocked' decision the screen shows ₹62,600 and ₹28,000.
- The browser does no money arithmetic.
- The storyboard scenes this serves (1 (the khata, ₹9,000 stuck), 6 (numbers change to ₹62,600 and ₹28,000), 5 (final-list wording)) can be played on a Vercel preview.

This depends on: F-01 "Swap foundation: the web reads the live snapshot". Check in the code and git log that they are merged into main; if not, say so before planning further.

Read these first:
- AGENTS.md (its rules override anything else)
- docs/demo/storyboard.md (the 3-minute demo this work serves)
- docs/plans/S3-frontend-app.md (section 3.1, O-1)
- web/src/components/story/KhataScreen.tsx
- web/src/lib/story/repo.ts
- web/src/lib/story/types.ts
- docs/backend/api.md

Then write a short plan to docs/plans/S3-F-02-khata-the-four-numbers-and.md, using the headings in docs/plans/_TEMPLATE.md: goal, scenarios covered, contracts touched, steps (with the files and the test or check that proves each), out of scope, risks and open questions. Check the code before assuming an endpoint or field exists. Name any new dependency and why it is needed.

Do not write any code yet. Show me the plan and wait for my approval.
````

</details>

<details><summary>Starting prompt (after the plan is approved)</summary>

````text
You are working on LedgerGuard, in this repository. It turns a small business's bills into accountant-ready records and follows every GST discrepancy to human sign-off. It prepares and flags; it never files. The backend is FastAPI in backend/ (deployed on Render); the web app is Next.js in web/ (deployed on Vercel). The demo uses one synthetic business, id sri-murugan, with people ramesh (owner), lakshmi (bookkeeper) and prakash (CA), chosen by the X-Person-Id header.

The plan in docs/plans/S3-F-02-khata-the-four-numbers-and.md is approved. Build it.

Task F-02: Khata: the four numbers and their "Why?" from the API
Storyboard scenes: 1 (the khata, ₹9,000 stuck), 6 (numbers change to ₹62,600 and ₹28,000), 5 (final-list wording)
Why: The home screen is the first thing a judge and an owner see; its figures must come from the rules, with their proof.
Done when:
- On 14 Dec /khata shows ₹90,600 tax collected, ₹59,000 credit confirmed, ₹9,000 stuck, ₹31,600 to pay, all from snapshot.month.
- 'Why?' on each number lists the bills and records from GET /api/businesses/sri-murugan/figures/2026-11/trace.
- basis estimate_ims shows 'Estimate until the 14th'; stuck says when it comes back and links to the case.
- After the CA's 'not blocked' decision the screen shows ₹62,600 and ₹28,000.
- The browser does no money arithmetic.
- The storyboard scenes this serves (1 (the khata, ₹9,000 stuck), 6 (numbers change to ₹62,600 and ₹28,000), 5 (final-list wording)) can be played on a Vercel preview.

Read AGENTS.md, docs/demo/storyboard.md and docs/plans/S3-F-02-khata-the-four-numbers-and.md first. Run `git fetch`, then create the branch feat/F-02-khata-the-four-numbers-and from origin/main.

Rules:
- Follow AGENTS.md. Rules decide pass/fail, never a model; the browser never does money arithmetic; anything that leaves the app needs a person's recorded OK; never state ITC eligibility.
- If an API model or schema changes, change web/src/lib/story/types.ts in the same PR (backend/tests/test_s2_contract.py fails otherwise), and run `just types` if the generated types change.
- No secrets in code, logs or chat. Never read or print .env files; .env.example lists the variable names.
- Synthetic data only: no real bills, people or GSTINs.
- No English mid-flow on Tamil, Kannada or Hindi screens. Mark new wording in those languages NEEDS NATIVE REVIEW.
- Ask before adding a dependency.
- CI must be green. For web changes run `npm run lint` and `npm run build` in web/. For backend changes run `just test` and `just lint`.

Commit, push, and open a pull request titled "F-02: Khata: the four numbers and their 'Why?' from the API" that says what changed, how you checked it (for screens: on the Vercel preview, at phone and desktop width) and what is left. Do not merge it.
````

</details>

### F-03: "What needs me" screen

**Owner:** Person 1 · **Size:** S · **Milestone:** Prototype · **Depends on:** F-01  
**Storyboard scenes:** 3 (the chase), 5 (the two questions)  
**Labels:** `lane:C`, `enhancement` · **Plan file:** `docs/plans/S3-F-03-what-needs-me-screen.md`

**Why:** An owner should see in one place what is waiting for them, with one button each.

**Acceptance criteria**
- [ ] New route /needs and a block on /khata list pending proposals and questions whose approverRoles include the signed-in role, most urgent first.
- [ ] Each item has one primary button and 'Why?'.
- [ ] Empty state: 'Nothing needs you' with the date of the next check from snapshot.plan.
- [ ] An item leaves the list only when the API's new snapshot says it is decided.
- [ ] The storyboard scenes this serves (3 (the chase), 5 (the two questions)) can be played on a Vercel preview.

<details><summary>Planning prompt</summary>

````text
You are working on LedgerGuard, in this repository. It turns a small business's bills into accountant-ready records and follows every GST discrepancy to human sign-off. It prepares and flags; it never files. The backend is FastAPI in backend/ (deployed on Render); the web app is Next.js in web/ (deployed on Vercel). The demo uses one synthetic business, id sri-murugan, with people ramesh (owner), lakshmi (bookkeeper) and prakash (CA), chosen by the X-Person-Id header.

Task F-03: "What needs me" screen
Storyboard scenes: 3 (the chase), 5 (the two questions)
Why: An owner should see in one place what is waiting for them, with one button each.
Done when:
- New route /needs and a block on /khata list pending proposals and questions whose approverRoles include the signed-in role, most urgent first.
- Each item has one primary button and 'Why?'.
- Empty state: 'Nothing needs you' with the date of the next check from snapshot.plan.
- An item leaves the list only when the API's new snapshot says it is decided.
- The storyboard scenes this serves (3 (the chase), 5 (the two questions)) can be played on a Vercel preview.

This depends on: F-01 "Swap foundation: the web reads the live snapshot". Check in the code and git log that they are merged into main; if not, say so before planning further.

Read these first:
- AGENTS.md (its rules override anything else)
- docs/demo/storyboard.md (the 3-minute demo this work serves)
- docs/plans/S3-frontend-app.md (section 3.1, O-2)
- web/src/lib/story/types.ts
- web/src/lib/story/repo.ts
- web/src/components/story/AgentParts.tsx

Then write a short plan to docs/plans/S3-F-03-what-needs-me-screen.md, using the headings in docs/plans/_TEMPLATE.md: goal, scenarios covered, contracts touched, steps (with the files and the test or check that proves each), out of scope, risks and open questions. Check the code before assuming an endpoint or field exists. Name any new dependency and why it is needed.

Do not write any code yet. Show me the plan and wait for my approval.
````

</details>

<details><summary>Starting prompt (after the plan is approved)</summary>

````text
You are working on LedgerGuard, in this repository. It turns a small business's bills into accountant-ready records and follows every GST discrepancy to human sign-off. It prepares and flags; it never files. The backend is FastAPI in backend/ (deployed on Render); the web app is Next.js in web/ (deployed on Vercel). The demo uses one synthetic business, id sri-murugan, with people ramesh (owner), lakshmi (bookkeeper) and prakash (CA), chosen by the X-Person-Id header.

The plan in docs/plans/S3-F-03-what-needs-me-screen.md is approved. Build it.

Task F-03: "What needs me" screen
Storyboard scenes: 3 (the chase), 5 (the two questions)
Why: An owner should see in one place what is waiting for them, with one button each.
Done when:
- New route /needs and a block on /khata list pending proposals and questions whose approverRoles include the signed-in role, most urgent first.
- Each item has one primary button and 'Why?'.
- Empty state: 'Nothing needs you' with the date of the next check from snapshot.plan.
- An item leaves the list only when the API's new snapshot says it is decided.
- The storyboard scenes this serves (3 (the chase), 5 (the two questions)) can be played on a Vercel preview.

Read AGENTS.md, docs/demo/storyboard.md and docs/plans/S3-F-03-what-needs-me-screen.md first. Run `git fetch`, then create the branch feat/F-03-what-needs-me-screen from origin/main.

Rules:
- Follow AGENTS.md. Rules decide pass/fail, never a model; the browser never does money arithmetic; anything that leaves the app needs a person's recorded OK; never state ITC eligibility.
- If an API model or schema changes, change web/src/lib/story/types.ts in the same PR (backend/tests/test_s2_contract.py fails otherwise), and run `just types` if the generated types change.
- No secrets in code, logs or chat. Never read or print .env files; .env.example lists the variable names.
- Synthetic data only: no real bills, people or GSTINs.
- No English mid-flow on Tamil, Kannada or Hindi screens. Mark new wording in those languages NEEDS NATIVE REVIEW.
- Ask before adding a dependency.
- CI must be green. For web changes run `npm run lint` and `npm run build` in web/. For backend changes run `just test` and `just lint`.

Commit, push, and open a pull request titled "F-03: 'What needs me' screen" that says what changed, how you checked it (for screens: on the Vercel preview, at phone and desktop width) and what is left. Do not merge it.
````

</details>

### F-04: Approvals and case flows write to the API

**Owner:** Person 1 · **Size:** L · **Milestone:** Prototype · **Depends on:** F-01  
**Storyboard scenes:** 3 (approve, opens WhatsApp), 4 (supplier says added), 5 (answer both questions, accept the rule)  
**Labels:** `lane:C`, `enhancement` · **Plan file:** `docs/plans/S3-F-04-approvals-and-case-flows-write.md`

**Why:** Human approval is the product's core promise; taps must be recorded on the server with who and when.

**Acceptance criteria**
- [ ] act() posts POST /api/businesses/sri-murugan/actions?as_of= and replaces the snapshot with the returned one.
- [ ] Chase, unknown-record and rate-case flows work end to end on the live API, including message_opened, message_sent, unknown_decided and its undo.
- [ ] Drafts come from Proposal.draft (not the mock's supplier-messages.ts), shown in the supplier's language with a meaning line in the owner's; AI-written or Standard wording is marked, with the facts listed under it.
- [ ] After approval the screen shows who approved, with date and time.
- [ ] 403 and 409 show the reason and change nothing.
- [ ] The A-117 corrected-bill request (case gstin-hosur-007; its proposal has no caseId) can be approved and sent once the bookkeeper has confirmed the problem.
- [ ] Nothing opens WhatsApp without the owner's tap; a case shows closed only when verifiedOn is set.
- [ ] Scene 4: the owner's case shows the supplier's answer ('supplier says added') from the supplier_said event and stays open; the send screen gets the supplier link from GET /api/cases/{id}/supplier-link.
- [ ] Scene 5: the two questions on 14 Dec work: confirm_match (is T-212 bill S-212?) and confirm_reading on sms-007 (for sale or the shop floor; shop floor keeps it 'held for the CA's decision'), both answered with capture_corrected; the rule offer is accepted or declined (rule_accepted, rule_declined); Undo uses step_undone.
- [ ] The storyboard scenes this serves (3 (approve, opens WhatsApp), 4 (supplier says added), 5 (answer both questions, accept the rule)) can be played on a Vercel preview.

<details><summary>Planning prompt</summary>

````text
You are working on LedgerGuard, in this repository. It turns a small business's bills into accountant-ready records and follows every GST discrepancy to human sign-off. It prepares and flags; it never files. The backend is FastAPI in backend/ (deployed on Render); the web app is Next.js in web/ (deployed on Vercel). The demo uses one synthetic business, id sri-murugan, with people ramesh (owner), lakshmi (bookkeeper) and prakash (CA), chosen by the X-Person-Id header.

Task F-04: Approvals and case flows write to the API
Storyboard scenes: 3 (approve, opens WhatsApp), 4 (supplier says added), 5 (answer both questions, accept the rule)
Why: Human approval is the product's core promise; taps must be recorded on the server with who and when.
Done when:
- act() posts POST /api/businesses/sri-murugan/actions?as_of= and replaces the snapshot with the returned one.
- Chase, unknown-record and rate-case flows work end to end on the live API, including message_opened, message_sent, unknown_decided and its undo.
- Drafts come from Proposal.draft (not the mock's supplier-messages.ts), shown in the supplier's language with a meaning line in the owner's; AI-written or Standard wording is marked, with the facts listed under it.
- After approval the screen shows who approved, with date and time.
- 403 and 409 show the reason and change nothing.
- The A-117 corrected-bill request (case gstin-hosur-007; its proposal has no caseId) can be approved and sent once the bookkeeper has confirmed the problem.
- Nothing opens WhatsApp without the owner's tap; a case shows closed only when verifiedOn is set.
- Scene 4: the owner's case shows the supplier's answer ('supplier says added') from the supplier_said event and stays open; the send screen gets the supplier link from GET /api/cases/{id}/supplier-link.
- Scene 5: the two questions on 14 Dec work: confirm_match (is T-212 bill S-212?) and confirm_reading on sms-007 (for sale or the shop floor; shop floor keeps it 'held for the CA's decision'), both answered with capture_corrected; the rule offer is accepted or declined (rule_accepted, rule_declined); Undo uses step_undone.
- The storyboard scenes this serves (3 (approve, opens WhatsApp), 4 (supplier says added), 5 (answer both questions, accept the rule)) can be played on a Vercel preview.

This depends on: F-01 "Swap foundation: the web reads the live snapshot". Check in the code and git log that they are merged into main; if not, say so before planning further.

Read these first:
- AGENTS.md (its rules override anything else)
- docs/demo/storyboard.md (the 3-minute demo this work serves)
- docs/plans/S3-frontend-app.md (section 3.1, O-3, and section 4)
- web/src/lib/story/types.ts
- web/src/lib/story/repo.ts
- web/src/lib/mock/story/actions.ts
- web/src/components/story/SendScreen.tsx
- rulepacks/ops/ops.approver_matrix.v2.yaml

Then write a short plan to docs/plans/S3-F-04-approvals-and-case-flows-write.md, using the headings in docs/plans/_TEMPLATE.md: goal, scenarios covered, contracts touched, steps (with the files and the test or check that proves each), out of scope, risks and open questions. Check the code before assuming an endpoint or field exists. Name any new dependency and why it is needed.

Do not write any code yet. Show me the plan and wait for my approval.
````

</details>

<details><summary>Starting prompt (after the plan is approved)</summary>

````text
You are working on LedgerGuard, in this repository. It turns a small business's bills into accountant-ready records and follows every GST discrepancy to human sign-off. It prepares and flags; it never files. The backend is FastAPI in backend/ (deployed on Render); the web app is Next.js in web/ (deployed on Vercel). The demo uses one synthetic business, id sri-murugan, with people ramesh (owner), lakshmi (bookkeeper) and prakash (CA), chosen by the X-Person-Id header.

The plan in docs/plans/S3-F-04-approvals-and-case-flows-write.md is approved. Build it.

Task F-04: Approvals and case flows write to the API
Storyboard scenes: 3 (approve, opens WhatsApp), 4 (supplier says added), 5 (answer both questions, accept the rule)
Why: Human approval is the product's core promise; taps must be recorded on the server with who and when.
Done when:
- act() posts POST /api/businesses/sri-murugan/actions?as_of= and replaces the snapshot with the returned one.
- Chase, unknown-record and rate-case flows work end to end on the live API, including message_opened, message_sent, unknown_decided and its undo.
- Drafts come from Proposal.draft (not the mock's supplier-messages.ts), shown in the supplier's language with a meaning line in the owner's; AI-written or Standard wording is marked, with the facts listed under it.
- After approval the screen shows who approved, with date and time.
- 403 and 409 show the reason and change nothing.
- The A-117 corrected-bill request (case gstin-hosur-007; its proposal has no caseId) can be approved and sent once the bookkeeper has confirmed the problem.
- Nothing opens WhatsApp without the owner's tap; a case shows closed only when verifiedOn is set.
- Scene 4: the owner's case shows the supplier's answer ('supplier says added') from the supplier_said event and stays open; the send screen gets the supplier link from GET /api/cases/{id}/supplier-link.
- Scene 5: the two questions on 14 Dec work: confirm_match (is T-212 bill S-212?) and confirm_reading on sms-007 (for sale or the shop floor; shop floor keeps it 'held for the CA's decision'), both answered with capture_corrected; the rule offer is accepted or declined (rule_accepted, rule_declined); Undo uses step_undone.
- The storyboard scenes this serves (3 (approve, opens WhatsApp), 4 (supplier says added), 5 (answer both questions, accept the rule)) can be played on a Vercel preview.

Read AGENTS.md, docs/demo/storyboard.md and docs/plans/S3-F-04-approvals-and-case-flows-write.md first. Run `git fetch`, then create the branch feat/F-04-approvals-and-case-flows-write from origin/main.

Rules:
- Follow AGENTS.md. Rules decide pass/fail, never a model; the browser never does money arithmetic; anything that leaves the app needs a person's recorded OK; never state ITC eligibility.
- If an API model or schema changes, change web/src/lib/story/types.ts in the same PR (backend/tests/test_s2_contract.py fails otherwise), and run `just types` if the generated types change.
- No secrets in code, logs or chat. Never read or print .env files; .env.example lists the variable names.
- Synthetic data only: no real bills, people or GSTINs.
- No English mid-flow on Tamil, Kannada or Hindi screens. Mark new wording in those languages NEEDS NATIVE REVIEW.
- Ask before adding a dependency.
- CI must be green. For web changes run `npm run lint` and `npm run build` in web/. For backend changes run `just test` and `just lint`.

Commit, push, and open a pull request titled "F-04: Approvals and case flows write to the API" that says what changed, how you checked it (for screens: on the Vercel preview, at phone and desktop width) and what is left. Do not merge it.
````

</details>

### F-18: Finish the swap: preview sign-off, remove the mock gate, go live

**Owner:** Person 1 · **Size:** S · **Milestone:** Prototype · **Depends on:** F-02, F-03, F-04, F-06, F-08, F-10, F-13, F-17  
**Storyboard scenes:** all  
**Labels:** `lane:C`, `enhancement` · **Plan file:** `docs/plans/S3-F-18-finish-the-swap-preview-sign.md`

**Why:** The last step, done carefully so production never shows a half-swapped app.

**Acceptance criteria**
- [ ] just smoke-live <api> passes.
- [ ] The whole story is walked on a Vercel preview on a phone in Tamil and Kannada, and the CA screens on desktop in English; findings fixed.
- [ ] MockGate is removed and production uses the live API; mock mode can still be turned on with NEXT_PUBLIC_USE_MOCK=true.
- [ ] CORS_ALLOWED_ORIGINS on Render includes the production and preview origins.
- [ ] The storyboard scenes this serves (all) can be played on a Vercel preview.

<details><summary>Planning prompt</summary>

````text
You are working on LedgerGuard, in this repository. It turns a small business's bills into accountant-ready records and follows every GST discrepancy to human sign-off. It prepares and flags; it never files. The backend is FastAPI in backend/ (deployed on Render); the web app is Next.js in web/ (deployed on Vercel). The demo uses one synthetic business, id sri-murugan, with people ramesh (owner), lakshmi (bookkeeper) and prakash (CA), chosen by the X-Person-Id header.

Task F-18: Finish the swap: preview sign-off, remove the mock gate, go live
Storyboard scenes: all
Why: The last step, done carefully so production never shows a half-swapped app.
Done when:
- just smoke-live <api> passes.
- The whole story is walked on a Vercel preview on a phone in Tamil and Kannada, and the CA screens on desktop in English; findings fixed.
- MockGate is removed and production uses the live API; mock mode can still be turned on with NEXT_PUBLIC_USE_MOCK=true.
- CORS_ALLOWED_ORIGINS on Render includes the production and preview origins.
- The storyboard scenes this serves (all) can be played on a Vercel preview.

This depends on: F-02 "Khata: the four numbers and their "Why?" from the API"; F-03 ""What needs me" screen"; F-04 "Approvals and case flows write to the API"; F-06 ""What Kaaval did" on the live API: plan, feed, proposals, learned rules, Undo, Why"; F-08 "Supplier page /s/[token]"; F-10 "CA workspace: the tiles decision, the A-045 release and sign-off"; F-13 "Connections: the Connect Telegram card"; F-17 "Demo date stepper and reset on the live API". Check in the code and git log that they are merged into main; if not, say so before planning further.

Read these first:
- AGENTS.md (its rules override anything else)
- docs/demo/storyboard.md (the 3-minute demo this work serves)
- docs/plans/S3-frontend-app.md (section 4)
- docs/runbook.md
- docs/howto/deploy.md
- web/src/components/story/MockGate.tsx

Then write a short plan to docs/plans/S3-F-18-finish-the-swap-preview-sign.md, using the headings in docs/plans/_TEMPLATE.md: goal, scenarios covered, contracts touched, steps (with the files and the test or check that proves each), out of scope, risks and open questions. Check the code before assuming an endpoint or field exists. Name any new dependency and why it is needed.

Do not write any code yet. Show me the plan and wait for my approval.
````

</details>

<details><summary>Starting prompt (after the plan is approved)</summary>

````text
You are working on LedgerGuard, in this repository. It turns a small business's bills into accountant-ready records and follows every GST discrepancy to human sign-off. It prepares and flags; it never files. The backend is FastAPI in backend/ (deployed on Render); the web app is Next.js in web/ (deployed on Vercel). The demo uses one synthetic business, id sri-murugan, with people ramesh (owner), lakshmi (bookkeeper) and prakash (CA), chosen by the X-Person-Id header.

The plan in docs/plans/S3-F-18-finish-the-swap-preview-sign.md is approved. Build it.

Task F-18: Finish the swap: preview sign-off, remove the mock gate, go live
Storyboard scenes: all
Why: The last step, done carefully so production never shows a half-swapped app.
Done when:
- just smoke-live <api> passes.
- The whole story is walked on a Vercel preview on a phone in Tamil and Kannada, and the CA screens on desktop in English; findings fixed.
- MockGate is removed and production uses the live API; mock mode can still be turned on with NEXT_PUBLIC_USE_MOCK=true.
- CORS_ALLOWED_ORIGINS on Render includes the production and preview origins.
- The storyboard scenes this serves (all) can be played on a Vercel preview.

Read AGENTS.md, docs/demo/storyboard.md and docs/plans/S3-F-18-finish-the-swap-preview-sign.md first. Run `git fetch`, then create the branch feat/F-18-finish-the-swap-preview-sign from origin/main.

Rules:
- Follow AGENTS.md. Rules decide pass/fail, never a model; the browser never does money arithmetic; anything that leaves the app needs a person's recorded OK; never state ITC eligibility.
- If an API model or schema changes, change web/src/lib/story/types.ts in the same PR (backend/tests/test_s2_contract.py fails otherwise), and run `just types` if the generated types change.
- No secrets in code, logs or chat. Never read or print .env files; .env.example lists the variable names.
- Synthetic data only: no real bills, people or GSTINs.
- No English mid-flow on Tamil, Kannada or Hindi screens. Mark new wording in those languages NEEDS NATIVE REVIEW.
- Ask before adding a dependency.
- CI must be green. For web changes run `npm run lint` and `npm run build` in web/. For backend changes run `just test` and `just lint`.

Commit, push, and open a pull request titled "F-18: Finish the swap: preview sign-off, remove the mock gate, go live" that says what changed, how you checked it (for screens: on the Vercel preview, at phone and desktop width) and what is left. Do not merge it.
````

</details>

### Prototype: Person 2

### F-06: "What Kaaval did" on the live API: plan, feed, proposals, learned rules, Undo, Why

**Owner:** Person 2 · **Size:** M · **Milestone:** Prototype · **Depends on:** F-01, F-04  
**Storyboard scenes:** 7 (it learned: Done by me, Undo, Why?)  
**Labels:** `lane:C`, `enhancement` · **Plan file:** `docs/plans/S3-F-06-what-kaaval-did-on-the.md`

**Why:** It shows that the product is agentic and that every step can be checked or undone.

**Acceptance criteria**
- [ ] /activity renders plan, feed, proposals and learnedRules from the snapshot, with lines written from kind and params in the person's language.
- [ ] 'Why did you do this?' calls GET /api/decisions/{id} and shows the explanation, amount, message and whether the wording was a model's or standard.
- [ ] Undo appears only on L0-L1 steps and shows the reason if refused; L2 steps show whose OK.
- [ ] After the learning path (F-04 answers and accepts the rule on 14 Dec), stepping to 14 Jan shows S-231 matched by itself: 'Done by me', with Undo and 'Why?'. If bill 0457 is verified on 14 Jan, the case shows 'credit is back'.
- [ ] The storyboard scenes this serves (7 (it learned: Done by me, Undo, Why?)) can be played on a Vercel preview.

<details><summary>Planning prompt</summary>

````text
You are working on LedgerGuard, in this repository. It turns a small business's bills into accountant-ready records and follows every GST discrepancy to human sign-off. It prepares and flags; it never files. The backend is FastAPI in backend/ (deployed on Render); the web app is Next.js in web/ (deployed on Vercel). The demo uses one synthetic business, id sri-murugan, with people ramesh (owner), lakshmi (bookkeeper) and prakash (CA), chosen by the X-Person-Id header.

Task F-06: "What Kaaval did" on the live API: plan, feed, proposals, learned rules, Undo, Why
Storyboard scenes: 7 (it learned: Done by me, Undo, Why?)
Why: It shows that the product is agentic and that every step can be checked or undone.
Done when:
- /activity renders plan, feed, proposals and learnedRules from the snapshot, with lines written from kind and params in the person's language.
- 'Why did you do this?' calls GET /api/decisions/{id} and shows the explanation, amount, message and whether the wording was a model's or standard.
- Undo appears only on L0-L1 steps and shows the reason if refused; L2 steps show whose OK.
- After the learning path (F-04 answers and accepts the rule on 14 Dec), stepping to 14 Jan shows S-231 matched by itself: 'Done by me', with Undo and 'Why?'. If bill 0457 is verified on 14 Jan, the case shows 'credit is back'.
- The storyboard scenes this serves (7 (it learned: Done by me, Undo, Why?)) can be played on a Vercel preview.

This depends on: F-01 "Swap foundation: the web reads the live snapshot"; F-04 "Approvals and case flows write to the API". Check in the code and git log that they are merged into main; if not, say so before planning further.

Read these first:
- AGENTS.md (its rules override anything else)
- docs/demo/storyboard.md (the 3-minute demo this work serves)
- docs/plans/S3-frontend-app.md (section 3.1, O-6)
- docs/handoff/frontend-team.md
- web/src/components/story/ActivityScreen.tsx
- web/src/components/story/agentText.ts
- web/src/lib/story/types.ts

Then write a short plan to docs/plans/S3-F-06-what-kaaval-did-on-the.md, using the headings in docs/plans/_TEMPLATE.md: goal, scenarios covered, contracts touched, steps (with the files and the test or check that proves each), out of scope, risks and open questions. Check the code before assuming an endpoint or field exists. Name any new dependency and why it is needed.

Do not write any code yet. Show me the plan and wait for my approval.
````

</details>

<details><summary>Starting prompt (after the plan is approved)</summary>

````text
You are working on LedgerGuard, in this repository. It turns a small business's bills into accountant-ready records and follows every GST discrepancy to human sign-off. It prepares and flags; it never files. The backend is FastAPI in backend/ (deployed on Render); the web app is Next.js in web/ (deployed on Vercel). The demo uses one synthetic business, id sri-murugan, with people ramesh (owner), lakshmi (bookkeeper) and prakash (CA), chosen by the X-Person-Id header.

The plan in docs/plans/S3-F-06-what-kaaval-did-on-the.md is approved. Build it.

Task F-06: "What Kaaval did" on the live API: plan, feed, proposals, learned rules, Undo, Why
Storyboard scenes: 7 (it learned: Done by me, Undo, Why?)
Why: It shows that the product is agentic and that every step can be checked or undone.
Done when:
- /activity renders plan, feed, proposals and learnedRules from the snapshot, with lines written from kind and params in the person's language.
- 'Why did you do this?' calls GET /api/decisions/{id} and shows the explanation, amount, message and whether the wording was a model's or standard.
- Undo appears only on L0-L1 steps and shows the reason if refused; L2 steps show whose OK.
- After the learning path (F-04 answers and accepts the rule on 14 Dec), stepping to 14 Jan shows S-231 matched by itself: 'Done by me', with Undo and 'Why?'. If bill 0457 is verified on 14 Jan, the case shows 'credit is back'.
- The storyboard scenes this serves (7 (it learned: Done by me, Undo, Why?)) can be played on a Vercel preview.

Read AGENTS.md, docs/demo/storyboard.md and docs/plans/S3-F-06-what-kaaval-did-on-the.md first. Run `git fetch`, then create the branch feat/F-06-what-kaaval-did-on-the from origin/main.

Rules:
- Follow AGENTS.md. Rules decide pass/fail, never a model; the browser never does money arithmetic; anything that leaves the app needs a person's recorded OK; never state ITC eligibility.
- If an API model or schema changes, change web/src/lib/story/types.ts in the same PR (backend/tests/test_s2_contract.py fails otherwise), and run `just types` if the generated types change.
- No secrets in code, logs or chat. Never read or print .env files; .env.example lists the variable names.
- Synthetic data only: no real bills, people or GSTINs.
- No English mid-flow on Tamil, Kannada or Hindi screens. Mark new wording in those languages NEEDS NATIVE REVIEW.
- Ask before adding a dependency.
- CI must be green. For web changes run `npm run lint` and `npm run build` in web/. For backend changes run `just test` and `just lint`.

Commit, push, and open a pull request titled "F-06: 'What Kaaval did' on the live API: plan, feed, proposals, learned rules, Undo, Why" that says what changed, how you checked it (for screens: on the Vercel preview, at phone and desktop width) and what is left. Do not merge it.
````

</details>

### F-08: Supplier page /s/[token]

**Owner:** Person 2 · **Size:** M · **Milestone:** Prototype · **Depends on:** nothing  
**Storyboard scenes:** 4 (the supplier page, Kannada)  
**Labels:** `lane:C`, `enhancement` · **Plan file:** `docs/plans/S3-F-08-supplier-page-s-token.md`

**Why:** It is the network part of the story: the supplier answers without an account, and their word is evidence, not closure.

**Acceptance criteria**
- [ ] /s/<token> opens with no sign-in and no locale in the URL, in the lang the API returns.
- [ ] GET /api/supplier-responses/{token} gives the page; POST sends {choice: added | something_wrong, note?}.
- [ ] Shows only business name, supplier name, bill number, date and total; labelled Simulated; has a one-line privacy notice.
- [ ] States: bad or expired link, already sent, 429, error.
- [ ] Needs no X-Person-Id and does not depend on F-01: build it as a standalone page. To get a test link, the repo owner (or you, with curl) calls GET /api/cases/{id}/supplier-link with X-Person-Id: ramesh for the 0457 chase case on the 9 Dec copy.
- [ ] Showing the supplier's answer on the owner's case ('supplier says added', still open) is part of F-04, not this issue.
- [ ] The storyboard scenes this serves (4 (the supplier page, Kannada)) can be played on a Vercel preview.

<details><summary>Planning prompt</summary>

````text
You are working on LedgerGuard, in this repository. It turns a small business's bills into accountant-ready records and follows every GST discrepancy to human sign-off. It prepares and flags; it never files. The backend is FastAPI in backend/ (deployed on Render); the web app is Next.js in web/ (deployed on Vercel). The demo uses one synthetic business, id sri-murugan, with people ramesh (owner), lakshmi (bookkeeper) and prakash (CA), chosen by the X-Person-Id header.

Task F-08: Supplier page /s/[token]
Storyboard scenes: 4 (the supplier page, Kannada)
Why: It is the network part of the story: the supplier answers without an account, and their word is evidence, not closure.
Done when:
- /s/<token> opens with no sign-in and no locale in the URL, in the lang the API returns.
- GET /api/supplier-responses/{token} gives the page; POST sends {choice: added | something_wrong, note?}.
- Shows only business name, supplier name, bill number, date and total; labelled Simulated; has a one-line privacy notice.
- States: bad or expired link, already sent, 429, error.
- Needs no X-Person-Id and does not depend on F-01: build it as a standalone page. To get a test link, the repo owner (or you, with curl) calls GET /api/cases/{id}/supplier-link with X-Person-Id: ramesh for the 0457 chase case on the 9 Dec copy.
- Showing the supplier's answer on the owner's case ('supplier says added', still open) is part of F-04, not this issue.
- The storyboard scenes this serves (4 (the supplier page, Kannada)) can be played on a Vercel preview.

Read these first:
- AGENTS.md (its rules override anything else)
- docs/demo/storyboard.md (the 3-minute demo this work serves)
- docs/plans/S3-frontend-app.md (section 3.4)
- web/src/lib/story/types.ts (SupplierPageOut, SupplierLinkOut)
- backend/app/api/story_routes.py
- web/src/proxy.ts

Then write a short plan to docs/plans/S3-F-08-supplier-page-s-token.md, using the headings in docs/plans/_TEMPLATE.md: goal, scenarios covered, contracts touched, steps (with the files and the test or check that proves each), out of scope, risks and open questions. Check the code before assuming an endpoint or field exists. Name any new dependency and why it is needed.

Do not write any code yet. Show me the plan and wait for my approval.
````

</details>

<details><summary>Starting prompt (after the plan is approved)</summary>

````text
You are working on LedgerGuard, in this repository. It turns a small business's bills into accountant-ready records and follows every GST discrepancy to human sign-off. It prepares and flags; it never files. The backend is FastAPI in backend/ (deployed on Render); the web app is Next.js in web/ (deployed on Vercel). The demo uses one synthetic business, id sri-murugan, with people ramesh (owner), lakshmi (bookkeeper) and prakash (CA), chosen by the X-Person-Id header.

The plan in docs/plans/S3-F-08-supplier-page-s-token.md is approved. Build it.

Task F-08: Supplier page /s/[token]
Storyboard scenes: 4 (the supplier page, Kannada)
Why: It is the network part of the story: the supplier answers without an account, and their word is evidence, not closure.
Done when:
- /s/<token> opens with no sign-in and no locale in the URL, in the lang the API returns.
- GET /api/supplier-responses/{token} gives the page; POST sends {choice: added | something_wrong, note?}.
- Shows only business name, supplier name, bill number, date and total; labelled Simulated; has a one-line privacy notice.
- States: bad or expired link, already sent, 429, error.
- Needs no X-Person-Id and does not depend on F-01: build it as a standalone page. To get a test link, the repo owner (or you, with curl) calls GET /api/cases/{id}/supplier-link with X-Person-Id: ramesh for the 0457 chase case on the 9 Dec copy.
- Showing the supplier's answer on the owner's case ('supplier says added', still open) is part of F-04, not this issue.
- The storyboard scenes this serves (4 (the supplier page, Kannada)) can be played on a Vercel preview.

Read AGENTS.md, docs/demo/storyboard.md and docs/plans/S3-F-08-supplier-page-s-token.md first. Run `git fetch`, then create the branch feat/F-08-supplier-page-s-token from origin/main.

Rules:
- Follow AGENTS.md. Rules decide pass/fail, never a model; the browser never does money arithmetic; anything that leaves the app needs a person's recorded OK; never state ITC eligibility.
- If an API model or schema changes, change web/src/lib/story/types.ts in the same PR (backend/tests/test_s2_contract.py fails otherwise), and run `just types` if the generated types change.
- No secrets in code, logs or chat. Never read or print .env files; .env.example lists the variable names.
- Synthetic data only: no real bills, people or GSTINs.
- No English mid-flow on Tamil, Kannada or Hindi screens. Mark new wording in those languages NEEDS NATIVE REVIEW.
- Ask before adding a dependency.
- CI must be green. For web changes run `npm run lint` and `npm run build` in web/. For backend changes run `just test` and `just lint`.

Commit, push, and open a pull request titled "F-08: Supplier page /s/[token]" that says what changed, how you checked it (for screens: on the Vercel preview, at phone and desktop width) and what is left. Do not merge it.
````

</details>

### F-10: CA workspace: the tiles decision, the A-045 release and sign-off

**Owner:** Person 2 · **Size:** M · **Milestone:** Prototype · **Depends on:** F-01  
**Storyboard scenes:** 6 (the CA decides; A-045)  
**Labels:** `lane:C`, `enhancement` · **Plan file:** `docs/plans/S3-F-10-ca-workspace-the-tiles-decision.md`

**Why:** Only a named CA decides credit questions and closes cases; the app never concludes eligibility.

**Acceptance criteria**
- [ ] /ca and /ca/passport/[id] are built from the snapshot, trace and decisions (GET /passports* answers 501; don't use it). Only these three things are in scope.
- [ ] Tiles (₹3,600, bill sms-007): the CA picks an option with a note (ca_decided). Until then every screen says 'held for the CA's decision', never 'blocked'. 'Not blocked' moves the owner's numbers to ₹62,600 and ₹28,000.
- [ ] A-045 (case rate-hosur-004): the CA releases it with case_closed and a note accepting the printed rate.
- [ ] Sign-off: signed_off for the period, disabled while a flag is undecided. (Closing other cases, rule_ca_approved and case notes are F-23, later.)
- [ ] The tiles bill shows evidence, rule (with pack status, UNVERIFIED shown), amounts, decision, with who and when; A-045 shows 28% charged against 18% in the rate list with its pack citation.
- [ ] English, desktop first (1440px).
- [ ] The storyboard scenes this serves (6 (the CA decides; A-045)) can be played on a Vercel preview.

<details><summary>Planning prompt</summary>

````text
You are working on LedgerGuard, in this repository. It turns a small business's bills into accountant-ready records and follows every GST discrepancy to human sign-off. It prepares and flags; it never files. The backend is FastAPI in backend/ (deployed on Render); the web app is Next.js in web/ (deployed on Vercel). The demo uses one synthetic business, id sri-murugan, with people ramesh (owner), lakshmi (bookkeeper) and prakash (CA), chosen by the X-Person-Id header.

Task F-10: CA workspace: the tiles decision, the A-045 release and sign-off
Storyboard scenes: 6 (the CA decides; A-045)
Why: Only a named CA decides credit questions and closes cases; the app never concludes eligibility.
Done when:
- /ca and /ca/passport/[id] are built from the snapshot, trace and decisions (GET /passports* answers 501; don't use it). Only these three things are in scope.
- Tiles (₹3,600, bill sms-007): the CA picks an option with a note (ca_decided). Until then every screen says 'held for the CA's decision', never 'blocked'. 'Not blocked' moves the owner's numbers to ₹62,600 and ₹28,000.
- A-045 (case rate-hosur-004): the CA releases it with case_closed and a note accepting the printed rate.
- Sign-off: signed_off for the period, disabled while a flag is undecided. (Closing other cases, rule_ca_approved and case notes are F-23, later.)
- The tiles bill shows evidence, rule (with pack status, UNVERIFIED shown), amounts, decision, with who and when; A-045 shows 28% charged against 18% in the rate list with its pack citation.
- English, desktop first (1440px).
- The storyboard scenes this serves (6 (the CA decides; A-045)) can be played on a Vercel preview.

This depends on: F-01 "Swap foundation: the web reads the live snapshot". Check in the code and git log that they are merged into main; if not, say so before planning further.

Read these first:
- AGENTS.md (its rules override anything else)
- docs/demo/storyboard.md (the 3-minute demo this work serves)
- docs/plans/S3-frontend-app.md (section 3.3)
- docs/plans/S2-backend-for-mock-v3.md (PR 5 plan, 5b: A-045 and case progress)
- web/src/lib/story/types.ts
- web/src/components/story/PassportScreen.tsx
- web/src/lib/mock/story/passport.ts

Then write a short plan to docs/plans/S3-F-10-ca-workspace-the-tiles-decision.md, using the headings in docs/plans/_TEMPLATE.md: goal, scenarios covered, contracts touched, steps (with the files and the test or check that proves each), out of scope, risks and open questions. Check the code before assuming an endpoint or field exists. Name any new dependency and why it is needed.

Do not write any code yet. Show me the plan and wait for my approval.
````

</details>

<details><summary>Starting prompt (after the plan is approved)</summary>

````text
You are working on LedgerGuard, in this repository. It turns a small business's bills into accountant-ready records and follows every GST discrepancy to human sign-off. It prepares and flags; it never files. The backend is FastAPI in backend/ (deployed on Render); the web app is Next.js in web/ (deployed on Vercel). The demo uses one synthetic business, id sri-murugan, with people ramesh (owner), lakshmi (bookkeeper) and prakash (CA), chosen by the X-Person-Id header.

The plan in docs/plans/S3-F-10-ca-workspace-the-tiles-decision.md is approved. Build it.

Task F-10: CA workspace: the tiles decision, the A-045 release and sign-off
Storyboard scenes: 6 (the CA decides; A-045)
Why: Only a named CA decides credit questions and closes cases; the app never concludes eligibility.
Done when:
- /ca and /ca/passport/[id] are built from the snapshot, trace and decisions (GET /passports* answers 501; don't use it). Only these three things are in scope.
- Tiles (₹3,600, bill sms-007): the CA picks an option with a note (ca_decided). Until then every screen says 'held for the CA's decision', never 'blocked'. 'Not blocked' moves the owner's numbers to ₹62,600 and ₹28,000.
- A-045 (case rate-hosur-004): the CA releases it with case_closed and a note accepting the printed rate.
- Sign-off: signed_off for the period, disabled while a flag is undecided. (Closing other cases, rule_ca_approved and case notes are F-23, later.)
- The tiles bill shows evidence, rule (with pack status, UNVERIFIED shown), amounts, decision, with who and when; A-045 shows 28% charged against 18% in the rate list with its pack citation.
- English, desktop first (1440px).
- The storyboard scenes this serves (6 (the CA decides; A-045)) can be played on a Vercel preview.

Read AGENTS.md, docs/demo/storyboard.md and docs/plans/S3-F-10-ca-workspace-the-tiles-decision.md first. Run `git fetch`, then create the branch feat/F-10-ca-workspace-the-tiles-decision from origin/main.

Rules:
- Follow AGENTS.md. Rules decide pass/fail, never a model; the browser never does money arithmetic; anything that leaves the app needs a person's recorded OK; never state ITC eligibility.
- If an API model or schema changes, change web/src/lib/story/types.ts in the same PR (backend/tests/test_s2_contract.py fails otherwise), and run `just types` if the generated types change.
- No secrets in code, logs or chat. Never read or print .env files; .env.example lists the variable names.
- Synthetic data only: no real bills, people or GSTINs.
- No English mid-flow on Tamil, Kannada or Hindi screens. Mark new wording in those languages NEEDS NATIVE REVIEW.
- Ask before adding a dependency.
- CI must be green. For web changes run `npm run lint` and `npm run build` in web/. For backend changes run `just test` and `just lint`.

Commit, push, and open a pull request titled "F-10: CA workspace: the tiles decision, the A-045 release and sign-off" that says what changed, how you checked it (for screens: on the Vercel preview, at phone and desktop width) and what is left. Do not merge it.
````

</details>

### F-13: Connections: the Connect Telegram card

**Owner:** Person 2 · **Size:** S · **Milestone:** Prototype · **Depends on:** F-01  
**Storyboard scenes:** judge quick-start (link Telegram), scene 2 and 8 run on the linked bot  
**Labels:** `lane:C`, `enhancement` · **Plan file:** `docs/plans/S3-F-13-connections-the-connect-telegram-card.md`

**Why:** The Telegram bot is built but cannot be connected from the web.

**Acceptance criteria**
- [ ] New route /connections with only the Connect Telegram card (the WhatsApp, GSTIN-consent and Coming cards are F-22, later).
- [ ] The card shows only if GET /api/me/channels lists telegram in available; Connect calls POST /api/me/channels/telegram/link and opens deepLink (valid 10 minutes, one use); once linked it shows Connected and Disconnect (DELETE /api/me/channels/telegram).
- [ ] Labelled sample data: the chat shows the demo business only; after a demo reset it says to connect again.
- [ ] A judge can link the bot from a phone and send /numbers.
- [ ] The storyboard scenes this serves (judge quick-start (link Telegram), scene 2 and 8 run on the linked bot) can be played on a Vercel preview.

<details><summary>Planning prompt</summary>

````text
You are working on LedgerGuard, in this repository. It turns a small business's bills into accountant-ready records and follows every GST discrepancy to human sign-off. It prepares and flags; it never files. The backend is FastAPI in backend/ (deployed on Render); the web app is Next.js in web/ (deployed on Vercel). The demo uses one synthetic business, id sri-murugan, with people ramesh (owner), lakshmi (bookkeeper) and prakash (CA), chosen by the X-Person-Id header.

Task F-13: Connections: the Connect Telegram card
Storyboard scenes: judge quick-start (link Telegram), scene 2 and 8 run on the linked bot
Why: The Telegram bot is built but cannot be connected from the web.
Done when:
- New route /connections with only the Connect Telegram card (the WhatsApp, GSTIN-consent and Coming cards are F-22, later).
- The card shows only if GET /api/me/channels lists telegram in available; Connect calls POST /api/me/channels/telegram/link and opens deepLink (valid 10 minutes, one use); once linked it shows Connected and Disconnect (DELETE /api/me/channels/telegram).
- Labelled sample data: the chat shows the demo business only; after a demo reset it says to connect again.
- A judge can link the bot from a phone and send /numbers.
- The storyboard scenes this serves (judge quick-start (link Telegram), scene 2 and 8 run on the linked bot) can be played on a Vercel preview.

This depends on: F-01 "Swap foundation: the web reads the live snapshot". Check in the code and git log that they are merged into main; if not, say so before planning further.

Read these first:
- AGENTS.md (its rules override anything else)
- docs/demo/storyboard.md (the 3-minute demo this work serves)
- docs/plans/S3-frontend-app.md (section 3.6)
- docs/handoff/frontend-team.md (Connect Telegram)
- web/src/lib/story/types.ts (MyChannels, ChannelLinkCode)
- rulepacks/ops/ops.gstin_verification.v2.yaml

Then write a short plan to docs/plans/S3-F-13-connections-the-connect-telegram-card.md, using the headings in docs/plans/_TEMPLATE.md: goal, scenarios covered, contracts touched, steps (with the files and the test or check that proves each), out of scope, risks and open questions. Check the code before assuming an endpoint or field exists. Name any new dependency and why it is needed.

Do not write any code yet. Show me the plan and wait for my approval.
````

</details>

<details><summary>Starting prompt (after the plan is approved)</summary>

````text
You are working on LedgerGuard, in this repository. It turns a small business's bills into accountant-ready records and follows every GST discrepancy to human sign-off. It prepares and flags; it never files. The backend is FastAPI in backend/ (deployed on Render); the web app is Next.js in web/ (deployed on Vercel). The demo uses one synthetic business, id sri-murugan, with people ramesh (owner), lakshmi (bookkeeper) and prakash (CA), chosen by the X-Person-Id header.

The plan in docs/plans/S3-F-13-connections-the-connect-telegram-card.md is approved. Build it.

Task F-13: Connections: the Connect Telegram card
Storyboard scenes: judge quick-start (link Telegram), scene 2 and 8 run on the linked bot
Why: The Telegram bot is built but cannot be connected from the web.
Done when:
- New route /connections with only the Connect Telegram card (the WhatsApp, GSTIN-consent and Coming cards are F-22, later).
- The card shows only if GET /api/me/channels lists telegram in available; Connect calls POST /api/me/channels/telegram/link and opens deepLink (valid 10 minutes, one use); once linked it shows Connected and Disconnect (DELETE /api/me/channels/telegram).
- Labelled sample data: the chat shows the demo business only; after a demo reset it says to connect again.
- A judge can link the bot from a phone and send /numbers.
- The storyboard scenes this serves (judge quick-start (link Telegram), scene 2 and 8 run on the linked bot) can be played on a Vercel preview.

Read AGENTS.md, docs/demo/storyboard.md and docs/plans/S3-F-13-connections-the-connect-telegram-card.md first. Run `git fetch`, then create the branch feat/F-13-connections-the-connect-telegram-card from origin/main.

Rules:
- Follow AGENTS.md. Rules decide pass/fail, never a model; the browser never does money arithmetic; anything that leaves the app needs a person's recorded OK; never state ITC eligibility.
- If an API model or schema changes, change web/src/lib/story/types.ts in the same PR (backend/tests/test_s2_contract.py fails otherwise), and run `just types` if the generated types change.
- No secrets in code, logs or chat. Never read or print .env files; .env.example lists the variable names.
- Synthetic data only: no real bills, people or GSTINs.
- No English mid-flow on Tamil, Kannada or Hindi screens. Mark new wording in those languages NEEDS NATIVE REVIEW.
- Ask before adding a dependency.
- CI must be green. For web changes run `npm run lint` and `npm run build` in web/. For backend changes run `just test` and `just lint`.

Commit, push, and open a pull request titled "F-13: Connections: the Connect Telegram card" that says what changed, how you checked it (for screens: on the Vercel preview, at phone and desktop width) and what is left. Do not merge it.
````

</details>

### F-17: Demo date stepper and reset on the live API

**Owner:** Person 2 · **Size:** S · **Milestone:** Prototype · **Depends on:** F-01  
**Storyboard scenes:** 3, 5, 7 (9 Dec, 14 Dec, 14 Jan)  
**Labels:** `lane:C`, `enhancement` · **Plan file:** `docs/plans/S3-F-17-demo-date-stepper-and-reset.md`

**Why:** The demo walks one month; stepping the date is how the agents' work appears.

**Acceptance criteria**
- [ ] The Demo menu's dates (9, 10, 11, 14, 20 Dec, 14 Jan) drive as_of on every read and write.
- [ ] Reset calls POST /api/businesses/{id}/demo/reset and switches to the returned businessId; 410 offers Reload.
- [ ] Shown only when Me.demo and business.sample are true.
- [ ] While a step runs the screen says Kaaval is catching up.
- [ ] The storyboard scenes this serves (3, 5, 7 (9 Dec, 14 Dec, 14 Jan)) can be played on a Vercel preview.

<details><summary>Planning prompt</summary>

````text
You are working on LedgerGuard, in this repository. It turns a small business's bills into accountant-ready records and follows every GST discrepancy to human sign-off. It prepares and flags; it never files. The backend is FastAPI in backend/ (deployed on Render); the web app is Next.js in web/ (deployed on Vercel). The demo uses one synthetic business, id sri-murugan, with people ramesh (owner), lakshmi (bookkeeper) and prakash (CA), chosen by the X-Person-Id header.

Task F-17: Demo date stepper and reset on the live API
Storyboard scenes: 3, 5, 7 (9 Dec, 14 Dec, 14 Jan)
Why: The demo walks one month; stepping the date is how the agents' work appears.
Done when:
- The Demo menu's dates (9, 10, 11, 14, 20 Dec, 14 Jan) drive as_of on every read and write.
- Reset calls POST /api/businesses/{id}/demo/reset and switches to the returned businessId; 410 offers Reload.
- Shown only when Me.demo and business.sample are true.
- While a step runs the screen says Kaaval is catching up.
- The storyboard scenes this serves (3, 5, 7 (9 Dec, 14 Dec, 14 Jan)) can be played on a Vercel preview.

This depends on: F-01 "Swap foundation: the web reads the live snapshot". Check in the code and git log that they are merged into main; if not, say so before planning further.

Read these first:
- AGENTS.md (its rules override anything else)
- docs/demo/storyboard.md (the 3-minute demo this work serves)
- docs/plans/S3-frontend-app.md (section 3.10)
- web/src/components/demo/DemoLayer.tsx
- web/src/lib/demo/demo.ts
- docs/howto/demo-data.md

Then write a short plan to docs/plans/S3-F-17-demo-date-stepper-and-reset.md, using the headings in docs/plans/_TEMPLATE.md: goal, scenarios covered, contracts touched, steps (with the files and the test or check that proves each), out of scope, risks and open questions. Check the code before assuming an endpoint or field exists. Name any new dependency and why it is needed.

Do not write any code yet. Show me the plan and wait for my approval.
````

</details>

<details><summary>Starting prompt (after the plan is approved)</summary>

````text
You are working on LedgerGuard, in this repository. It turns a small business's bills into accountant-ready records and follows every GST discrepancy to human sign-off. It prepares and flags; it never files. The backend is FastAPI in backend/ (deployed on Render); the web app is Next.js in web/ (deployed on Vercel). The demo uses one synthetic business, id sri-murugan, with people ramesh (owner), lakshmi (bookkeeper) and prakash (CA), chosen by the X-Person-Id header.

The plan in docs/plans/S3-F-17-demo-date-stepper-and-reset.md is approved. Build it.

Task F-17: Demo date stepper and reset on the live API
Storyboard scenes: 3, 5, 7 (9 Dec, 14 Dec, 14 Jan)
Why: The demo walks one month; stepping the date is how the agents' work appears.
Done when:
- The Demo menu's dates (9, 10, 11, 14, 20 Dec, 14 Jan) drive as_of on every read and write.
- Reset calls POST /api/businesses/{id}/demo/reset and switches to the returned businessId; 410 offers Reload.
- Shown only when Me.demo and business.sample are true.
- While a step runs the screen says Kaaval is catching up.
- The storyboard scenes this serves (3, 5, 7 (9 Dec, 14 Dec, 14 Jan)) can be played on a Vercel preview.

Read AGENTS.md, docs/demo/storyboard.md and docs/plans/S3-F-17-demo-date-stepper-and-reset.md first. Run `git fetch`, then create the branch feat/F-17-demo-date-stepper-and-reset from origin/main.

Rules:
- Follow AGENTS.md. Rules decide pass/fail, never a model; the browser never does money arithmetic; anything that leaves the app needs a person's recorded OK; never state ITC eligibility.
- If an API model or schema changes, change web/src/lib/story/types.ts in the same PR (backend/tests/test_s2_contract.py fails otherwise), and run `just types` if the generated types change.
- No secrets in code, logs or chat. Never read or print .env files; .env.example lists the variable names.
- Synthetic data only: no real bills, people or GSTINs.
- No English mid-flow on Tamil, Kannada or Hindi screens. Mark new wording in those languages NEEDS NATIVE REVIEW.
- Ask before adding a dependency.
- CI must be green. For web changes run `npm run lint` and `npm run build` in web/. For backend changes run `just test` and `just lint`.

Commit, push, and open a pull request titled "F-17: Demo date stepper and reset on the live API" that says what changed, how you checked it (for screens: on the Vercel preview, at phone and desktop width) and what is left. Do not merge it.
````

</details>

## Later

Not created as issues now. Order when picked up: B-07 then B-19 (real sign-in) before any real data; B-04 then F-19 (voice); B-05 then F-21 (WhatsApp).

| ID | GitHub | Title | Why |
|---|---|---|---|
| F-05 | — | Ask Kaaval screen (typed) | It is the most visible AI in the demo, and the API is already built. |
| F-07 | — | Uploads on the live API, with the practice-upload label | Judges will try their own photo; it has to work and say honestly that it doesn't change the sample month. |
| F-09 | — | Bookkeeper desk: the A-117 GSTIN follow-up, candidate matches, uploads | The corrected-bill request cannot be drafted until the bookkeeper confirms the GSTIN problem, and unclear matches need a person. |
| F-11 | — | Onboarding 1: mobile and OTP, GST certificate, GSTIN check with consent | A new owner has to get in without typing much, and must agree before their GSTIN is sent to a lookup service. |
| F-12 | — | Onboarding 2: optional Udyam, three data paths, invites | The product works with or without past data, and the bookkeeper and CA need a way in. |
| F-14 | — | Settings: language per person, voice on or off | Each person keeps their own language, and it must never flip mid-flow. |
| F-15 | — | Agents screen from /api/agents | Shows who does what and what no agent can ever do. |
| F-16 | — | Audit verify view | A visible check that the record wasn't edited. |
| F-19 | — | Voice questions to Ask Kaaval and read-out through the backend | Hands-free use at the shop counter. |
| F-20 | — | Speaker button: read out the four numbers and what needs me | Many owners would rather hear it than read it. |
| F-21 | — | WhatsApp consent and send in the web app | The screens for the WhatsApp layer. |
| F-22 | — | Connections: WhatsApp, GSTIN lookup consent and 'Coming' cards | The rest of the connections screen, cut from the prototype. |
| F-23 | — | CA workspace: closing other cases, rule approvals, case notes, full passport | The rest of the CA workspace, cut from the prototype. |
| B-01 | — | Let the web reach the upload routes for the sample business | The /documents routes need a numeric client_id. The web knows the sample business only by its slug, and a demo reset changes the number, so uploads can't target it. |
| B-02 | — | Apply native-review fixes and turn on Tamil, Kannada and Hindi live drafts | All ta, kn and hi wording is an unreviewed draft, so those languages only get fixed templates. Needs a native speaker's notes for each language: if you don't have them, ask for them and stop. |
| B-03 | — | Switch on keep-warm for judging and check the demo | The free server sleeps after 15 minutes; the first judge would wait about a minute. |
| B-04 | — | Sarvam speech-to-text and text-to-speech: Telegram voice notes and web endpoints | Voice is how many owners would use this (NS-27, RQ-23). |
| B-05 | — | WhatsApp 7b: thin Cloud API layer with consent, approval and replies as evidence | Owners live in WhatsApp. On hold until a Meta test number and an approved message template exist. |
| B-06 | #34 | NS-24: a composition bill of supply is NOT_APPLICABLE for tax rules | A bill that charges no tax by law currently reads as UNCERTAIN, as if something were wrong. |
| B-07 | — | Per-person demo copies | Everyone shares one sample business, so one visitor's approvals and resets change what another sees. |
| B-08 | — | Link a supplier's revised invoice or credit note to a rate case (NS-08) | A rate case can only be closed by the CA accepting the printed rate; nothing can attach the corrected document. |
| B-09 | — | Show the value-mismatch and wrong-GSTIN cases on screen | VALUE_MISMATCH and the A-117 GSTIN case exist in the database but are left out of the snapshot. |
| B-10 | — | Split or merged invoices and unmatched credit notes (NS-01, NS-05) | Suppliers split invoices and issue credit notes; today credit-note rows are stored and not matched. |
| B-11 | — | Agent loop gaps: draft after the kill switch, more Undo, tile-rule routing | Three known gaps in the agent loop from S2. |
| B-12 | — | Schedule the daily agent tick | Nothing calls POST /api/agent-runs/tick, so a real month would not advance by itself. |
| B-13 | — | Stronger draft checks: swapped values and made-up names | Two real values swapped in a supplier draft can pass the check, and a made-up name in Indic script is not caught. |
| B-14 | — | Kaaval model planner | The month's plan comes from a fixed schedule; a planner could choose which cases to work first. |
| B-15 | — | E-invoice signed QR verification | It would confirm an invoice is registered, but no official production public key had been found. |
| B-16 | — | Confirm the outside services live: GSTIN providers and Lyzr data terms | No call to either GSTIN provider has been made with a real key, and Lyzr's data terms are unknown, so Lyzr is used for sample data only. |
| B-17 | #25 | Contract and database follow-ups from the PR #24 review | Gaps in the first contracts that grow riskier once real data arrives. Rule-pack immutability from this list is already done (PR 11). |
| B-18 | #26 | GSP test-environment adapter for GSTR-2B and GSTIN search | Shows the path from uploaded files to a real data provider, with test data only. |
| B-19 | — | Real sign-in | The demo header is not a password, so no real business can use the app. |
| B-20 | — | Read the GST registration certificate for onboarding | Onboarding only simulates reading the certificate. |

### Full text of the later items

### F-05: Ask Kaaval screen (typed)

**Owner:** Person 1 · **Size:** M · **Milestone:** Later · **Depends on:** F-01  
**Labels:** `lane:C`, `enhancement` · **Plan file:** `docs/plans/S3-F-05-ask-kaaval-screen-typed.md`

**Why:** It is the most visible AI in the demo, and the API is already built.

**Acceptance criteria**
- [ ] New route /ask (sheet on phone, side panel on desktop) posts POST /api/businesses/sri-murugan/ask {question, lang}.
- [ ] Every answer shows AI-written or Standard wording (aiWritten.fallback) with its facts, cited ones marked.
- [ ] A refusal (refused.reason) shows a kind message in the person's language and 'Ask your CA'.
- [ ] Three suggested questions as chips; 429 and kill-switch states handled.

<details><summary>Planning prompt</summary>

````text
You are working on LedgerGuard, in this repository. It turns a small business's bills into accountant-ready records and follows every GST discrepancy to human sign-off. It prepares and flags; it never files. The backend is FastAPI in backend/ (deployed on Render); the web app is Next.js in web/ (deployed on Vercel). The demo uses one synthetic business, id sri-murugan, with people ramesh (owner), lakshmi (bookkeeper) and prakash (CA), chosen by the X-Person-Id header.

Task F-05: Ask Kaaval screen (typed)
Why: It is the most visible AI in the demo, and the API is already built.
Done when:
- New route /ask (sheet on phone, side panel on desktop) posts POST /api/businesses/sri-murugan/ask {question, lang}.
- Every answer shows AI-written or Standard wording (aiWritten.fallback) with its facts, cited ones marked.
- A refusal (refused.reason) shows a kind message in the person's language and 'Ask your CA'.
- Three suggested questions as chips; 429 and kill-switch states handled.

This depends on: F-01 "Swap foundation: the web reads the live snapshot". Check in the code and git log that they are merged into main; if not, say so before planning further.

Read these first:
- AGENTS.md (its rules override anything else)
- docs/plans/S3-frontend-app.md (section 3.1, O-5)
- web/src/lib/story/types.ts (AskIn, Answer, AiWritten)
- backend/app/api/ask_routes.py

Then write a short plan to docs/plans/S3-F-05-ask-kaaval-screen-typed.md, using the headings in docs/plans/_TEMPLATE.md: goal, scenarios covered, contracts touched, steps (with the files and the test or check that proves each), out of scope, risks and open questions. Check the code before assuming an endpoint or field exists. Name any new dependency and why it is needed.

Do not write any code yet. Show me the plan and wait for my approval.
````

</details>

<details><summary>Starting prompt (after the plan is approved)</summary>

````text
You are working on LedgerGuard, in this repository. It turns a small business's bills into accountant-ready records and follows every GST discrepancy to human sign-off. It prepares and flags; it never files. The backend is FastAPI in backend/ (deployed on Render); the web app is Next.js in web/ (deployed on Vercel). The demo uses one synthetic business, id sri-murugan, with people ramesh (owner), lakshmi (bookkeeper) and prakash (CA), chosen by the X-Person-Id header.

The plan in docs/plans/S3-F-05-ask-kaaval-screen-typed.md is approved. Build it.

Task F-05: Ask Kaaval screen (typed)
Why: It is the most visible AI in the demo, and the API is already built.
Done when:
- New route /ask (sheet on phone, side panel on desktop) posts POST /api/businesses/sri-murugan/ask {question, lang}.
- Every answer shows AI-written or Standard wording (aiWritten.fallback) with its facts, cited ones marked.
- A refusal (refused.reason) shows a kind message in the person's language and 'Ask your CA'.
- Three suggested questions as chips; 429 and kill-switch states handled.

Read AGENTS.md and docs/plans/S3-F-05-ask-kaaval-screen-typed.md first. Run `git fetch`, then create the branch feat/F-05-ask-kaaval-screen-typed from origin/main.

Rules:
- Follow AGENTS.md. Rules decide pass/fail, never a model; the browser never does money arithmetic; anything that leaves the app needs a person's recorded OK; never state ITC eligibility.
- If an API model or schema changes, change web/src/lib/story/types.ts in the same PR (backend/tests/test_s2_contract.py fails otherwise), and run `just types` if the generated types change.
- No secrets in code, logs or chat. Never read or print .env files; .env.example lists the variable names.
- Synthetic data only: no real bills, people or GSTINs.
- No English mid-flow on Tamil, Kannada or Hindi screens. Mark new wording in those languages NEEDS NATIVE REVIEW.
- Ask before adding a dependency.
- CI must be green. For web changes run `npm run lint` and `npm run build` in web/. For backend changes run `just test` and `just lint`.

Commit, push, and open a pull request titled "F-05: Ask Kaaval screen (typed)" that says what changed, how you checked it (for screens: on the Vercel preview, at phone and desktop width) and what is left. Do not merge it.
````

</details>

### F-07: Uploads on the live API, with the practice-upload label

**Owner:** Person 1 · **Size:** M · **Milestone:** Later · **Depends on:** F-01, B-01  
**Labels:** `lane:C`, `enhancement` · **Plan file:** `docs/plans/S3-F-07-uploads-on-the-live-api.md`

**Why:** Judges will try their own photo; it has to work and say honestly that it doesn't change the sample month.

**Acceptance criteria**
- [ ] /capture, /upload and /bills upload to the sample business, process, and show fields and check results.
- [ ] A visitor's upload is labelled 'Practice upload: read and checked, not counted in this month'.
- [ ] States: still reading; stored and read later (kill switch); not a bill; low-confidence field asked.
- [ ] Bill images load from imageUrl; on 410 the snapshot is reloaded. The sms-* bills, which have no page under web/public/sample-bills, show 'No image' or get a synthetic page.
- [ ] Corrections make new evidence; the original is never replaced.

<details><summary>Planning prompt</summary>

````text
You are working on LedgerGuard, in this repository. It turns a small business's bills into accountant-ready records and follows every GST discrepancy to human sign-off. It prepares and flags; it never files. The backend is FastAPI in backend/ (deployed on Render); the web app is Next.js in web/ (deployed on Vercel). The demo uses one synthetic business, id sri-murugan, with people ramesh (owner), lakshmi (bookkeeper) and prakash (CA), chosen by the X-Person-Id header.

Task F-07: Uploads on the live API, with the practice-upload label
Why: Judges will try their own photo; it has to work and say honestly that it doesn't change the sample month.
Done when:
- /capture, /upload and /bills upload to the sample business, process, and show fields and check results.
- A visitor's upload is labelled 'Practice upload: read and checked, not counted in this month'.
- States: still reading; stored and read later (kill switch); not a bill; low-confidence field asked.
- Bill images load from imageUrl; on 410 the snapshot is reloaded. The sms-* bills, which have no page under web/public/sample-bills, show 'No image' or get a synthetic page.
- Corrections make new evidence; the original is never replaced.

This depends on: F-01 "Swap foundation: the web reads the live snapshot"; B-01 "Let the web reach the upload routes for the sample business". Check in the code and git log that they are merged into main; if not, say so before planning further.

Read these first:
- AGENTS.md (its rules override anything else)
- docs/plans/S3-frontend-app.md (section 3.1, O-4)
- web/src/lib/api/documents.ts
- web/src/components/UploadClient.tsx
- docs/adr/0005-practice-uploads.md
- docs/permissions.md

Then write a short plan to docs/plans/S3-F-07-uploads-on-the-live-api.md, using the headings in docs/plans/_TEMPLATE.md: goal, scenarios covered, contracts touched, steps (with the files and the test or check that proves each), out of scope, risks and open questions. Check the code before assuming an endpoint or field exists. Name any new dependency and why it is needed.

Do not write any code yet. Show me the plan and wait for my approval.
````

</details>

<details><summary>Starting prompt (after the plan is approved)</summary>

````text
You are working on LedgerGuard, in this repository. It turns a small business's bills into accountant-ready records and follows every GST discrepancy to human sign-off. It prepares and flags; it never files. The backend is FastAPI in backend/ (deployed on Render); the web app is Next.js in web/ (deployed on Vercel). The demo uses one synthetic business, id sri-murugan, with people ramesh (owner), lakshmi (bookkeeper) and prakash (CA), chosen by the X-Person-Id header.

The plan in docs/plans/S3-F-07-uploads-on-the-live-api.md is approved. Build it.

Task F-07: Uploads on the live API, with the practice-upload label
Why: Judges will try their own photo; it has to work and say honestly that it doesn't change the sample month.
Done when:
- /capture, /upload and /bills upload to the sample business, process, and show fields and check results.
- A visitor's upload is labelled 'Practice upload: read and checked, not counted in this month'.
- States: still reading; stored and read later (kill switch); not a bill; low-confidence field asked.
- Bill images load from imageUrl; on 410 the snapshot is reloaded. The sms-* bills, which have no page under web/public/sample-bills, show 'No image' or get a synthetic page.
- Corrections make new evidence; the original is never replaced.

Read AGENTS.md and docs/plans/S3-F-07-uploads-on-the-live-api.md first. Run `git fetch`, then create the branch feat/F-07-uploads-on-the-live-api from origin/main.

Rules:
- Follow AGENTS.md. Rules decide pass/fail, never a model; the browser never does money arithmetic; anything that leaves the app needs a person's recorded OK; never state ITC eligibility.
- If an API model or schema changes, change web/src/lib/story/types.ts in the same PR (backend/tests/test_s2_contract.py fails otherwise), and run `just types` if the generated types change.
- No secrets in code, logs or chat. Never read or print .env files; .env.example lists the variable names.
- Synthetic data only: no real bills, people or GSTINs.
- No English mid-flow on Tamil, Kannada or Hindi screens. Mark new wording in those languages NEEDS NATIVE REVIEW.
- Ask before adding a dependency.
- CI must be green. For web changes run `npm run lint` and `npm run build` in web/. For backend changes run `just test` and `just lint`.

Commit, push, and open a pull request titled "F-07: Uploads on the live API, with the practice-upload label" that says what changed, how you checked it (for screens: on the Vercel preview, at phone and desktop width) and what is left. Do not merge it.
````

</details>

### F-09: Bookkeeper desk: the A-117 GSTIN follow-up, candidate matches, uploads

**Owner:** Person 2 · **Size:** L · **Milestone:** Later · **Depends on:** F-01  
**Labels:** `lane:C`, `enhancement` · **Plan file:** `docs/plans/S3-F-09-bookkeeper-desk-the-a-117.md`

**Why:** The corrected-bill request cannot be drafted until the bookkeeper confirms the GSTIN problem, and unclear matches need a person.

**Acceptance criteria**
- [ ] /desk is a work queue: questions, portal steps, files to upload; empty state 'Done for today'.
- [ ] A-117: the confirm_reading question on bill hosur-007, field supplier_gstin, with printed_wrong and read_wrong (read_wrong takes the right GSTIN), answered with capture_corrected.
- [ ] Only after printed_wrong does the owner see the corrected-bill request.
- [ ] Candidate matches (confirm_match) show bill and government record side by side with two big answers (capture_corrected, field return_record:<id>), then the rule offer that follows.
- [ ] portal_action_recorded is offered only after the owner decided on the unknown record.
- [ ] The uploads list says SAMPLE or uploaded, who and when; import uses POST /api/businesses/{id}/imports; a refused file shows the importer's reason.
- [ ] Kill switch: the answer is recorded and the screen says no draft will follow.

<details><summary>Planning prompt</summary>

````text
You are working on LedgerGuard, in this repository. It turns a small business's bills into accountant-ready records and follows every GST discrepancy to human sign-off. It prepares and flags; it never files. The backend is FastAPI in backend/ (deployed on Render); the web app is Next.js in web/ (deployed on Vercel). The demo uses one synthetic business, id sri-murugan, with people ramesh (owner), lakshmi (bookkeeper) and prakash (CA), chosen by the X-Person-Id header.

Task F-09: Bookkeeper desk: the A-117 GSTIN follow-up, candidate matches, uploads
Why: The corrected-bill request cannot be drafted until the bookkeeper confirms the GSTIN problem, and unclear matches need a person.
Done when:
- /desk is a work queue: questions, portal steps, files to upload; empty state 'Done for today'.
- A-117: the confirm_reading question on bill hosur-007, field supplier_gstin, with printed_wrong and read_wrong (read_wrong takes the right GSTIN), answered with capture_corrected.
- Only after printed_wrong does the owner see the corrected-bill request.
- Candidate matches (confirm_match) show bill and government record side by side with two big answers (capture_corrected, field return_record:<id>), then the rule offer that follows.
- portal_action_recorded is offered only after the owner decided on the unknown record.
- The uploads list says SAMPLE or uploaded, who and when; import uses POST /api/businesses/{id}/imports; a refused file shows the importer's reason.
- Kill switch: the answer is recorded and the screen says no draft will follow.

This depends on: F-01 "Swap foundation: the web reads the live snapshot". Check in the code and git log that they are merged into main; if not, say so before planning further.

Read these first:
- AGENTS.md (its rules override anything else)
- docs/plans/S3-frontend-app.md (section 3.2)
- docs/plans/S2-backend-for-mock-v3.md (PR 5 plan, 5b: A-117; PR 6 plan)
- web/src/lib/story/types.ts
- web/src/components/story/UploadsScreen.tsx
- web/src/components/story/DeskShell.tsx

Then write a short plan to docs/plans/S3-F-09-bookkeeper-desk-the-a-117.md, using the headings in docs/plans/_TEMPLATE.md: goal, scenarios covered, contracts touched, steps (with the files and the test or check that proves each), out of scope, risks and open questions. Check the code before assuming an endpoint or field exists. Name any new dependency and why it is needed.

Do not write any code yet. Show me the plan and wait for my approval.
````

</details>

<details><summary>Starting prompt (after the plan is approved)</summary>

````text
You are working on LedgerGuard, in this repository. It turns a small business's bills into accountant-ready records and follows every GST discrepancy to human sign-off. It prepares and flags; it never files. The backend is FastAPI in backend/ (deployed on Render); the web app is Next.js in web/ (deployed on Vercel). The demo uses one synthetic business, id sri-murugan, with people ramesh (owner), lakshmi (bookkeeper) and prakash (CA), chosen by the X-Person-Id header.

The plan in docs/plans/S3-F-09-bookkeeper-desk-the-a-117.md is approved. Build it.

Task F-09: Bookkeeper desk: the A-117 GSTIN follow-up, candidate matches, uploads
Why: The corrected-bill request cannot be drafted until the bookkeeper confirms the GSTIN problem, and unclear matches need a person.
Done when:
- /desk is a work queue: questions, portal steps, files to upload; empty state 'Done for today'.
- A-117: the confirm_reading question on bill hosur-007, field supplier_gstin, with printed_wrong and read_wrong (read_wrong takes the right GSTIN), answered with capture_corrected.
- Only after printed_wrong does the owner see the corrected-bill request.
- Candidate matches (confirm_match) show bill and government record side by side with two big answers (capture_corrected, field return_record:<id>), then the rule offer that follows.
- portal_action_recorded is offered only after the owner decided on the unknown record.
- The uploads list says SAMPLE or uploaded, who and when; import uses POST /api/businesses/{id}/imports; a refused file shows the importer's reason.
- Kill switch: the answer is recorded and the screen says no draft will follow.

Read AGENTS.md and docs/plans/S3-F-09-bookkeeper-desk-the-a-117.md first. Run `git fetch`, then create the branch feat/F-09-bookkeeper-desk-the-a-117 from origin/main.

Rules:
- Follow AGENTS.md. Rules decide pass/fail, never a model; the browser never does money arithmetic; anything that leaves the app needs a person's recorded OK; never state ITC eligibility.
- If an API model or schema changes, change web/src/lib/story/types.ts in the same PR (backend/tests/test_s2_contract.py fails otherwise), and run `just types` if the generated types change.
- No secrets in code, logs or chat. Never read or print .env files; .env.example lists the variable names.
- Synthetic data only: no real bills, people or GSTINs.
- No English mid-flow on Tamil, Kannada or Hindi screens. Mark new wording in those languages NEEDS NATIVE REVIEW.
- Ask before adding a dependency.
- CI must be green. For web changes run `npm run lint` and `npm run build` in web/. For backend changes run `just test` and `just lint`.

Commit, push, and open a pull request titled "F-09: Bookkeeper desk: the A-117 GSTIN follow-up, candidate matches, uploads" that says what changed, how you checked it (for screens: on the Vercel preview, at phone and desktop width) and what is left. Do not merge it.
````

</details>

### F-11: Onboarding 1: mobile and OTP, GST certificate, GSTIN check with consent

**Owner:** Person 2 · **Size:** M · **Milestone:** Later · **Depends on:** F-01  
**Labels:** `lane:C`, `enhancement` · **Plan file:** `docs/plans/S3-F-11-onboarding-1-mobile-and-otp.md`

**Why:** A new owner has to get in without typing much, and must agree before their GSTIN is sent to a lookup service.

**Acceptance criteria**
- [ ] New route /welcome: mobile and OTP (simulated, labelled, code shown on screen).
- [ ] GST registration certificate step with a synthetic image stamped SAMPLE; fields confirmed one by one (reading is simulated and labelled).
- [ ] The GSTIN step calls POST /api/gstin/check with subject own_business; on reason consent_needed it shows consentNotice.text and calls again with its id.
- [ ] The live / test / offline label is shown; a check-digit mismatch says 'please look again'.
- [ ] Never asks for Aadhaar or a portal password; resumes at the same step; four languages.

<details><summary>Planning prompt</summary>

````text
You are working on LedgerGuard, in this repository. It turns a small business's bills into accountant-ready records and follows every GST discrepancy to human sign-off. It prepares and flags; it never files. The backend is FastAPI in backend/ (deployed on Render); the web app is Next.js in web/ (deployed on Vercel). The demo uses one synthetic business, id sri-murugan, with people ramesh (owner), lakshmi (bookkeeper) and prakash (CA), chosen by the X-Person-Id header.

Task F-11: Onboarding 1: mobile and OTP, GST certificate, GSTIN check with consent
Why: A new owner has to get in without typing much, and must agree before their GSTIN is sent to a lookup service.
Done when:
- New route /welcome: mobile and OTP (simulated, labelled, code shown on screen).
- GST registration certificate step with a synthetic image stamped SAMPLE; fields confirmed one by one (reading is simulated and labelled).
- The GSTIN step calls POST /api/gstin/check with subject own_business; on reason consent_needed it shows consentNotice.text and calls again with its id.
- The live / test / offline label is shown; a check-digit mismatch says 'please look again'.
- Never asks for Aadhaar or a portal password; resumes at the same step; four languages.

This depends on: F-01 "Swap foundation: the web reads the live snapshot". Check in the code and git log that they are merged into main; if not, say so before planning further.

Read these first:
- AGENTS.md (its rules override anything else)
- docs/plans/S3-frontend-app.md (section 3.5)
- backend/app/api/models/gstin.py
- docs/plans/S2-live-data.md
- web/src/components/session/StartScreen.tsx

Then write a short plan to docs/plans/S3-F-11-onboarding-1-mobile-and-otp.md, using the headings in docs/plans/_TEMPLATE.md: goal, scenarios covered, contracts touched, steps (with the files and the test or check that proves each), out of scope, risks and open questions. Check the code before assuming an endpoint or field exists. Name any new dependency and why it is needed.

Do not write any code yet. Show me the plan and wait for my approval.
````

</details>

<details><summary>Starting prompt (after the plan is approved)</summary>

````text
You are working on LedgerGuard, in this repository. It turns a small business's bills into accountant-ready records and follows every GST discrepancy to human sign-off. It prepares and flags; it never files. The backend is FastAPI in backend/ (deployed on Render); the web app is Next.js in web/ (deployed on Vercel). The demo uses one synthetic business, id sri-murugan, with people ramesh (owner), lakshmi (bookkeeper) and prakash (CA), chosen by the X-Person-Id header.

The plan in docs/plans/S3-F-11-onboarding-1-mobile-and-otp.md is approved. Build it.

Task F-11: Onboarding 1: mobile and OTP, GST certificate, GSTIN check with consent
Why: A new owner has to get in without typing much, and must agree before their GSTIN is sent to a lookup service.
Done when:
- New route /welcome: mobile and OTP (simulated, labelled, code shown on screen).
- GST registration certificate step with a synthetic image stamped SAMPLE; fields confirmed one by one (reading is simulated and labelled).
- The GSTIN step calls POST /api/gstin/check with subject own_business; on reason consent_needed it shows consentNotice.text and calls again with its id.
- The live / test / offline label is shown; a check-digit mismatch says 'please look again'.
- Never asks for Aadhaar or a portal password; resumes at the same step; four languages.

Read AGENTS.md and docs/plans/S3-F-11-onboarding-1-mobile-and-otp.md first. Run `git fetch`, then create the branch feat/F-11-onboarding-1-mobile-and-otp from origin/main.

Rules:
- Follow AGENTS.md. Rules decide pass/fail, never a model; the browser never does money arithmetic; anything that leaves the app needs a person's recorded OK; never state ITC eligibility.
- If an API model or schema changes, change web/src/lib/story/types.ts in the same PR (backend/tests/test_s2_contract.py fails otherwise), and run `just types` if the generated types change.
- No secrets in code, logs or chat. Never read or print .env files; .env.example lists the variable names.
- Synthetic data only: no real bills, people or GSTINs.
- No English mid-flow on Tamil, Kannada or Hindi screens. Mark new wording in those languages NEEDS NATIVE REVIEW.
- Ask before adding a dependency.
- CI must be green. For web changes run `npm run lint` and `npm run build` in web/. For backend changes run `just test` and `just lint`.

Commit, push, and open a pull request titled "F-11: Onboarding 1: mobile and OTP, GST certificate, GSTIN check with consent" that says what changed, how you checked it (for screens: on the Vercel preview, at phone and desktop width) and what is left. Do not merge it.
````

</details>

### F-12: Onboarding 2: optional Udyam, three data paths, invites

**Owner:** Person 2 · **Size:** M · **Milestone:** Later · **Depends on:** F-11  
**Labels:** `lane:C`, `enhancement` · **Plan file:** `docs/plans/S3-F-12-onboarding-2-optional-udyam-three.md`

**Why:** The product works with or without past data, and the bookkeeper and CA need a way in.

**Acceptance criteria**
- [ ] The Udyam step is optional and shows only what is printed on the (synthetic) certificate; no size thresholds.
- [ ] Three large choices: fresh start, I have history, through my CA; each says what happens next, labelled simulated.
- [ ] Invites open wa.me/?text= with a prefilled message and no number; the owner sends it.
- [ ] Ends on the sample business's home.

<details><summary>Planning prompt</summary>

````text
You are working on LedgerGuard, in this repository. It turns a small business's bills into accountant-ready records and follows every GST discrepancy to human sign-off. It prepares and flags; it never files. The backend is FastAPI in backend/ (deployed on Render); the web app is Next.js in web/ (deployed on Vercel). The demo uses one synthetic business, id sri-murugan, with people ramesh (owner), lakshmi (bookkeeper) and prakash (CA), chosen by the X-Person-Id header.

Task F-12: Onboarding 2: optional Udyam, three data paths, invites
Why: The product works with or without past data, and the bookkeeper and CA need a way in.
Done when:
- The Udyam step is optional and shows only what is printed on the (synthetic) certificate; no size thresholds.
- Three large choices: fresh start, I have history, through my CA; each says what happens next, labelled simulated.
- Invites open wa.me/?text= with a prefilled message and no number; the owner sends it.
- Ends on the sample business's home.

This depends on: F-11 "Onboarding 1: mobile and OTP, GST certificate, GSTIN check with consent". Check in the code and git log that they are merged into main; if not, say so before planning further.

Read these first:
- AGENTS.md (its rules override anything else)
- docs/plans/S3-frontend-app.md (section 3.5)
- docs/plans/S1-mock-v3.md (section 3, P5, and push-back 6)

Then write a short plan to docs/plans/S3-F-12-onboarding-2-optional-udyam-three.md, using the headings in docs/plans/_TEMPLATE.md: goal, scenarios covered, contracts touched, steps (with the files and the test or check that proves each), out of scope, risks and open questions. Check the code before assuming an endpoint or field exists. Name any new dependency and why it is needed.

Do not write any code yet. Show me the plan and wait for my approval.
````

</details>

<details><summary>Starting prompt (after the plan is approved)</summary>

````text
You are working on LedgerGuard, in this repository. It turns a small business's bills into accountant-ready records and follows every GST discrepancy to human sign-off. It prepares and flags; it never files. The backend is FastAPI in backend/ (deployed on Render); the web app is Next.js in web/ (deployed on Vercel). The demo uses one synthetic business, id sri-murugan, with people ramesh (owner), lakshmi (bookkeeper) and prakash (CA), chosen by the X-Person-Id header.

The plan in docs/plans/S3-F-12-onboarding-2-optional-udyam-three.md is approved. Build it.

Task F-12: Onboarding 2: optional Udyam, three data paths, invites
Why: The product works with or without past data, and the bookkeeper and CA need a way in.
Done when:
- The Udyam step is optional and shows only what is printed on the (synthetic) certificate; no size thresholds.
- Three large choices: fresh start, I have history, through my CA; each says what happens next, labelled simulated.
- Invites open wa.me/?text= with a prefilled message and no number; the owner sends it.
- Ends on the sample business's home.

Read AGENTS.md and docs/plans/S3-F-12-onboarding-2-optional-udyam-three.md first. Run `git fetch`, then create the branch feat/F-12-onboarding-2-optional-udyam-three from origin/main.

Rules:
- Follow AGENTS.md. Rules decide pass/fail, never a model; the browser never does money arithmetic; anything that leaves the app needs a person's recorded OK; never state ITC eligibility.
- If an API model or schema changes, change web/src/lib/story/types.ts in the same PR (backend/tests/test_s2_contract.py fails otherwise), and run `just types` if the generated types change.
- No secrets in code, logs or chat. Never read or print .env files; .env.example lists the variable names.
- Synthetic data only: no real bills, people or GSTINs.
- No English mid-flow on Tamil, Kannada or Hindi screens. Mark new wording in those languages NEEDS NATIVE REVIEW.
- Ask before adding a dependency.
- CI must be green. For web changes run `npm run lint` and `npm run build` in web/. For backend changes run `just test` and `just lint`.

Commit, push, and open a pull request titled "F-12: Onboarding 2: optional Udyam, three data paths, invites" that says what changed, how you checked it (for screens: on the Vercel preview, at phone and desktop width) and what is left. Do not merge it.
````

</details>

### F-14: Settings: language per person, voice on or off

**Owner:** Person 2 · **Size:** S · **Milestone:** Later · **Depends on:** F-01  
**Labels:** `lane:C`, `accessibility` · **Plan file:** `docs/plans/S3-F-14-settings-language-per-person-voice.md`

**Why:** Each person keeps their own language, and it must never flip mid-flow.

**Acceptance criteria**
- [ ] New route /settings.
- [ ] A language change calls PUT /api/me/prefs, applies at once, survives reload, role change and demo reset, and changes nobody else's.
- [ ] Voice on or off is remembered on the device; off means no speaker and no mic anywhere.

<details><summary>Planning prompt</summary>

````text
You are working on LedgerGuard, in this repository. It turns a small business's bills into accountant-ready records and follows every GST discrepancy to human sign-off. It prepares and flags; it never files. The backend is FastAPI in backend/ (deployed on Render); the web app is Next.js in web/ (deployed on Vercel). The demo uses one synthetic business, id sri-murugan, with people ramesh (owner), lakshmi (bookkeeper) and prakash (CA), chosen by the X-Person-Id header.

Task F-14: Settings: language per person, voice on or off
Why: Each person keeps their own language, and it must never flip mid-flow.
Done when:
- New route /settings.
- A language change calls PUT /api/me/prefs, applies at once, survives reload, role change and demo reset, and changes nobody else's.
- Voice on or off is remembered on the device; off means no speaker and no mic anywhere.

This depends on: F-01 "Swap foundation: the web reads the live snapshot". Check in the code and git log that they are merged into main; if not, say so before planning further.

Read these first:
- AGENTS.md (its rules override anything else)
- docs/plans/S3-frontend-app.md (sections 1 and 3.7)
- web/src/lib/session/session.ts
- web/src/components/LanguageSwitcher.tsx

Then write a short plan to docs/plans/S3-F-14-settings-language-per-person-voice.md, using the headings in docs/plans/_TEMPLATE.md: goal, scenarios covered, contracts touched, steps (with the files and the test or check that proves each), out of scope, risks and open questions. Check the code before assuming an endpoint or field exists. Name any new dependency and why it is needed.

Do not write any code yet. Show me the plan and wait for my approval.
````

</details>

<details><summary>Starting prompt (after the plan is approved)</summary>

````text
You are working on LedgerGuard, in this repository. It turns a small business's bills into accountant-ready records and follows every GST discrepancy to human sign-off. It prepares and flags; it never files. The backend is FastAPI in backend/ (deployed on Render); the web app is Next.js in web/ (deployed on Vercel). The demo uses one synthetic business, id sri-murugan, with people ramesh (owner), lakshmi (bookkeeper) and prakash (CA), chosen by the X-Person-Id header.

The plan in docs/plans/S3-F-14-settings-language-per-person-voice.md is approved. Build it.

Task F-14: Settings: language per person, voice on or off
Why: Each person keeps their own language, and it must never flip mid-flow.
Done when:
- New route /settings.
- A language change calls PUT /api/me/prefs, applies at once, survives reload, role change and demo reset, and changes nobody else's.
- Voice on or off is remembered on the device; off means no speaker and no mic anywhere.

Read AGENTS.md and docs/plans/S3-F-14-settings-language-per-person-voice.md first. Run `git fetch`, then create the branch feat/F-14-settings-language-per-person-voice from origin/main.

Rules:
- Follow AGENTS.md. Rules decide pass/fail, never a model; the browser never does money arithmetic; anything that leaves the app needs a person's recorded OK; never state ITC eligibility.
- If an API model or schema changes, change web/src/lib/story/types.ts in the same PR (backend/tests/test_s2_contract.py fails otherwise), and run `just types` if the generated types change.
- No secrets in code, logs or chat. Never read or print .env files; .env.example lists the variable names.
- Synthetic data only: no real bills, people or GSTINs.
- No English mid-flow on Tamil, Kannada or Hindi screens. Mark new wording in those languages NEEDS NATIVE REVIEW.
- Ask before adding a dependency.
- CI must be green. For web changes run `npm run lint` and `npm run build` in web/. For backend changes run `just test` and `just lint`.

Commit, push, and open a pull request titled "F-14: Settings: language per person, voice on or off" that says what changed, how you checked it (for screens: on the Vercel preview, at phone and desktop width) and what is left. Do not merge it.
````

</details>

### F-15: Agents screen from /api/agents

**Owner:** Person 2 · **Size:** S · **Milestone:** Later · **Depends on:** F-01  
**Labels:** `lane:C`, `enhancement` · **Plan file:** `docs/plans/S3-F-15-agents-screen-from-api-agents.md`

**Why:** Shows who does what and what no agent can ever do.

**Acceptance criteria**
- [ ] New route /agents lists the agents from GET /api/agents: translated name and job, tools grouped by toolKinds (looks / changes the app / reaches outside), maxLevel in plain words.
- [ ] Prompt ids and versions behind 'Details'.
- [ ] One line states that no agent can file, pay or decide your credit.
- [ ] Nothing about the agents is hard-coded except translations.

<details><summary>Planning prompt</summary>

````text
You are working on LedgerGuard, in this repository. It turns a small business's bills into accountant-ready records and follows every GST discrepancy to human sign-off. It prepares and flags; it never files. The backend is FastAPI in backend/ (deployed on Render); the web app is Next.js in web/ (deployed on Vercel). The demo uses one synthetic business, id sri-murugan, with people ramesh (owner), lakshmi (bookkeeper) and prakash (CA), chosen by the X-Person-Id header.

Task F-15: Agents screen from /api/agents
Why: Shows who does what and what no agent can ever do.
Done when:
- New route /agents lists the agents from GET /api/agents: translated name and job, tools grouped by toolKinds (looks / changes the app / reaches outside), maxLevel in plain words.
- Prompt ids and versions behind 'Details'.
- One line states that no agent can file, pay or decide your credit.
- Nothing about the agents is hard-coded except translations.

This depends on: F-01 "Swap foundation: the web reads the live snapshot". Check in the code and git log that they are merged into main; if not, say so before planning further.

Read these first:
- AGENTS.md (its rules override anything else)
- docs/plans/S3-frontend-app.md (section 3.8)
- web/src/lib/story/types.ts (AgentInfo, ToolKind)
- docs/adr/0003-autonomy-levels.md

Then write a short plan to docs/plans/S3-F-15-agents-screen-from-api-agents.md, using the headings in docs/plans/_TEMPLATE.md: goal, scenarios covered, contracts touched, steps (with the files and the test or check that proves each), out of scope, risks and open questions. Check the code before assuming an endpoint or field exists. Name any new dependency and why it is needed.

Do not write any code yet. Show me the plan and wait for my approval.
````

</details>

<details><summary>Starting prompt (after the plan is approved)</summary>

````text
You are working on LedgerGuard, in this repository. It turns a small business's bills into accountant-ready records and follows every GST discrepancy to human sign-off. It prepares and flags; it never files. The backend is FastAPI in backend/ (deployed on Render); the web app is Next.js in web/ (deployed on Vercel). The demo uses one synthetic business, id sri-murugan, with people ramesh (owner), lakshmi (bookkeeper) and prakash (CA), chosen by the X-Person-Id header.

The plan in docs/plans/S3-F-15-agents-screen-from-api-agents.md is approved. Build it.

Task F-15: Agents screen from /api/agents
Why: Shows who does what and what no agent can ever do.
Done when:
- New route /agents lists the agents from GET /api/agents: translated name and job, tools grouped by toolKinds (looks / changes the app / reaches outside), maxLevel in plain words.
- Prompt ids and versions behind 'Details'.
- One line states that no agent can file, pay or decide your credit.
- Nothing about the agents is hard-coded except translations.

Read AGENTS.md and docs/plans/S3-F-15-agents-screen-from-api-agents.md first. Run `git fetch`, then create the branch feat/F-15-agents-screen-from-api-agents from origin/main.

Rules:
- Follow AGENTS.md. Rules decide pass/fail, never a model; the browser never does money arithmetic; anything that leaves the app needs a person's recorded OK; never state ITC eligibility.
- If an API model or schema changes, change web/src/lib/story/types.ts in the same PR (backend/tests/test_s2_contract.py fails otherwise), and run `just types` if the generated types change.
- No secrets in code, logs or chat. Never read or print .env files; .env.example lists the variable names.
- Synthetic data only: no real bills, people or GSTINs.
- No English mid-flow on Tamil, Kannada or Hindi screens. Mark new wording in those languages NEEDS NATIVE REVIEW.
- Ask before adding a dependency.
- CI must be green. For web changes run `npm run lint` and `npm run build` in web/. For backend changes run `just test` and `just lint`.

Commit, push, and open a pull request titled "F-15: Agents screen from /api/agents" that says what changed, how you checked it (for screens: on the Vercel preview, at phone and desktop width) and what is left. Do not merge it.
````

</details>

### F-16: Audit verify view

**Owner:** Person 2 · **Size:** S · **Milestone:** Later · **Depends on:** F-01  
**Labels:** `lane:C`, `enhancement` · **Plan file:** `docs/plans/S3-F-16-audit-verify-view.md`

**Why:** A visible check that the record wasn't edited.

**Acceptance criteria**
- [ ] New route /audit calls GET /api/audit/verify?chain=.
- [ ] Shows ok with the event count, or the first broken event; handles 404 and 429.
- [ ] Linked from a case and the passport with the chain filled in.

<details><summary>Planning prompt</summary>

````text
You are working on LedgerGuard, in this repository. It turns a small business's bills into accountant-ready records and follows every GST discrepancy to human sign-off. It prepares and flags; it never files. The backend is FastAPI in backend/ (deployed on Render); the web app is Next.js in web/ (deployed on Vercel). The demo uses one synthetic business, id sri-murugan, with people ramesh (owner), lakshmi (bookkeeper) and prakash (CA), chosen by the X-Person-Id header.

Task F-16: Audit verify view
Why: A visible check that the record wasn't edited.
Done when:
- New route /audit calls GET /api/audit/verify?chain=.
- Shows ok with the event count, or the first broken event; handles 404 and 429.
- Linked from a case and the passport with the chain filled in.

This depends on: F-01 "Swap foundation: the web reads the live snapshot". Check in the code and git log that they are merged into main; if not, say so before planning further.

Read these first:
- AGENTS.md (its rules override anything else)
- docs/plans/S3-frontend-app.md (section 3.9)
- backend/app/api/audit_routes.py
- backend/app/api/models/audit.py
- docs/runbook.md

Then write a short plan to docs/plans/S3-F-16-audit-verify-view.md, using the headings in docs/plans/_TEMPLATE.md: goal, scenarios covered, contracts touched, steps (with the files and the test or check that proves each), out of scope, risks and open questions. Check the code before assuming an endpoint or field exists. Name any new dependency and why it is needed.

Do not write any code yet. Show me the plan and wait for my approval.
````

</details>

<details><summary>Starting prompt (after the plan is approved)</summary>

````text
You are working on LedgerGuard, in this repository. It turns a small business's bills into accountant-ready records and follows every GST discrepancy to human sign-off. It prepares and flags; it never files. The backend is FastAPI in backend/ (deployed on Render); the web app is Next.js in web/ (deployed on Vercel). The demo uses one synthetic business, id sri-murugan, with people ramesh (owner), lakshmi (bookkeeper) and prakash (CA), chosen by the X-Person-Id header.

The plan in docs/plans/S3-F-16-audit-verify-view.md is approved. Build it.

Task F-16: Audit verify view
Why: A visible check that the record wasn't edited.
Done when:
- New route /audit calls GET /api/audit/verify?chain=.
- Shows ok with the event count, or the first broken event; handles 404 and 429.
- Linked from a case and the passport with the chain filled in.

Read AGENTS.md and docs/plans/S3-F-16-audit-verify-view.md first. Run `git fetch`, then create the branch feat/F-16-audit-verify-view from origin/main.

Rules:
- Follow AGENTS.md. Rules decide pass/fail, never a model; the browser never does money arithmetic; anything that leaves the app needs a person's recorded OK; never state ITC eligibility.
- If an API model or schema changes, change web/src/lib/story/types.ts in the same PR (backend/tests/test_s2_contract.py fails otherwise), and run `just types` if the generated types change.
- No secrets in code, logs or chat. Never read or print .env files; .env.example lists the variable names.
- Synthetic data only: no real bills, people or GSTINs.
- No English mid-flow on Tamil, Kannada or Hindi screens. Mark new wording in those languages NEEDS NATIVE REVIEW.
- Ask before adding a dependency.
- CI must be green. For web changes run `npm run lint` and `npm run build` in web/. For backend changes run `just test` and `just lint`.

Commit, push, and open a pull request titled "F-16: Audit verify view" that says what changed, how you checked it (for screens: on the Vercel preview, at phone and desktop width) and what is left. Do not merge it.
````

</details>

### F-19: Voice questions to Ask Kaaval and read-out through the backend

**Owner:** Person 1 · **Size:** M · **Milestone:** Later · **Depends on:** F-05, F-20, B-04  
**Labels:** `lane:C`, `accessibility` · **Plan file:** `docs/plans/S3-F-19-voice-questions-to-ask-kaaval.md`

**Why:** Hands-free use at the shop counter.

**Acceptance criteria**
- [ ] Hold to talk records, calls POST /api/speech/transcribe, shows the text to edit, then asks.
- [ ] The read-out uses POST /api/speech/speak, falling back to the browser's voice.
- [ ] States: mic permission refused, nothing heard, 429, kill switch.
- [ ] Voice never approves anything.

<details><summary>Planning prompt</summary>

````text
You are working on LedgerGuard, in this repository. It turns a small business's bills into accountant-ready records and follows every GST discrepancy to human sign-off. It prepares and flags; it never files. The backend is FastAPI in backend/ (deployed on Render); the web app is Next.js in web/ (deployed on Vercel). The demo uses one synthetic business, id sri-murugan, with people ramesh (owner), lakshmi (bookkeeper) and prakash (CA), chosen by the X-Person-Id header.

Task F-19: Voice questions to Ask Kaaval and read-out through the backend
Why: Hands-free use at the shop counter.
Done when:
- Hold to talk records, calls POST /api/speech/transcribe, shows the text to edit, then asks.
- The read-out uses POST /api/speech/speak, falling back to the browser's voice.
- States: mic permission refused, nothing heard, 429, kill switch.
- Voice never approves anything.

This depends on: F-05 "Ask Kaaval screen (typed)"; F-20 "Speaker button: read out the four numbers and what needs me"; B-04 "Sarvam speech-to-text and text-to-speech: Telegram voice notes and web endpoints". Check in the code and git log that they are merged into main; if not, say so before planning further.

Read these first:
- AGENTS.md (its rules override anything else)
- docs/plans/S3-frontend-app.md (section 5)
- web/src/components/story/MicButton.tsx
- web/src/lib/story/types.ts

Then write a short plan to docs/plans/S3-F-19-voice-questions-to-ask-kaaval.md, using the headings in docs/plans/_TEMPLATE.md: goal, scenarios covered, contracts touched, steps (with the files and the test or check that proves each), out of scope, risks and open questions. Check the code before assuming an endpoint or field exists. Name any new dependency and why it is needed.

Do not write any code yet. Show me the plan and wait for my approval.
````

</details>

<details><summary>Starting prompt (after the plan is approved)</summary>

````text
You are working on LedgerGuard, in this repository. It turns a small business's bills into accountant-ready records and follows every GST discrepancy to human sign-off. It prepares and flags; it never files. The backend is FastAPI in backend/ (deployed on Render); the web app is Next.js in web/ (deployed on Vercel). The demo uses one synthetic business, id sri-murugan, with people ramesh (owner), lakshmi (bookkeeper) and prakash (CA), chosen by the X-Person-Id header.

The plan in docs/plans/S3-F-19-voice-questions-to-ask-kaaval.md is approved. Build it.

Task F-19: Voice questions to Ask Kaaval and read-out through the backend
Why: Hands-free use at the shop counter.
Done when:
- Hold to talk records, calls POST /api/speech/transcribe, shows the text to edit, then asks.
- The read-out uses POST /api/speech/speak, falling back to the browser's voice.
- States: mic permission refused, nothing heard, 429, kill switch.
- Voice never approves anything.

Read AGENTS.md and docs/plans/S3-F-19-voice-questions-to-ask-kaaval.md first. Run `git fetch`, then create the branch feat/F-19-voice-questions-to-ask-kaaval from origin/main.

Rules:
- Follow AGENTS.md. Rules decide pass/fail, never a model; the browser never does money arithmetic; anything that leaves the app needs a person's recorded OK; never state ITC eligibility.
- If an API model or schema changes, change web/src/lib/story/types.ts in the same PR (backend/tests/test_s2_contract.py fails otherwise), and run `just types` if the generated types change.
- No secrets in code, logs or chat. Never read or print .env files; .env.example lists the variable names.
- Synthetic data only: no real bills, people or GSTINs.
- No English mid-flow on Tamil, Kannada or Hindi screens. Mark new wording in those languages NEEDS NATIVE REVIEW.
- Ask before adding a dependency.
- CI must be green. For web changes run `npm run lint` and `npm run build` in web/. For backend changes run `just test` and `just lint`.

Commit, push, and open a pull request titled "F-19: Voice questions to Ask Kaaval and read-out through the backend" that says what changed, how you checked it (for screens: on the Vercel preview, at phone and desktop width) and what is left. Do not merge it.
````

</details>

### F-20: Speaker button: read out the four numbers and what needs me

**Owner:** Person 1 · **Size:** S · **Milestone:** Later · **Depends on:** F-02, F-03, F-14  
**Labels:** `lane:C`, `accessibility` · **Plan file:** `docs/plans/S3-F-20-speaker-button-read-out-the.md`

**Why:** Many owners would rather hear it than read it.

**Acceptance criteria**
- [ ] A speaker button on /khata and /needs reads the text using the browser's speechSynthesis in the person's language.
- [ ] Without a voice for that language it says 'Voice not available on this phone'.
- [ ] Everything spoken is on screen, amounts as digits; the button is hidden when voice is off in settings.

<details><summary>Planning prompt</summary>

````text
You are working on LedgerGuard, in this repository. It turns a small business's bills into accountant-ready records and follows every GST discrepancy to human sign-off. It prepares and flags; it never files. The backend is FastAPI in backend/ (deployed on Render); the web app is Next.js in web/ (deployed on Vercel). The demo uses one synthetic business, id sri-murugan, with people ramesh (owner), lakshmi (bookkeeper) and prakash (CA), chosen by the X-Person-Id header.

Task F-20: Speaker button: read out the four numbers and what needs me
Why: Many owners would rather hear it than read it.
Done when:
- A speaker button on /khata and /needs reads the text using the browser's speechSynthesis in the person's language.
- Without a voice for that language it says 'Voice not available on this phone'.
- Everything spoken is on screen, amounts as digits; the button is hidden when voice is off in settings.

This depends on: F-02 "Khata: the four numbers and their "Why?" from the API"; F-03 ""What needs me" screen"; F-14 "Settings: language per person, voice on or off". Check in the code and git log that they are merged into main; if not, say so before planning further.

Read these first:
- AGENTS.md (its rules override anything else)
- docs/plans/S3-frontend-app.md (section 5)
- docs/research/09-voice-and-character.md
- web/src/components/story/MicButton.tsx

Then write a short plan to docs/plans/S3-F-20-speaker-button-read-out-the.md, using the headings in docs/plans/_TEMPLATE.md: goal, scenarios covered, contracts touched, steps (with the files and the test or check that proves each), out of scope, risks and open questions. Check the code before assuming an endpoint or field exists. Name any new dependency and why it is needed.

Do not write any code yet. Show me the plan and wait for my approval.
````

</details>

<details><summary>Starting prompt (after the plan is approved)</summary>

````text
You are working on LedgerGuard, in this repository. It turns a small business's bills into accountant-ready records and follows every GST discrepancy to human sign-off. It prepares and flags; it never files. The backend is FastAPI in backend/ (deployed on Render); the web app is Next.js in web/ (deployed on Vercel). The demo uses one synthetic business, id sri-murugan, with people ramesh (owner), lakshmi (bookkeeper) and prakash (CA), chosen by the X-Person-Id header.

The plan in docs/plans/S3-F-20-speaker-button-read-out-the.md is approved. Build it.

Task F-20: Speaker button: read out the four numbers and what needs me
Why: Many owners would rather hear it than read it.
Done when:
- A speaker button on /khata and /needs reads the text using the browser's speechSynthesis in the person's language.
- Without a voice for that language it says 'Voice not available on this phone'.
- Everything spoken is on screen, amounts as digits; the button is hidden when voice is off in settings.

Read AGENTS.md and docs/plans/S3-F-20-speaker-button-read-out-the.md first. Run `git fetch`, then create the branch feat/F-20-speaker-button-read-out-the from origin/main.

Rules:
- Follow AGENTS.md. Rules decide pass/fail, never a model; the browser never does money arithmetic; anything that leaves the app needs a person's recorded OK; never state ITC eligibility.
- If an API model or schema changes, change web/src/lib/story/types.ts in the same PR (backend/tests/test_s2_contract.py fails otherwise), and run `just types` if the generated types change.
- No secrets in code, logs or chat. Never read or print .env files; .env.example lists the variable names.
- Synthetic data only: no real bills, people or GSTINs.
- No English mid-flow on Tamil, Kannada or Hindi screens. Mark new wording in those languages NEEDS NATIVE REVIEW.
- Ask before adding a dependency.
- CI must be green. For web changes run `npm run lint` and `npm run build` in web/. For backend changes run `just test` and `just lint`.

Commit, push, and open a pull request titled "F-20: Speaker button: read out the four numbers and what needs me" that says what changed, how you checked it (for screens: on the Vercel preview, at phone and desktop width) and what is left. Do not merge it.
````

</details>

### F-21: WhatsApp consent and send in the web app

**Owner:** Person 1 · **Size:** S · **Milestone:** Later · **Depends on:** B-05, F-13, F-04  
**Labels:** `lane:C`, `enhancement` · **Plan file:** `docs/plans/S3-F-21-whatsapp-consent-and-send-in.md`

**Why:** The screens for the WhatsApp layer.

**Acceptance criteria**
- [ ] The owner records and withdraws a supplier's consent on /connections.
- [ ] An approved message can be sent from the app when sending is available; otherwise the click-to-chat button stays.
- [ ] A refusal shows its reason in the person's language.

<details><summary>Planning prompt</summary>

````text
You are working on LedgerGuard, in this repository. It turns a small business's bills into accountant-ready records and follows every GST discrepancy to human sign-off. It prepares and flags; it never files. The backend is FastAPI in backend/ (deployed on Render); the web app is Next.js in web/ (deployed on Vercel). The demo uses one synthetic business, id sri-murugan, with people ramesh (owner), lakshmi (bookkeeper) and prakash (CA), chosen by the X-Person-Id header.

Task F-21: WhatsApp consent and send in the web app
Why: The screens for the WhatsApp layer.
Done when:
- The owner records and withdraws a supplier's consent on /connections.
- An approved message can be sent from the app when sending is available; otherwise the click-to-chat button stays.
- A refusal shows its reason in the person's language.

This depends on: B-05 "WhatsApp 7b: thin Cloud API layer with consent, approval and replies as evidence"; F-13 "Connections: the Connect Telegram card"; F-04 "Approvals and case flows write to the API". Check in the code and git log that they are merged into main; if not, say so before planning further.

Read these first:
- AGENTS.md (its rules override anything else)
- docs/plans/S3-frontend-app.md (section 3.6)
- docs/plans/S2-backend-for-mock-v3.md (PR 7 plan, 7b)

Then write a short plan to docs/plans/S3-F-21-whatsapp-consent-and-send-in.md, using the headings in docs/plans/_TEMPLATE.md: goal, scenarios covered, contracts touched, steps (with the files and the test or check that proves each), out of scope, risks and open questions. Check the code before assuming an endpoint or field exists. Name any new dependency and why it is needed.

Do not write any code yet. Show me the plan and wait for my approval.
````

</details>

<details><summary>Starting prompt (after the plan is approved)</summary>

````text
You are working on LedgerGuard, in this repository. It turns a small business's bills into accountant-ready records and follows every GST discrepancy to human sign-off. It prepares and flags; it never files. The backend is FastAPI in backend/ (deployed on Render); the web app is Next.js in web/ (deployed on Vercel). The demo uses one synthetic business, id sri-murugan, with people ramesh (owner), lakshmi (bookkeeper) and prakash (CA), chosen by the X-Person-Id header.

The plan in docs/plans/S3-F-21-whatsapp-consent-and-send-in.md is approved. Build it.

Task F-21: WhatsApp consent and send in the web app
Why: The screens for the WhatsApp layer.
Done when:
- The owner records and withdraws a supplier's consent on /connections.
- An approved message can be sent from the app when sending is available; otherwise the click-to-chat button stays.
- A refusal shows its reason in the person's language.

Read AGENTS.md and docs/plans/S3-F-21-whatsapp-consent-and-send-in.md first. Run `git fetch`, then create the branch feat/F-21-whatsapp-consent-and-send-in from origin/main.

Rules:
- Follow AGENTS.md. Rules decide pass/fail, never a model; the browser never does money arithmetic; anything that leaves the app needs a person's recorded OK; never state ITC eligibility.
- If an API model or schema changes, change web/src/lib/story/types.ts in the same PR (backend/tests/test_s2_contract.py fails otherwise), and run `just types` if the generated types change.
- No secrets in code, logs or chat. Never read or print .env files; .env.example lists the variable names.
- Synthetic data only: no real bills, people or GSTINs.
- No English mid-flow on Tamil, Kannada or Hindi screens. Mark new wording in those languages NEEDS NATIVE REVIEW.
- Ask before adding a dependency.
- CI must be green. For web changes run `npm run lint` and `npm run build` in web/. For backend changes run `just test` and `just lint`.

Commit, push, and open a pull request titled "F-21: WhatsApp consent and send in the web app" that says what changed, how you checked it (for screens: on the Vercel preview, at phone and desktop width) and what is left. Do not merge it.
````

</details>

### F-22: Connections: WhatsApp, GSTIN lookup consent and 'Coming' cards

**Owner:** Person 2 · **Size:** S · **Milestone:** Later · **Depends on:** F-13  
**Labels:** `lane:C`, `enhancement` · **Plan file:** `docs/plans/S3-F-22-connections-whatsapp-gstin-lookup-consent.md`

**Why:** The rest of the connections screen, cut from the prototype.

**Acceptance criteria**
- [ ] The WhatsApp card says it opens the person's own WhatsApp and they press send.
- [ ] The GSTIN lookup consent is explained with the notice text; no revoke button (there is no endpoint).
- [ ] GST portal and bank are 'Coming' cards with no fake connect.

<details><summary>Planning prompt</summary>

````text
You are working on LedgerGuard, in this repository. It turns a small business's bills into accountant-ready records and follows every GST discrepancy to human sign-off. It prepares and flags; it never files. The backend is FastAPI in backend/ (deployed on Render); the web app is Next.js in web/ (deployed on Vercel). The demo uses one synthetic business, id sri-murugan, with people ramesh (owner), lakshmi (bookkeeper) and prakash (CA), chosen by the X-Person-Id header.

Task F-22: Connections: WhatsApp, GSTIN lookup consent and 'Coming' cards
Why: The rest of the connections screen, cut from the prototype.
Done when:
- The WhatsApp card says it opens the person's own WhatsApp and they press send.
- The GSTIN lookup consent is explained with the notice text; no revoke button (there is no endpoint).
- GST portal and bank are 'Coming' cards with no fake connect.

This depends on: F-13 "Connections: the Connect Telegram card". Check in the code and git log that they are merged into main; if not, say so before planning further.

Read these first:
- AGENTS.md (its rules override anything else)
- docs/plans/S3-frontend-app.md (section 3.6)
- rulepacks/ops/ops.gstin_verification.v2.yaml

Then write a short plan to docs/plans/S3-F-22-connections-whatsapp-gstin-lookup-consent.md, using the headings in docs/plans/_TEMPLATE.md: goal, scenarios covered, contracts touched, steps (with the files and the test or check that proves each), out of scope, risks and open questions. Check the code before assuming an endpoint or field exists. Name any new dependency and why it is needed.

Do not write any code yet. Show me the plan and wait for my approval.
````

</details>

<details><summary>Starting prompt (after the plan is approved)</summary>

````text
You are working on LedgerGuard, in this repository. It turns a small business's bills into accountant-ready records and follows every GST discrepancy to human sign-off. It prepares and flags; it never files. The backend is FastAPI in backend/ (deployed on Render); the web app is Next.js in web/ (deployed on Vercel). The demo uses one synthetic business, id sri-murugan, with people ramesh (owner), lakshmi (bookkeeper) and prakash (CA), chosen by the X-Person-Id header.

The plan in docs/plans/S3-F-22-connections-whatsapp-gstin-lookup-consent.md is approved. Build it.

Task F-22: Connections: WhatsApp, GSTIN lookup consent and 'Coming' cards
Why: The rest of the connections screen, cut from the prototype.
Done when:
- The WhatsApp card says it opens the person's own WhatsApp and they press send.
- The GSTIN lookup consent is explained with the notice text; no revoke button (there is no endpoint).
- GST portal and bank are 'Coming' cards with no fake connect.

Read AGENTS.md and docs/plans/S3-F-22-connections-whatsapp-gstin-lookup-consent.md first. Run `git fetch`, then create the branch feat/F-22-connections-whatsapp-gstin-lookup-consent from origin/main.

Rules:
- Follow AGENTS.md. Rules decide pass/fail, never a model; the browser never does money arithmetic; anything that leaves the app needs a person's recorded OK; never state ITC eligibility.
- If an API model or schema changes, change web/src/lib/story/types.ts in the same PR (backend/tests/test_s2_contract.py fails otherwise), and run `just types` if the generated types change.
- No secrets in code, logs or chat. Never read or print .env files; .env.example lists the variable names.
- Synthetic data only: no real bills, people or GSTINs.
- No English mid-flow on Tamil, Kannada or Hindi screens. Mark new wording in those languages NEEDS NATIVE REVIEW.
- Ask before adding a dependency.
- CI must be green. For web changes run `npm run lint` and `npm run build` in web/. For backend changes run `just test` and `just lint`.

Commit, push, and open a pull request titled "F-22: Connections: WhatsApp, GSTIN lookup consent and 'Coming' cards" that says what changed, how you checked it (for screens: on the Vercel preview, at phone and desktop width) and what is left. Do not merge it.
````

</details>

### F-23: CA workspace: closing other cases, rule approvals, case notes, full passport

**Owner:** Person 2 · **Size:** M · **Milestone:** Later · **Depends on:** F-10  
**Labels:** `lane:C`, `enhancement` · **Plan file:** `docs/plans/S3-F-23-ca-workspace-closing-other-cases.md`

**Why:** The rest of the CA workspace, cut from the prototype.

**Acceptance criteria**
- [ ] case_closed per verified case and rule_ca_approved where asked, each with a note, who and when.
- [ ] Case notes (caNotes and the agent's note) are shown, marked AI-written or standard wording.
- [ ] Every flag reads evidence, rule (with pack status), arithmetic, decision.

<details><summary>Planning prompt</summary>

````text
You are working on LedgerGuard, in this repository. It turns a small business's bills into accountant-ready records and follows every GST discrepancy to human sign-off. It prepares and flags; it never files. The backend is FastAPI in backend/ (deployed on Render); the web app is Next.js in web/ (deployed on Vercel). The demo uses one synthetic business, id sri-murugan, with people ramesh (owner), lakshmi (bookkeeper) and prakash (CA), chosen by the X-Person-Id header.

Task F-23: CA workspace: closing other cases, rule approvals, case notes, full passport
Why: The rest of the CA workspace, cut from the prototype.
Done when:
- case_closed per verified case and rule_ca_approved where asked, each with a note, who and when.
- Case notes (caNotes and the agent's note) are shown, marked AI-written or standard wording.
- Every flag reads evidence, rule (with pack status), arithmetic, decision.

This depends on: F-10 "CA workspace: the tiles decision, the A-045 release and sign-off". Check in the code and git log that they are merged into main; if not, say so before planning further.

Read these first:
- AGENTS.md (its rules override anything else)
- docs/plans/S3-frontend-app.md (section 3.3)
- web/src/components/story/PassportScreen.tsx

Then write a short plan to docs/plans/S3-F-23-ca-workspace-closing-other-cases.md, using the headings in docs/plans/_TEMPLATE.md: goal, scenarios covered, contracts touched, steps (with the files and the test or check that proves each), out of scope, risks and open questions. Check the code before assuming an endpoint or field exists. Name any new dependency and why it is needed.

Do not write any code yet. Show me the plan and wait for my approval.
````

</details>

<details><summary>Starting prompt (after the plan is approved)</summary>

````text
You are working on LedgerGuard, in this repository. It turns a small business's bills into accountant-ready records and follows every GST discrepancy to human sign-off. It prepares and flags; it never files. The backend is FastAPI in backend/ (deployed on Render); the web app is Next.js in web/ (deployed on Vercel). The demo uses one synthetic business, id sri-murugan, with people ramesh (owner), lakshmi (bookkeeper) and prakash (CA), chosen by the X-Person-Id header.

The plan in docs/plans/S3-F-23-ca-workspace-closing-other-cases.md is approved. Build it.

Task F-23: CA workspace: closing other cases, rule approvals, case notes, full passport
Why: The rest of the CA workspace, cut from the prototype.
Done when:
- case_closed per verified case and rule_ca_approved where asked, each with a note, who and when.
- Case notes (caNotes and the agent's note) are shown, marked AI-written or standard wording.
- Every flag reads evidence, rule (with pack status), arithmetic, decision.

Read AGENTS.md and docs/plans/S3-F-23-ca-workspace-closing-other-cases.md first. Run `git fetch`, then create the branch feat/F-23-ca-workspace-closing-other-cases from origin/main.

Rules:
- Follow AGENTS.md. Rules decide pass/fail, never a model; the browser never does money arithmetic; anything that leaves the app needs a person's recorded OK; never state ITC eligibility.
- If an API model or schema changes, change web/src/lib/story/types.ts in the same PR (backend/tests/test_s2_contract.py fails otherwise), and run `just types` if the generated types change.
- No secrets in code, logs or chat. Never read or print .env files; .env.example lists the variable names.
- Synthetic data only: no real bills, people or GSTINs.
- No English mid-flow on Tamil, Kannada or Hindi screens. Mark new wording in those languages NEEDS NATIVE REVIEW.
- Ask before adding a dependency.
- CI must be green. For web changes run `npm run lint` and `npm run build` in web/. For backend changes run `just test` and `just lint`.

Commit, push, and open a pull request titled "F-23: CA workspace: closing other cases, rule approvals, case notes, full passport" that says what changed, how you checked it (for screens: on the Vercel preview, at phone and desktop width) and what is left. Do not merge it.
````

</details>

### B-01: Let the web reach the upload routes for the sample business

**Owner:** Person 2 · **Size:** S · **Milestone:** Later · **Depends on:** nothing  
**Labels:** `lane:A`, `contract` · **Plan file:** `docs/plans/S3-B-01-let-the-web-reach-the.md`

**Why:** The /documents routes need a numeric client_id. The web knows the sample business only by its slug, and a demo reset changes the number, so uploads can't target it.

**Acceptance criteria**
- [ ] The web can get the numeric id for the business it is signed in to (for example a field on GET /api/me), or the document routes accept the slug.
- [ ] types.ts, the API models, docs/backend/openapi.json and docs/permissions.md are updated in the same PR.
- [ ] A real (non-sample) business still answers 403.

<details><summary>Planning prompt</summary>

````text
You are working on LedgerGuard, in this repository. It turns a small business's bills into accountant-ready records and follows every GST discrepancy to human sign-off. It prepares and flags; it never files. The backend is FastAPI in backend/ (deployed on Render); the web app is Next.js in web/ (deployed on Vercel). The demo uses one synthetic business, id sri-murugan, with people ramesh (owner), lakshmi (bookkeeper) and prakash (CA), chosen by the X-Person-Id header.

Task B-01: Let the web reach the upload routes for the sample business
Why: The /documents routes need a numeric client_id. The web knows the sample business only by its slug, and a demo reset changes the number, so uploads can't target it.
Done when:
- The web can get the numeric id for the business it is signed in to (for example a field on GET /api/me), or the document routes accept the slug.
- types.ts, the API models, docs/backend/openapi.json and docs/permissions.md are updated in the same PR.
- A real (non-sample) business still answers 403.

Read these first:
- AGENTS.md (its rules override anything else)
- backend/app/api/routes.py
- backend/app/api/story_routes.py
- web/src/lib/story/types.ts
- docs/permissions.md
- docs/backend/api.md

Then write a short plan to docs/plans/S3-B-01-let-the-web-reach-the.md, using the headings in docs/plans/_TEMPLATE.md: goal, scenarios covered, contracts touched, steps (with the files and the test or check that proves each), out of scope, risks and open questions. Check the code before assuming an endpoint or field exists. Name any new dependency and why it is needed.

Do not write any code yet. Show me the plan and wait for my approval.
````

</details>

<details><summary>Starting prompt (after the plan is approved)</summary>

````text
You are working on LedgerGuard, in this repository. It turns a small business's bills into accountant-ready records and follows every GST discrepancy to human sign-off. It prepares and flags; it never files. The backend is FastAPI in backend/ (deployed on Render); the web app is Next.js in web/ (deployed on Vercel). The demo uses one synthetic business, id sri-murugan, with people ramesh (owner), lakshmi (bookkeeper) and prakash (CA), chosen by the X-Person-Id header.

The plan in docs/plans/S3-B-01-let-the-web-reach-the.md is approved. Build it.

Task B-01: Let the web reach the upload routes for the sample business
Why: The /documents routes need a numeric client_id. The web knows the sample business only by its slug, and a demo reset changes the number, so uploads can't target it.
Done when:
- The web can get the numeric id for the business it is signed in to (for example a field on GET /api/me), or the document routes accept the slug.
- types.ts, the API models, docs/backend/openapi.json and docs/permissions.md are updated in the same PR.
- A real (non-sample) business still answers 403.

Read AGENTS.md and docs/plans/S3-B-01-let-the-web-reach-the.md first. Run `git fetch`, then create the branch feat/B-01-let-the-web-reach-the from origin/main.

Rules:
- Follow AGENTS.md. Rules decide pass/fail, never a model; the browser never does money arithmetic; anything that leaves the app needs a person's recorded OK; never state ITC eligibility.
- If an API model or schema changes, change web/src/lib/story/types.ts in the same PR (backend/tests/test_s2_contract.py fails otherwise), and run `just types` if the generated types change.
- No secrets in code, logs or chat. Never read or print .env files; .env.example lists the variable names.
- Synthetic data only: no real bills, people or GSTINs.
- No English mid-flow on Tamil, Kannada or Hindi screens. Mark new wording in those languages NEEDS NATIVE REVIEW.
- Ask before adding a dependency.
- CI must be green. For web changes run `npm run lint` and `npm run build` in web/. For backend changes run `just test` and `just lint`.

Commit, push, and open a pull request titled "B-01: Let the web reach the upload routes for the sample business" that says what changed, how you checked it (for screens: on the Vercel preview, at phone and desktop width) and what is left. Do not merge it.
````

</details>

### B-02: Apply native-review fixes and turn on Tamil, Kannada and Hindi live drafts

**Owner:** Person 2 · **Size:** M · **Milestone:** Later · **Depends on:** nothing  
**Labels:** `lane:A`, `lane:C`, `accessibility` · **Plan file:** `docs/plans/S3-B-02-apply-native-review-fixes-and.md`

**Why:** All ta, kn and hi wording is an unreviewed draft, so those languages only get fixed templates. Needs a native speaker's notes for each language: if you don't have them, ask for them and stop.

**Acceptance criteria**
- [ ] Review notes are applied to web messages (web/messages), supplier templates and prompt fallbacks, bot texts, ask and why texts, and the ta/kn/hi entries of the banned-phrase pack (as a new pack version).
- [ ] Changed prompts get a new version; native_review is updated only for wording a person actually read, with their name and date.
- [ ] just draft-live (needs keys, run only with the repo owner's OK) measures fallbacks per language; the result is added to docs/eval/draft-live.md.
- [ ] A language is added to AGENT_LIVE_DRAFT_LANGS only after its review.

<details><summary>Planning prompt</summary>

````text
You are working on LedgerGuard, in this repository. It turns a small business's bills into accountant-ready records and follows every GST discrepancy to human sign-off. It prepares and flags; it never files. The backend is FastAPI in backend/ (deployed on Render); the web app is Next.js in web/ (deployed on Vercel). The demo uses one synthetic business, id sri-murugan, with people ramesh (owner), lakshmi (bookkeeper) and prakash (CA), chosen by the X-Person-Id header.

Task B-02: Apply native-review fixes and turn on Tamil, Kannada and Hindi live drafts
Why: All ta, kn and hi wording is an unreviewed draft, so those languages only get fixed templates. Needs a native speaker's notes for each language: if you don't have them, ask for them and stop.
Done when:
- Review notes are applied to web messages (web/messages), supplier templates and prompt fallbacks, bot texts, ask and why texts, and the ta/kn/hi entries of the banned-phrase pack (as a new pack version).
- Changed prompts get a new version; native_review is updated only for wording a person actually read, with their name and date.
- just draft-live (needs keys, run only with the repo owner's OK) measures fallbacks per language; the result is added to docs/eval/draft-live.md.
- A language is added to AGENT_LIVE_DRAFT_LANGS only after its review.

Read these first:
- AGENTS.md (its rules override anything else)
- docs/plans/S2-backend-for-mock-v3.md (PR 4 decisions, PR 10 plan)
- docs/howto/add-prompt.md
- docs/howto/add-rule-pack.md
- backend/app/agents/draft_checks.py
- docs/eval/draft-live.md

Then write a short plan to docs/plans/S3-B-02-apply-native-review-fixes-and.md, using the headings in docs/plans/_TEMPLATE.md: goal, scenarios covered, contracts touched, steps (with the files and the test or check that proves each), out of scope, risks and open questions. Check the code before assuming an endpoint or field exists. Name any new dependency and why it is needed.

Do not write any code yet. Show me the plan and wait for my approval.
````

</details>

<details><summary>Starting prompt (after the plan is approved)</summary>

````text
You are working on LedgerGuard, in this repository. It turns a small business's bills into accountant-ready records and follows every GST discrepancy to human sign-off. It prepares and flags; it never files. The backend is FastAPI in backend/ (deployed on Render); the web app is Next.js in web/ (deployed on Vercel). The demo uses one synthetic business, id sri-murugan, with people ramesh (owner), lakshmi (bookkeeper) and prakash (CA), chosen by the X-Person-Id header.

The plan in docs/plans/S3-B-02-apply-native-review-fixes-and.md is approved. Build it.

Task B-02: Apply native-review fixes and turn on Tamil, Kannada and Hindi live drafts
Why: All ta, kn and hi wording is an unreviewed draft, so those languages only get fixed templates. Needs a native speaker's notes for each language: if you don't have them, ask for them and stop.
Done when:
- Review notes are applied to web messages (web/messages), supplier templates and prompt fallbacks, bot texts, ask and why texts, and the ta/kn/hi entries of the banned-phrase pack (as a new pack version).
- Changed prompts get a new version; native_review is updated only for wording a person actually read, with their name and date.
- just draft-live (needs keys, run only with the repo owner's OK) measures fallbacks per language; the result is added to docs/eval/draft-live.md.
- A language is added to AGENT_LIVE_DRAFT_LANGS only after its review.

Read AGENTS.md and docs/plans/S3-B-02-apply-native-review-fixes-and.md first. Run `git fetch`, then create the branch feat/B-02-apply-native-review-fixes-and from origin/main.

Rules:
- Follow AGENTS.md. Rules decide pass/fail, never a model; the browser never does money arithmetic; anything that leaves the app needs a person's recorded OK; never state ITC eligibility.
- If an API model or schema changes, change web/src/lib/story/types.ts in the same PR (backend/tests/test_s2_contract.py fails otherwise), and run `just types` if the generated types change.
- No secrets in code, logs or chat. Never read or print .env files; .env.example lists the variable names.
- Synthetic data only: no real bills, people or GSTINs.
- No English mid-flow on Tamil, Kannada or Hindi screens. Mark new wording in those languages NEEDS NATIVE REVIEW.
- Ask before adding a dependency.
- CI must be green. For web changes run `npm run lint` and `npm run build` in web/. For backend changes run `just test` and `just lint`.

Commit, push, and open a pull request titled "B-02: Apply native-review fixes and turn on Tamil, Kannada and Hindi live drafts" that says what changed, how you checked it (for screens: on the Vercel preview, at phone and desktop width) and what is left. Do not merge it.
````

</details>

### B-03: Switch on keep-warm for judging and check the demo

**Owner:** Person 2 · **Size:** S · **Milestone:** Later · **Depends on:** nothing  
**Labels:** `lane:C`, `documentation` · **Plan file:** `docs/plans/S3-B-03-switch-on-keep-warm-for.md`

**Why:** The free server sleeps after 15 minutes; the first judge would wait about a minute.

**Acceptance criteria**
- [ ] On 14 Dec the schedule in .github/workflows/keep-warm.yml is uncommented and the RENDER_URL repository variable is set.
- [ ] just smoke-live <api> passes afterwards (it resets the demo, so not during a session).
- [ ] The PR says to comment the schedule out after judging.

<details><summary>Planning prompt</summary>

````text
You are working on LedgerGuard, in this repository. It turns a small business's bills into accountant-ready records and follows every GST discrepancy to human sign-off. It prepares and flags; it never files. The backend is FastAPI in backend/ (deployed on Render); the web app is Next.js in web/ (deployed on Vercel). The demo uses one synthetic business, id sri-murugan, with people ramesh (owner), lakshmi (bookkeeper) and prakash (CA), chosen by the X-Person-Id header.

Task B-03: Switch on keep-warm for judging and check the demo
Why: The free server sleeps after 15 minutes; the first judge would wait about a minute.
Done when:
- On 14 Dec the schedule in .github/workflows/keep-warm.yml is uncommented and the RENDER_URL repository variable is set.
- just smoke-live <api> passes afterwards (it resets the demo, so not during a session).
- The PR says to comment the schedule out after judging.

Read these first:
- AGENTS.md (its rules override anything else)
- docs/runbook.md
- .github/workflows/keep-warm.yml

Then write a short plan to docs/plans/S3-B-03-switch-on-keep-warm-for.md, using the headings in docs/plans/_TEMPLATE.md: goal, scenarios covered, contracts touched, steps (with the files and the test or check that proves each), out of scope, risks and open questions. Check the code before assuming an endpoint or field exists. Name any new dependency and why it is needed.

Do not write any code yet. Show me the plan and wait for my approval.
````

</details>

<details><summary>Starting prompt (after the plan is approved)</summary>

````text
You are working on LedgerGuard, in this repository. It turns a small business's bills into accountant-ready records and follows every GST discrepancy to human sign-off. It prepares and flags; it never files. The backend is FastAPI in backend/ (deployed on Render); the web app is Next.js in web/ (deployed on Vercel). The demo uses one synthetic business, id sri-murugan, with people ramesh (owner), lakshmi (bookkeeper) and prakash (CA), chosen by the X-Person-Id header.

The plan in docs/plans/S3-B-03-switch-on-keep-warm-for.md is approved. Build it.

Task B-03: Switch on keep-warm for judging and check the demo
Why: The free server sleeps after 15 minutes; the first judge would wait about a minute.
Done when:
- On 14 Dec the schedule in .github/workflows/keep-warm.yml is uncommented and the RENDER_URL repository variable is set.
- just smoke-live <api> passes afterwards (it resets the demo, so not during a session).
- The PR says to comment the schedule out after judging.

Read AGENTS.md and docs/plans/S3-B-03-switch-on-keep-warm-for.md first. Run `git fetch`, then create the branch feat/B-03-switch-on-keep-warm-for from origin/main.

Rules:
- Follow AGENTS.md. Rules decide pass/fail, never a model; the browser never does money arithmetic; anything that leaves the app needs a person's recorded OK; never state ITC eligibility.
- If an API model or schema changes, change web/src/lib/story/types.ts in the same PR (backend/tests/test_s2_contract.py fails otherwise), and run `just types` if the generated types change.
- No secrets in code, logs or chat. Never read or print .env files; .env.example lists the variable names.
- Synthetic data only: no real bills, people or GSTINs.
- No English mid-flow on Tamil, Kannada or Hindi screens. Mark new wording in those languages NEEDS NATIVE REVIEW.
- Ask before adding a dependency.
- CI must be green. For web changes run `npm run lint` and `npm run build` in web/. For backend changes run `just test` and `just lint`.

Commit, push, and open a pull request titled "B-03: Switch on keep-warm for judging and check the demo" that says what changed, how you checked it (for screens: on the Vercel preview, at phone and desktop width) and what is left. Do not merge it.
````

</details>

### B-04: Sarvam speech-to-text and text-to-speech: Telegram voice notes and web endpoints

**Owner:** Person 2 · **Size:** L · **Milestone:** Later · **Depends on:** nothing  
**Labels:** `lane:A`, `contract`, `accessibility` · **Plan file:** `docs/plans/S3-B-04-sarvam-speech-to-text-and.md`

**Why:** Voice is how many owners would use this (NS-27, RQ-23).

**Acceptance criteria**
- [ ] A speech port with a Sarvam adapter; Sarvam's current API docs are read first and anything unconfirmed is marked UNVERIFIED.
- [ ] POST /api/speech/transcribe (audio in, {text, lang} out) and POST /api/speech/speak ({text, lang} in, audio out), with X-Person-Id, rate limits, a size limit, the kill switch and the cost cap; types.ts and docs/permissions.md in the same PR.
- [ ] A Telegram voice note is transcribed, read back, and used only after the person confirms; an amount is never taken from voice without confirmation; voice never approves anything.
- [ ] CI uses recorded fixtures; the live smoke test is opt-in and skipped without SARVAM_API_KEY. Audio is not stored or logged.

<details><summary>Planning prompt</summary>

````text
You are working on LedgerGuard, in this repository. It turns a small business's bills into accountant-ready records and follows every GST discrepancy to human sign-off. It prepares and flags; it never files. The backend is FastAPI in backend/ (deployed on Render); the web app is Next.js in web/ (deployed on Vercel). The demo uses one synthetic business, id sri-murugan, with people ramesh (owner), lakshmi (bookkeeper) and prakash (CA), chosen by the X-Person-Id header.

Task B-04: Sarvam speech-to-text and text-to-speech: Telegram voice notes and web endpoints
Why: Voice is how many owners would use this (NS-27, RQ-23).
Done when:
- A speech port with a Sarvam adapter; Sarvam's current API docs are read first and anything unconfirmed is marked UNVERIFIED.
- POST /api/speech/transcribe (audio in, {text, lang} out) and POST /api/speech/speak ({text, lang} in, audio out), with X-Person-Id, rate limits, a size limit, the kill switch and the cost cap; types.ts and docs/permissions.md in the same PR.
- A Telegram voice note is transcribed, read back, and used only after the person confirms; an amount is never taken from voice without confirmation; voice never approves anything.
- CI uses recorded fixtures; the live smoke test is opt-in and skipped without SARVAM_API_KEY. Audio is not stored or logged.

Read these first:
- AGENTS.md (its rules override anything else)
- docs/research/09-voice-and-character.md (sections 4.3 and 6)
- docs/13-scenarios-and-requirements-addendum.md (NS-27, RQ-23)
- backend/app/channels/bot.py
- backend/app/channels/port.py
- docs/plans/S3-frontend-app.md (section 5)

Then write a short plan to docs/plans/S3-B-04-sarvam-speech-to-text-and.md, using the headings in docs/plans/_TEMPLATE.md: goal, scenarios covered, contracts touched, steps (with the files and the test or check that proves each), out of scope, risks and open questions. Check the code before assuming an endpoint or field exists. Name any new dependency and why it is needed.

Do not write any code yet. Show me the plan and wait for my approval.
````

</details>

<details><summary>Starting prompt (after the plan is approved)</summary>

````text
You are working on LedgerGuard, in this repository. It turns a small business's bills into accountant-ready records and follows every GST discrepancy to human sign-off. It prepares and flags; it never files. The backend is FastAPI in backend/ (deployed on Render); the web app is Next.js in web/ (deployed on Vercel). The demo uses one synthetic business, id sri-murugan, with people ramesh (owner), lakshmi (bookkeeper) and prakash (CA), chosen by the X-Person-Id header.

The plan in docs/plans/S3-B-04-sarvam-speech-to-text-and.md is approved. Build it.

Task B-04: Sarvam speech-to-text and text-to-speech: Telegram voice notes and web endpoints
Why: Voice is how many owners would use this (NS-27, RQ-23).
Done when:
- A speech port with a Sarvam adapter; Sarvam's current API docs are read first and anything unconfirmed is marked UNVERIFIED.
- POST /api/speech/transcribe (audio in, {text, lang} out) and POST /api/speech/speak ({text, lang} in, audio out), with X-Person-Id, rate limits, a size limit, the kill switch and the cost cap; types.ts and docs/permissions.md in the same PR.
- A Telegram voice note is transcribed, read back, and used only after the person confirms; an amount is never taken from voice without confirmation; voice never approves anything.
- CI uses recorded fixtures; the live smoke test is opt-in and skipped without SARVAM_API_KEY. Audio is not stored or logged.

Read AGENTS.md and docs/plans/S3-B-04-sarvam-speech-to-text-and.md first. Run `git fetch`, then create the branch feat/B-04-sarvam-speech-to-text-and from origin/main.

Rules:
- Follow AGENTS.md. Rules decide pass/fail, never a model; the browser never does money arithmetic; anything that leaves the app needs a person's recorded OK; never state ITC eligibility.
- If an API model or schema changes, change web/src/lib/story/types.ts in the same PR (backend/tests/test_s2_contract.py fails otherwise), and run `just types` if the generated types change.
- No secrets in code, logs or chat. Never read or print .env files; .env.example lists the variable names.
- Synthetic data only: no real bills, people or GSTINs.
- No English mid-flow on Tamil, Kannada or Hindi screens. Mark new wording in those languages NEEDS NATIVE REVIEW.
- Ask before adding a dependency.
- CI must be green. For web changes run `npm run lint` and `npm run build` in web/. For backend changes run `just test` and `just lint`.

Commit, push, and open a pull request titled "B-04: Sarvam speech-to-text and text-to-speech: Telegram voice notes and web endpoints" that says what changed, how you checked it (for screens: on the Vercel preview, at phone and desktop width) and what is left. Do not merge it.
````

</details>

### B-05: WhatsApp 7b: thin Cloud API layer with consent, approval and replies as evidence

**Owner:** Person 2 · **Size:** L · **Milestone:** Later · **Depends on:** nothing  
**Labels:** `lane:A`, `contract` · **Plan file:** `docs/plans/S3-B-05-whatsapp-7b-thin-cloud-api.md`

**Why:** Owners live in WhatsApp. On hold until a Meta test number and an approved message template exist.

**Acceptance criteria**
- [ ] Contract: record and withdraw a supplier contact's consent; send an approved chase; whether sending is available.
- [ ] Send is refused unless there is live consent, the owner's recorded OK on that message, one send per approval, a template outside the 24-hour window, and for the sample business a number in WHATSAPP_TEST_RECIPIENTS.
- [ ] The webhook checks X-Hub-Signature-256; a reply is stored as supplier_said evidence and never moves a case; STOP withdraws consent.
- [ ] Off unless WHATSAPP_ENABLED=1; otherwise click-to-chat. Tests test_s3_whatsapp_* on recorded fixtures.

<details><summary>Planning prompt</summary>

````text
You are working on LedgerGuard, in this repository. It turns a small business's bills into accountant-ready records and follows every GST discrepancy to human sign-off. It prepares and flags; it never files. The backend is FastAPI in backend/ (deployed on Render); the web app is Next.js in web/ (deployed on Vercel). The demo uses one synthetic business, id sri-murugan, with people ramesh (owner), lakshmi (bookkeeper) and prakash (CA), chosen by the X-Person-Id header.

Task B-05: WhatsApp 7b: thin Cloud API layer with consent, approval and replies as evidence
Why: Owners live in WhatsApp. On hold until a Meta test number and an approved message template exist.
Done when:
- Contract: record and withdraw a supplier contact's consent; send an approved chase; whether sending is available.
- Send is refused unless there is live consent, the owner's recorded OK on that message, one send per approval, a template outside the 24-hour window, and for the sample business a number in WHATSAPP_TEST_RECIPIENTS.
- The webhook checks X-Hub-Signature-256; a reply is stored as supplier_said evidence and never moves a case; STOP withdraws consent.
- Off unless WHATSAPP_ENABLED=1; otherwise click-to-chat. Tests test_s3_whatsapp_* on recorded fixtures.

Read these first:
- AGENTS.md (its rules override anything else)
- docs/plans/S2-backend-for-mock-v3.md (PR 7 plan, 7b)
- backend/app/channels/port.py
- backend/app/channels/telegram.py

Then write a short plan to docs/plans/S3-B-05-whatsapp-7b-thin-cloud-api.md, using the headings in docs/plans/_TEMPLATE.md: goal, scenarios covered, contracts touched, steps (with the files and the test or check that proves each), out of scope, risks and open questions. Check the code before assuming an endpoint or field exists. Name any new dependency and why it is needed.

Do not write any code yet. Show me the plan and wait for my approval.
````

</details>

<details><summary>Starting prompt (after the plan is approved)</summary>

````text
You are working on LedgerGuard, in this repository. It turns a small business's bills into accountant-ready records and follows every GST discrepancy to human sign-off. It prepares and flags; it never files. The backend is FastAPI in backend/ (deployed on Render); the web app is Next.js in web/ (deployed on Vercel). The demo uses one synthetic business, id sri-murugan, with people ramesh (owner), lakshmi (bookkeeper) and prakash (CA), chosen by the X-Person-Id header.

The plan in docs/plans/S3-B-05-whatsapp-7b-thin-cloud-api.md is approved. Build it.

Task B-05: WhatsApp 7b: thin Cloud API layer with consent, approval and replies as evidence
Why: Owners live in WhatsApp. On hold until a Meta test number and an approved message template exist.
Done when:
- Contract: record and withdraw a supplier contact's consent; send an approved chase; whether sending is available.
- Send is refused unless there is live consent, the owner's recorded OK on that message, one send per approval, a template outside the 24-hour window, and for the sample business a number in WHATSAPP_TEST_RECIPIENTS.
- The webhook checks X-Hub-Signature-256; a reply is stored as supplier_said evidence and never moves a case; STOP withdraws consent.
- Off unless WHATSAPP_ENABLED=1; otherwise click-to-chat. Tests test_s3_whatsapp_* on recorded fixtures.

Read AGENTS.md and docs/plans/S3-B-05-whatsapp-7b-thin-cloud-api.md first. Run `git fetch`, then create the branch feat/B-05-whatsapp-7b-thin-cloud-api from origin/main.

Rules:
- Follow AGENTS.md. Rules decide pass/fail, never a model; the browser never does money arithmetic; anything that leaves the app needs a person's recorded OK; never state ITC eligibility.
- If an API model or schema changes, change web/src/lib/story/types.ts in the same PR (backend/tests/test_s2_contract.py fails otherwise), and run `just types` if the generated types change.
- No secrets in code, logs or chat. Never read or print .env files; .env.example lists the variable names.
- Synthetic data only: no real bills, people or GSTINs.
- No English mid-flow on Tamil, Kannada or Hindi screens. Mark new wording in those languages NEEDS NATIVE REVIEW.
- Ask before adding a dependency.
- CI must be green. For web changes run `npm run lint` and `npm run build` in web/. For backend changes run `just test` and `just lint`.

Commit, push, and open a pull request titled "B-05: WhatsApp 7b: thin Cloud API layer with consent, approval and replies as evidence" that says what changed, how you checked it (for screens: on the Vercel preview, at phone and desktop width) and what is left. Do not merge it.
````

</details>

### B-06: NS-24: a composition bill of supply is NOT_APPLICABLE for tax rules

**Owner:** Person 2 · **Size:** M · **Milestone:** Later · **Depends on:** nothing · **Existing issue:** #34  
**Labels:** `lane:B`, `contract`, `S10` · **Plan file:** `docs/plans/S3-B-06-ns-24-a-composition-bill.md`

**Why:** A bill that charges no tax by law currently reads as UNCERTAIN, as if something were wrong.

**Acceptance criteria**
- [ ] TAX_TYPE, TAX_RATE and ARITHMETIC_TOTAL give NOT_APPLICABLE (a new RuleStatus) with 'no input credit expected'.
- [ ] Contract, migration, the web status chip in four languages and the D1 manifest are updated.
- [ ] How a composition supply is recognised is marked UNVERIFIED with the official source that would settle it.
- [ ] Tests named test_ns24_*.

<details><summary>Planning prompt</summary>

````text
You are working on LedgerGuard, in this repository. It turns a small business's bills into accountant-ready records and follows every GST discrepancy to human sign-off. It prepares and flags; it never files. The backend is FastAPI in backend/ (deployed on Render); the web app is Next.js in web/ (deployed on Vercel). The demo uses one synthetic business, id sri-murugan, with people ramesh (owner), lakshmi (bookkeeper) and prakash (CA), chosen by the X-Person-Id header.

Task B-06: NS-24: a composition bill of supply is NOT_APPLICABLE for tax rules
Why: A bill that charges no tax by law currently reads as UNCERTAIN, as if something were wrong.
Done when:
- TAX_TYPE, TAX_RATE and ARITHMETIC_TOTAL give NOT_APPLICABLE (a new RuleStatus) with 'no input credit expected'.
- Contract, migration, the web status chip in four languages and the D1 manifest are updated.
- How a composition supply is recognised is marked UNVERIFIED with the official source that would settle it.
- Tests named test_ns24_*.

Read these first:
- AGENTS.md (its rules override anything else)
- docs/13-scenarios-and-requirements-addendum.md (NS-24)
- backend/app/rules/
- backend/app/api/models/rules.py
- web/src/components/RuleResultsList.tsx

Then write a short plan to docs/plans/S3-B-06-ns-24-a-composition-bill.md, using the headings in docs/plans/_TEMPLATE.md: goal, scenarios covered, contracts touched, steps (with the files and the test or check that proves each), out of scope, risks and open questions. Check the code before assuming an endpoint or field exists. Name any new dependency and why it is needed.

Do not write any code yet. Show me the plan and wait for my approval.
````

</details>

<details><summary>Starting prompt (after the plan is approved)</summary>

````text
You are working on LedgerGuard, in this repository. It turns a small business's bills into accountant-ready records and follows every GST discrepancy to human sign-off. It prepares and flags; it never files. The backend is FastAPI in backend/ (deployed on Render); the web app is Next.js in web/ (deployed on Vercel). The demo uses one synthetic business, id sri-murugan, with people ramesh (owner), lakshmi (bookkeeper) and prakash (CA), chosen by the X-Person-Id header.

The plan in docs/plans/S3-B-06-ns-24-a-composition-bill.md is approved. Build it.

Task B-06: NS-24: a composition bill of supply is NOT_APPLICABLE for tax rules
Why: A bill that charges no tax by law currently reads as UNCERTAIN, as if something were wrong.
Done when:
- TAX_TYPE, TAX_RATE and ARITHMETIC_TOTAL give NOT_APPLICABLE (a new RuleStatus) with 'no input credit expected'.
- Contract, migration, the web status chip in four languages and the D1 manifest are updated.
- How a composition supply is recognised is marked UNVERIFIED with the official source that would settle it.
- Tests named test_ns24_*.

Read AGENTS.md and docs/plans/S3-B-06-ns-24-a-composition-bill.md first. Run `git fetch`, then create the branch feat/B-06-ns-24-a-composition-bill from origin/main.

Rules:
- Follow AGENTS.md. Rules decide pass/fail, never a model; the browser never does money arithmetic; anything that leaves the app needs a person's recorded OK; never state ITC eligibility.
- If an API model or schema changes, change web/src/lib/story/types.ts in the same PR (backend/tests/test_s2_contract.py fails otherwise), and run `just types` if the generated types change.
- No secrets in code, logs or chat. Never read or print .env files; .env.example lists the variable names.
- Synthetic data only: no real bills, people or GSTINs.
- No English mid-flow on Tamil, Kannada or Hindi screens. Mark new wording in those languages NEEDS NATIVE REVIEW.
- Ask before adding a dependency.
- CI must be green. For web changes run `npm run lint` and `npm run build` in web/. For backend changes run `just test` and `just lint`.

Commit, push, and open a pull request titled "B-06: NS-24: a composition bill of supply is NOT_APPLICABLE for tax rules" that says what changed, how you checked it (for screens: on the Vercel preview, at phone and desktop width) and what is left. Do not merge it.
````

</details>

### B-07: Per-person demo copies

**Owner:** Person 2 · **Size:** M · **Milestone:** Later · **Depends on:** nothing  
**Labels:** `lane:A`, `enhancement` · **Plan file:** `docs/plans/S3-B-07-per-person-demo-copies.md`

**Why:** Everyone shares one sample business, so one visitor's approvals and resets change what another sees.

**Acceptance criteria**
- [ ] Each visitor gets their own copy of the sample business, created on first use, without sign-in.
- [ ] Reset affects only their copy; Telegram links point at the right copy.
- [ ] Copy creation is rate-limited; old copies are retired, never deleted (audit rows stay).
- [ ] Any contract change ships with types.ts.

<details><summary>Planning prompt</summary>

````text
You are working on LedgerGuard, in this repository. It turns a small business's bills into accountant-ready records and follows every GST discrepancy to human sign-off. It prepares and flags; it never files. The backend is FastAPI in backend/ (deployed on Render); the web app is Next.js in web/ (deployed on Vercel). The demo uses one synthetic business, id sri-murugan, with people ramesh (owner), lakshmi (bookkeeper) and prakash (CA), chosen by the X-Person-Id header.

Task B-07: Per-person demo copies
Why: Everyone shares one sample business, so one visitor's approvals and resets change what another sees.
Done when:
- Each visitor gets their own copy of the sample business, created on first use, without sign-in.
- Reset affects only their copy; Telegram links point at the right copy.
- Copy creation is rate-limited; old copies are retired, never deleted (audit rows stay).
- Any contract change ships with types.ts.

Read these first:
- AGENTS.md (its rules override anything else)
- docs/plans/S2-backend-for-mock-v3.md (decisions D5 and D7; PR 7 'Limits to know')
- docs/howto/demo-data.md
- docs/permissions.md
- backend/app/api/story_routes.py

Then write a short plan to docs/plans/S3-B-07-per-person-demo-copies.md, using the headings in docs/plans/_TEMPLATE.md: goal, scenarios covered, contracts touched, steps (with the files and the test or check that proves each), out of scope, risks and open questions. Check the code before assuming an endpoint or field exists. Name any new dependency and why it is needed.

Do not write any code yet. Show me the plan and wait for my approval.
````

</details>

<details><summary>Starting prompt (after the plan is approved)</summary>

````text
You are working on LedgerGuard, in this repository. It turns a small business's bills into accountant-ready records and follows every GST discrepancy to human sign-off. It prepares and flags; it never files. The backend is FastAPI in backend/ (deployed on Render); the web app is Next.js in web/ (deployed on Vercel). The demo uses one synthetic business, id sri-murugan, with people ramesh (owner), lakshmi (bookkeeper) and prakash (CA), chosen by the X-Person-Id header.

The plan in docs/plans/S3-B-07-per-person-demo-copies.md is approved. Build it.

Task B-07: Per-person demo copies
Why: Everyone shares one sample business, so one visitor's approvals and resets change what another sees.
Done when:
- Each visitor gets their own copy of the sample business, created on first use, without sign-in.
- Reset affects only their copy; Telegram links point at the right copy.
- Copy creation is rate-limited; old copies are retired, never deleted (audit rows stay).
- Any contract change ships with types.ts.

Read AGENTS.md and docs/plans/S3-B-07-per-person-demo-copies.md first. Run `git fetch`, then create the branch feat/B-07-per-person-demo-copies from origin/main.

Rules:
- Follow AGENTS.md. Rules decide pass/fail, never a model; the browser never does money arithmetic; anything that leaves the app needs a person's recorded OK; never state ITC eligibility.
- If an API model or schema changes, change web/src/lib/story/types.ts in the same PR (backend/tests/test_s2_contract.py fails otherwise), and run `just types` if the generated types change.
- No secrets in code, logs or chat. Never read or print .env files; .env.example lists the variable names.
- Synthetic data only: no real bills, people or GSTINs.
- No English mid-flow on Tamil, Kannada or Hindi screens. Mark new wording in those languages NEEDS NATIVE REVIEW.
- Ask before adding a dependency.
- CI must be green. For web changes run `npm run lint` and `npm run build` in web/. For backend changes run `just test` and `just lint`.

Commit, push, and open a pull request titled "B-07: Per-person demo copies" that says what changed, how you checked it (for screens: on the Vercel preview, at phone and desktop width) and what is left. Do not merge it.
````

</details>

### B-08: Link a supplier's revised invoice or credit note to a rate case (NS-08)

**Owner:** Person 2 · **Size:** M · **Milestone:** Later · **Depends on:** nothing  
**Labels:** `lane:B`, `contract` · **Plan file:** `docs/plans/S3-B-08-link-a-supplier-s-revised.md`

**Why:** A rate case can only be closed by the CA accepting the printed rate; nothing can attach the corrected document.

**Acceptance criteria**
- [ ] An uploaded revised invoice or credit note can be linked to the case as new evidence (the original unchanged).
- [ ] case_closed then closes it as RESOLVED and the figures use the linked document.
- [ ] types.ts in the same PR; tests named test_ns08_*.

<details><summary>Planning prompt</summary>

````text
You are working on LedgerGuard, in this repository. It turns a small business's bills into accountant-ready records and follows every GST discrepancy to human sign-off. It prepares and flags; it never files. The backend is FastAPI in backend/ (deployed on Render); the web app is Next.js in web/ (deployed on Vercel). The demo uses one synthetic business, id sri-murugan, with people ramesh (owner), lakshmi (bookkeeper) and prakash (CA), chosen by the X-Person-Id header.

Task B-08: Link a supplier's revised invoice or credit note to a rate case (NS-08)
Why: A rate case can only be closed by the CA accepting the printed rate; nothing can attach the corrected document.
Done when:
- An uploaded revised invoice or credit note can be linked to the case as new evidence (the original unchanged).
- case_closed then closes it as RESOLVED and the figures use the linked document.
- types.ts in the same PR; tests named test_ns08_*.

Read these first:
- AGENTS.md (its rules override anything else)
- docs/plans/S2-backend-for-mock-v3.md (PR 5 plan, 5b: A-045, and 'As built in 5b')
- backend/app/passports/actions.py
- web/src/lib/story/types.ts

Then write a short plan to docs/plans/S3-B-08-link-a-supplier-s-revised.md, using the headings in docs/plans/_TEMPLATE.md: goal, scenarios covered, contracts touched, steps (with the files and the test or check that proves each), out of scope, risks and open questions. Check the code before assuming an endpoint or field exists. Name any new dependency and why it is needed.

Do not write any code yet. Show me the plan and wait for my approval.
````

</details>

<details><summary>Starting prompt (after the plan is approved)</summary>

````text
You are working on LedgerGuard, in this repository. It turns a small business's bills into accountant-ready records and follows every GST discrepancy to human sign-off. It prepares and flags; it never files. The backend is FastAPI in backend/ (deployed on Render); the web app is Next.js in web/ (deployed on Vercel). The demo uses one synthetic business, id sri-murugan, with people ramesh (owner), lakshmi (bookkeeper) and prakash (CA), chosen by the X-Person-Id header.

The plan in docs/plans/S3-B-08-link-a-supplier-s-revised.md is approved. Build it.

Task B-08: Link a supplier's revised invoice or credit note to a rate case (NS-08)
Why: A rate case can only be closed by the CA accepting the printed rate; nothing can attach the corrected document.
Done when:
- An uploaded revised invoice or credit note can be linked to the case as new evidence (the original unchanged).
- case_closed then closes it as RESOLVED and the figures use the linked document.
- types.ts in the same PR; tests named test_ns08_*.

Read AGENTS.md and docs/plans/S3-B-08-link-a-supplier-s-revised.md first. Run `git fetch`, then create the branch feat/B-08-link-a-supplier-s-revised from origin/main.

Rules:
- Follow AGENTS.md. Rules decide pass/fail, never a model; the browser never does money arithmetic; anything that leaves the app needs a person's recorded OK; never state ITC eligibility.
- If an API model or schema changes, change web/src/lib/story/types.ts in the same PR (backend/tests/test_s2_contract.py fails otherwise), and run `just types` if the generated types change.
- No secrets in code, logs or chat. Never read or print .env files; .env.example lists the variable names.
- Synthetic data only: no real bills, people or GSTINs.
- No English mid-flow on Tamil, Kannada or Hindi screens. Mark new wording in those languages NEEDS NATIVE REVIEW.
- Ask before adding a dependency.
- CI must be green. For web changes run `npm run lint` and `npm run build` in web/. For backend changes run `just test` and `just lint`.

Commit, push, and open a pull request titled "B-08: Link a supplier's revised invoice or credit note to a rate case (NS-08)" that says what changed, how you checked it (for screens: on the Vercel preview, at phone and desktop width) and what is left. Do not merge it.
````

</details>

### B-09: Show the value-mismatch and wrong-GSTIN cases on screen

**Owner:** Person 2 · **Size:** M · **Milestone:** Later · **Depends on:** nothing  
**Labels:** `lane:B`, `contract` · **Plan file:** `docs/plans/S3-B-09-show-the-value-mismatch-and.md`

**Why:** VALUE_MISMATCH and the A-117 GSTIN case exist in the database but are left out of the snapshot.

**Acceptance criteria**
- [ ] The contract gains both case kinds; the snapshot and GET /api/cases/{id} return them.
- [ ] Screens show them in four languages with 'potential reconciliation issue' wording.
- [ ] The swap test lists any new difference with its reason.

<details><summary>Planning prompt</summary>

````text
You are working on LedgerGuard, in this repository. It turns a small business's bills into accountant-ready records and follows every GST discrepancy to human sign-off. It prepares and flags; it never files. The backend is FastAPI in backend/ (deployed on Render); the web app is Next.js in web/ (deployed on Vercel). The demo uses one synthetic business, id sri-murugan, with people ramesh (owner), lakshmi (bookkeeper) and prakash (CA), chosen by the X-Person-Id header.

Task B-09: Show the value-mismatch and wrong-GSTIN cases on screen
Why: VALUE_MISMATCH and the A-117 GSTIN case exist in the database but are left out of the snapshot.
Done when:
- The contract gains both case kinds; the snapshot and GET /api/cases/{id} return them.
- Screens show them in four languages with 'potential reconciliation issue' wording.
- The swap test lists any new difference with its reason.

Read these first:
- AGENTS.md (its rules override anything else)
- docs/plans/S2-backend-for-mock-v3.md (section 6; PR 2 follow-ups; 5.0 item 3)
- web/src/lib/story/types.ts
- backend/app/passports/snapshot.py

Then write a short plan to docs/plans/S3-B-09-show-the-value-mismatch-and.md, using the headings in docs/plans/_TEMPLATE.md: goal, scenarios covered, contracts touched, steps (with the files and the test or check that proves each), out of scope, risks and open questions. Check the code before assuming an endpoint or field exists. Name any new dependency and why it is needed.

Do not write any code yet. Show me the plan and wait for my approval.
````

</details>

<details><summary>Starting prompt (after the plan is approved)</summary>

````text
You are working on LedgerGuard, in this repository. It turns a small business's bills into accountant-ready records and follows every GST discrepancy to human sign-off. It prepares and flags; it never files. The backend is FastAPI in backend/ (deployed on Render); the web app is Next.js in web/ (deployed on Vercel). The demo uses one synthetic business, id sri-murugan, with people ramesh (owner), lakshmi (bookkeeper) and prakash (CA), chosen by the X-Person-Id header.

The plan in docs/plans/S3-B-09-show-the-value-mismatch-and.md is approved. Build it.

Task B-09: Show the value-mismatch and wrong-GSTIN cases on screen
Why: VALUE_MISMATCH and the A-117 GSTIN case exist in the database but are left out of the snapshot.
Done when:
- The contract gains both case kinds; the snapshot and GET /api/cases/{id} return them.
- Screens show them in four languages with 'potential reconciliation issue' wording.
- The swap test lists any new difference with its reason.

Read AGENTS.md and docs/plans/S3-B-09-show-the-value-mismatch-and.md first. Run `git fetch`, then create the branch feat/B-09-show-the-value-mismatch-and from origin/main.

Rules:
- Follow AGENTS.md. Rules decide pass/fail, never a model; the browser never does money arithmetic; anything that leaves the app needs a person's recorded OK; never state ITC eligibility.
- If an API model or schema changes, change web/src/lib/story/types.ts in the same PR (backend/tests/test_s2_contract.py fails otherwise), and run `just types` if the generated types change.
- No secrets in code, logs or chat. Never read or print .env files; .env.example lists the variable names.
- Synthetic data only: no real bills, people or GSTINs.
- No English mid-flow on Tamil, Kannada or Hindi screens. Mark new wording in those languages NEEDS NATIVE REVIEW.
- Ask before adding a dependency.
- CI must be green. For web changes run `npm run lint` and `npm run build` in web/. For backend changes run `just test` and `just lint`.

Commit, push, and open a pull request titled "B-09: Show the value-mismatch and wrong-GSTIN cases on screen" that says what changed, how you checked it (for screens: on the Vercel preview, at phone and desktop width) and what is left. Do not merge it.
````

</details>

### B-10: Split or merged invoices and unmatched credit notes (NS-01, NS-05)

**Owner:** Person 2 · **Size:** L · **Milestone:** Later · **Depends on:** B-09  
**Labels:** `lane:B`, `contract` · **Plan file:** `docs/plans/S3-B-10-split-or-merged-invoices-and.md`

**Why:** Suppliers split invoices and issue credit notes; today credit-note rows are stored and not matched.

**Acceptance criteria**
- [ ] An N:1 or 1:N candidate is proposed as SPLIT_MERGE, never auto-matched, and a person confirms it.
- [ ] A credit note with no original opens CREDIT_NOTE_UNMATCHED and asks for evidence.
- [ ] Tolerances come from a rule pack; money is Decimal; tests test_ns01_* and test_ns05_*.

<details><summary>Planning prompt</summary>

````text
You are working on LedgerGuard, in this repository. It turns a small business's bills into accountant-ready records and follows every GST discrepancy to human sign-off. It prepares and flags; it never files. The backend is FastAPI in backend/ (deployed on Render); the web app is Next.js in web/ (deployed on Vercel). The demo uses one synthetic business, id sri-murugan, with people ramesh (owner), lakshmi (bookkeeper) and prakash (CA), chosen by the X-Person-Id header.

Task B-10: Split or merged invoices and unmatched credit notes (NS-01, NS-05)
Why: Suppliers split invoices and issue credit notes; today credit-note rows are stored and not matched.
Done when:
- An N:1 or 1:N candidate is proposed as SPLIT_MERGE, never auto-matched, and a person confirms it.
- A credit note with no original opens CREDIT_NOTE_UNMATCHED and asks for evidence.
- Tolerances come from a rule pack; money is Decimal; tests test_ns01_* and test_ns05_*.

This depends on: B-09 "Show the value-mismatch and wrong-GSTIN cases on screen". Check in the code and git log that they are merged into main; if not, say so before planning further.

Read these first:
- AGENTS.md (its rules override anything else)
- docs/13-scenarios-and-requirements-addendum.md (NS-01, NS-05)
- backend/app/rules/matching.py
- backend/app/passports/reconcile.py

Then write a short plan to docs/plans/S3-B-10-split-or-merged-invoices-and.md, using the headings in docs/plans/_TEMPLATE.md: goal, scenarios covered, contracts touched, steps (with the files and the test or check that proves each), out of scope, risks and open questions. Check the code before assuming an endpoint or field exists. Name any new dependency and why it is needed.

Do not write any code yet. Show me the plan and wait for my approval.
````

</details>

<details><summary>Starting prompt (after the plan is approved)</summary>

````text
You are working on LedgerGuard, in this repository. It turns a small business's bills into accountant-ready records and follows every GST discrepancy to human sign-off. It prepares and flags; it never files. The backend is FastAPI in backend/ (deployed on Render); the web app is Next.js in web/ (deployed on Vercel). The demo uses one synthetic business, id sri-murugan, with people ramesh (owner), lakshmi (bookkeeper) and prakash (CA), chosen by the X-Person-Id header.

The plan in docs/plans/S3-B-10-split-or-merged-invoices-and.md is approved. Build it.

Task B-10: Split or merged invoices and unmatched credit notes (NS-01, NS-05)
Why: Suppliers split invoices and issue credit notes; today credit-note rows are stored and not matched.
Done when:
- An N:1 or 1:N candidate is proposed as SPLIT_MERGE, never auto-matched, and a person confirms it.
- A credit note with no original opens CREDIT_NOTE_UNMATCHED and asks for evidence.
- Tolerances come from a rule pack; money is Decimal; tests test_ns01_* and test_ns05_*.

Read AGENTS.md and docs/plans/S3-B-10-split-or-merged-invoices-and.md first. Run `git fetch`, then create the branch feat/B-10-split-or-merged-invoices-and from origin/main.

Rules:
- Follow AGENTS.md. Rules decide pass/fail, never a model; the browser never does money arithmetic; anything that leaves the app needs a person's recorded OK; never state ITC eligibility.
- If an API model or schema changes, change web/src/lib/story/types.ts in the same PR (backend/tests/test_s2_contract.py fails otherwise), and run `just types` if the generated types change.
- No secrets in code, logs or chat. Never read or print .env files; .env.example lists the variable names.
- Synthetic data only: no real bills, people or GSTINs.
- No English mid-flow on Tamil, Kannada or Hindi screens. Mark new wording in those languages NEEDS NATIVE REVIEW.
- Ask before adding a dependency.
- CI must be green. For web changes run `npm run lint` and `npm run build` in web/. For backend changes run `just test` and `just lint`.

Commit, push, and open a pull request titled "B-10: Split or merged invoices and unmatched credit notes (NS-01, NS-05)" that says what changed, how you checked it (for screens: on the Vercel preview, at phone and desktop width) and what is left. Do not merge it.
````

</details>

### B-11: Agent loop gaps: draft after the kill switch, more Undo, tile-rule routing

**Owner:** Person 2 · **Size:** M · **Milestone:** Later · **Depends on:** nothing  
**Labels:** `lane:A`, `enhancement` · **Plan file:** `docs/plans/S3-B-11-agent-loop-gaps-draft-after.md`

**Why:** Three known gaps in the agent loop from S2.

**Acceptance criteria**
- [ ] A bookkeeper's answer recorded while the kill switch was on gets its corrected-bill draft once the switch is off, exactly once.
- [ ] step_undone reverses the other L1 steps that can honestly be reversed; the rest still answer 409 with a reason.
- [ ] The sample gets a later tile bill so the learned 'tile bills go to the CA' rule can be seen routing, with the four numbers unchanged.

<details><summary>Planning prompt</summary>

````text
You are working on LedgerGuard, in this repository. It turns a small business's bills into accountant-ready records and follows every GST discrepancy to human sign-off. It prepares and flags; it never files. The backend is FastAPI in backend/ (deployed on Render); the web app is Next.js in web/ (deployed on Vercel). The demo uses one synthetic business, id sri-murugan, with people ramesh (owner), lakshmi (bookkeeper) and prakash (CA), chosen by the X-Person-Id header.

Task B-11: Agent loop gaps: draft after the kill switch, more Undo, tile-rule routing
Why: Three known gaps in the agent loop from S2.
Done when:
- A bookkeeper's answer recorded while the kill switch was on gets its corrected-bill draft once the switch is off, exactly once.
- step_undone reverses the other L1 steps that can honestly be reversed; the rest still answer 409 with a reason.
- The sample gets a later tile bill so the learned 'tile bills go to the CA' rule can be seen routing, with the four numbers unchanged.

Read these first:
- AGENTS.md (its rules override anything else)
- docs/plans/S2-backend-for-mock-v3.md (As built in 5b; PR 6 'As built'; Follow-ups)
- backend/app/agents/loop.py
- backend/app/passports/actions.py

Then write a short plan to docs/plans/S3-B-11-agent-loop-gaps-draft-after.md, using the headings in docs/plans/_TEMPLATE.md: goal, scenarios covered, contracts touched, steps (with the files and the test or check that proves each), out of scope, risks and open questions. Check the code before assuming an endpoint or field exists. Name any new dependency and why it is needed.

Do not write any code yet. Show me the plan and wait for my approval.
````

</details>

<details><summary>Starting prompt (after the plan is approved)</summary>

````text
You are working on LedgerGuard, in this repository. It turns a small business's bills into accountant-ready records and follows every GST discrepancy to human sign-off. It prepares and flags; it never files. The backend is FastAPI in backend/ (deployed on Render); the web app is Next.js in web/ (deployed on Vercel). The demo uses one synthetic business, id sri-murugan, with people ramesh (owner), lakshmi (bookkeeper) and prakash (CA), chosen by the X-Person-Id header.

The plan in docs/plans/S3-B-11-agent-loop-gaps-draft-after.md is approved. Build it.

Task B-11: Agent loop gaps: draft after the kill switch, more Undo, tile-rule routing
Why: Three known gaps in the agent loop from S2.
Done when:
- A bookkeeper's answer recorded while the kill switch was on gets its corrected-bill draft once the switch is off, exactly once.
- step_undone reverses the other L1 steps that can honestly be reversed; the rest still answer 409 with a reason.
- The sample gets a later tile bill so the learned 'tile bills go to the CA' rule can be seen routing, with the four numbers unchanged.

Read AGENTS.md and docs/plans/S3-B-11-agent-loop-gaps-draft-after.md first. Run `git fetch`, then create the branch feat/B-11-agent-loop-gaps-draft-after from origin/main.

Rules:
- Follow AGENTS.md. Rules decide pass/fail, never a model; the browser never does money arithmetic; anything that leaves the app needs a person's recorded OK; never state ITC eligibility.
- If an API model or schema changes, change web/src/lib/story/types.ts in the same PR (backend/tests/test_s2_contract.py fails otherwise), and run `just types` if the generated types change.
- No secrets in code, logs or chat. Never read or print .env files; .env.example lists the variable names.
- Synthetic data only: no real bills, people or GSTINs.
- No English mid-flow on Tamil, Kannada or Hindi screens. Mark new wording in those languages NEEDS NATIVE REVIEW.
- Ask before adding a dependency.
- CI must be green. For web changes run `npm run lint` and `npm run build` in web/. For backend changes run `just test` and `just lint`.

Commit, push, and open a pull request titled "B-11: Agent loop gaps: draft after the kill switch, more Undo, tile-rule routing" that says what changed, how you checked it (for screens: on the Vercel preview, at phone and desktop width) and what is left. Do not merge it.
````

</details>

### B-12: Schedule the daily agent tick

**Owner:** Person 2 · **Size:** S · **Milestone:** Later · **Depends on:** nothing  
**Labels:** `lane:C`, `enhancement` · **Plan file:** `docs/plans/S3-B-12-schedule-the-daily-agent-tick.md`

**Why:** Nothing calls POST /api/agent-runs/tick, so a real month would not advance by itself.

**Acceptance criteria**
- [ ] A GitHub Actions workflow calls the tick daily with AGENT_RUN_TOKEN from repository secrets (decision D4).
- [ ] A failed call fails the run visibly; the token is never printed.

<details><summary>Planning prompt</summary>

````text
You are working on LedgerGuard, in this repository. It turns a small business's bills into accountant-ready records and follows every GST discrepancy to human sign-off. It prepares and flags; it never files. The backend is FastAPI in backend/ (deployed on Render); the web app is Next.js in web/ (deployed on Vercel). The demo uses one synthetic business, id sri-murugan, with people ramesh (owner), lakshmi (bookkeeper) and prakash (CA), chosen by the X-Person-Id header.

Task B-12: Schedule the daily agent tick
Why: Nothing calls POST /api/agent-runs/tick, so a real month would not advance by itself.
Done when:
- A GitHub Actions workflow calls the tick daily with AGENT_RUN_TOKEN from repository secrets (decision D4).
- A failed call fails the run visibly; the token is never printed.

Read these first:
- AGENTS.md (its rules override anything else)
- docs/plans/S2-backend-for-mock-v3.md (Decisions 10 Dec, item 4; PR 7 'Reminders')
- docs/runbook.md
- .github/workflows/

Then write a short plan to docs/plans/S3-B-12-schedule-the-daily-agent-tick.md, using the headings in docs/plans/_TEMPLATE.md: goal, scenarios covered, contracts touched, steps (with the files and the test or check that proves each), out of scope, risks and open questions. Check the code before assuming an endpoint or field exists. Name any new dependency and why it is needed.

Do not write any code yet. Show me the plan and wait for my approval.
````

</details>

<details><summary>Starting prompt (after the plan is approved)</summary>

````text
You are working on LedgerGuard, in this repository. It turns a small business's bills into accountant-ready records and follows every GST discrepancy to human sign-off. It prepares and flags; it never files. The backend is FastAPI in backend/ (deployed on Render); the web app is Next.js in web/ (deployed on Vercel). The demo uses one synthetic business, id sri-murugan, with people ramesh (owner), lakshmi (bookkeeper) and prakash (CA), chosen by the X-Person-Id header.

The plan in docs/plans/S3-B-12-schedule-the-daily-agent-tick.md is approved. Build it.

Task B-12: Schedule the daily agent tick
Why: Nothing calls POST /api/agent-runs/tick, so a real month would not advance by itself.
Done when:
- A GitHub Actions workflow calls the tick daily with AGENT_RUN_TOKEN from repository secrets (decision D4).
- A failed call fails the run visibly; the token is never printed.

Read AGENTS.md and docs/plans/S3-B-12-schedule-the-daily-agent-tick.md first. Run `git fetch`, then create the branch feat/B-12-schedule-the-daily-agent-tick from origin/main.

Rules:
- Follow AGENTS.md. Rules decide pass/fail, never a model; the browser never does money arithmetic; anything that leaves the app needs a person's recorded OK; never state ITC eligibility.
- If an API model or schema changes, change web/src/lib/story/types.ts in the same PR (backend/tests/test_s2_contract.py fails otherwise), and run `just types` if the generated types change.
- No secrets in code, logs or chat. Never read or print .env files; .env.example lists the variable names.
- Synthetic data only: no real bills, people or GSTINs.
- No English mid-flow on Tamil, Kannada or Hindi screens. Mark new wording in those languages NEEDS NATIVE REVIEW.
- Ask before adding a dependency.
- CI must be green. For web changes run `npm run lint` and `npm run build` in web/. For backend changes run `just test` and `just lint`.

Commit, push, and open a pull request titled "B-12: Schedule the daily agent tick" that says what changed, how you checked it (for screens: on the Vercel preview, at phone and desktop width) and what is left. Do not merge it.
````

</details>

### B-13: Stronger draft checks: swapped values and made-up names

**Owner:** Person 2 · **Size:** M · **Milestone:** Later · **Depends on:** B-02  
**Labels:** `lane:A`, `enhancement` · **Plan file:** `docs/plans/S3-B-13-stronger-draft-checks-swapped-values.md`

**Why:** Two real values swapped in a supplier draft can pass the check, and a made-up name in Indic script is not caught.

**Acceptance criteria**
- [ ] First check what slots already prevent in supplier drafts, then close the remaining swap cases.
- [ ] A made-up name in Tamil, Kannada or Hindi script is caught where it can be; the remaining limits are written down.
- [ ] Hostile cases are added to the tests.

<details><summary>Planning prompt</summary>

````text
You are working on LedgerGuard, in this repository. It turns a small business's bills into accountant-ready records and follows every GST discrepancy to human sign-off. It prepares and flags; it never files. The backend is FastAPI in backend/ (deployed on Render); the web app is Next.js in web/ (deployed on Vercel). The demo uses one synthetic business, id sri-murugan, with people ramesh (owner), lakshmi (bookkeeper) and prakash (CA), chosen by the X-Person-Id header.

Task B-13: Stronger draft checks: swapped values and made-up names
Why: Two real values swapped in a supplier draft can pass the check, and a made-up name in Indic script is not caught.
Done when:
- First check what slots already prevent in supplier drafts, then close the remaining swap cases.
- A made-up name in Tamil, Kannada or Hindi script is caught where it can be; the remaining limits are written down.
- Hostile cases are added to the tests.

This depends on: B-02 "Apply native-review fixes and turn on Tamil, Kannada and Hindi live drafts". Check in the code and git log that they are merged into main; if not, say so before planning further.

Read these first:
- AGENTS.md (its rules override anything else)
- backend/app/agents/draft_checks.py (the limits at the top)
- backend/app/agents/slots.py
- docs/adr/0004-code-fills-numbers.md

Then write a short plan to docs/plans/S3-B-13-stronger-draft-checks-swapped-values.md, using the headings in docs/plans/_TEMPLATE.md: goal, scenarios covered, contracts touched, steps (with the files and the test or check that proves each), out of scope, risks and open questions. Check the code before assuming an endpoint or field exists. Name any new dependency and why it is needed.

Do not write any code yet. Show me the plan and wait for my approval.
````

</details>

<details><summary>Starting prompt (after the plan is approved)</summary>

````text
You are working on LedgerGuard, in this repository. It turns a small business's bills into accountant-ready records and follows every GST discrepancy to human sign-off. It prepares and flags; it never files. The backend is FastAPI in backend/ (deployed on Render); the web app is Next.js in web/ (deployed on Vercel). The demo uses one synthetic business, id sri-murugan, with people ramesh (owner), lakshmi (bookkeeper) and prakash (CA), chosen by the X-Person-Id header.

The plan in docs/plans/S3-B-13-stronger-draft-checks-swapped-values.md is approved. Build it.

Task B-13: Stronger draft checks: swapped values and made-up names
Why: Two real values swapped in a supplier draft can pass the check, and a made-up name in Indic script is not caught.
Done when:
- First check what slots already prevent in supplier drafts, then close the remaining swap cases.
- A made-up name in Tamil, Kannada or Hindi script is caught where it can be; the remaining limits are written down.
- Hostile cases are added to the tests.

Read AGENTS.md and docs/plans/S3-B-13-stronger-draft-checks-swapped-values.md first. Run `git fetch`, then create the branch feat/B-13-stronger-draft-checks-swapped-values from origin/main.

Rules:
- Follow AGENTS.md. Rules decide pass/fail, never a model; the browser never does money arithmetic; anything that leaves the app needs a person's recorded OK; never state ITC eligibility.
- If an API model or schema changes, change web/src/lib/story/types.ts in the same PR (backend/tests/test_s2_contract.py fails otherwise), and run `just types` if the generated types change.
- No secrets in code, logs or chat. Never read or print .env files; .env.example lists the variable names.
- Synthetic data only: no real bills, people or GSTINs.
- No English mid-flow on Tamil, Kannada or Hindi screens. Mark new wording in those languages NEEDS NATIVE REVIEW.
- Ask before adding a dependency.
- CI must be green. For web changes run `npm run lint` and `npm run build` in web/. For backend changes run `just test` and `just lint`.

Commit, push, and open a pull request titled "B-13: Stronger draft checks: swapped values and made-up names" that says what changed, how you checked it (for screens: on the Vercel preview, at phone and desktop width) and what is left. Do not merge it.
````

</details>

### B-14: Kaaval model planner

**Owner:** Person 2 · **Size:** M · **Milestone:** Later · **Depends on:** nothing  
**Labels:** `lane:A`, `enhancement` · **Plan file:** `docs/plans/S3-B-14-kaaval-model-planner.md`

**Why:** The month's plan comes from a fixed schedule; a planner could choose which cases to work first.

**Acceptance criteria**
- [ ] A model may only order or pick among allowed steps; dates and rules still come from packs.
- [ ] Every plan is a Decision Card the verifier checks; the fixed schedule is the fallback.
- [ ] Conformance tests still pass.

<details><summary>Planning prompt</summary>

````text
You are working on LedgerGuard, in this repository. It turns a small business's bills into accountant-ready records and follows every GST discrepancy to human sign-off. It prepares and flags; it never files. The backend is FastAPI in backend/ (deployed on Render); the web app is Next.js in web/ (deployed on Vercel). The demo uses one synthetic business, id sri-murugan, with people ramesh (owner), lakshmi (bookkeeper) and prakash (CA), chosen by the X-Person-Id header.

Task B-14: Kaaval model planner
Why: The month's plan comes from a fixed schedule; a planner could choose which cases to work first.
Done when:
- A model may only order or pick among allowed steps; dates and rules still come from packs.
- Every plan is a Decision Card the verifier checks; the fixed schedule is the fallback.
- Conformance tests still pass.

Read these first:
- AGENTS.md (its rules override anything else)
- docs/plans/S2-backend-for-mock-v3.md (PR 4, 'Out of PR 4')
- docs/14-regulatory-agility-and-decision-contract.md
- backend/app/agents/orchestrator.py

Then write a short plan to docs/plans/S3-B-14-kaaval-model-planner.md, using the headings in docs/plans/_TEMPLATE.md: goal, scenarios covered, contracts touched, steps (with the files and the test or check that proves each), out of scope, risks and open questions. Check the code before assuming an endpoint or field exists. Name any new dependency and why it is needed.

Do not write any code yet. Show me the plan and wait for my approval.
````

</details>

<details><summary>Starting prompt (after the plan is approved)</summary>

````text
You are working on LedgerGuard, in this repository. It turns a small business's bills into accountant-ready records and follows every GST discrepancy to human sign-off. It prepares and flags; it never files. The backend is FastAPI in backend/ (deployed on Render); the web app is Next.js in web/ (deployed on Vercel). The demo uses one synthetic business, id sri-murugan, with people ramesh (owner), lakshmi (bookkeeper) and prakash (CA), chosen by the X-Person-Id header.

The plan in docs/plans/S3-B-14-kaaval-model-planner.md is approved. Build it.

Task B-14: Kaaval model planner
Why: The month's plan comes from a fixed schedule; a planner could choose which cases to work first.
Done when:
- A model may only order or pick among allowed steps; dates and rules still come from packs.
- Every plan is a Decision Card the verifier checks; the fixed schedule is the fallback.
- Conformance tests still pass.

Read AGENTS.md and docs/plans/S3-B-14-kaaval-model-planner.md first. Run `git fetch`, then create the branch feat/B-14-kaaval-model-planner from origin/main.

Rules:
- Follow AGENTS.md. Rules decide pass/fail, never a model; the browser never does money arithmetic; anything that leaves the app needs a person's recorded OK; never state ITC eligibility.
- If an API model or schema changes, change web/src/lib/story/types.ts in the same PR (backend/tests/test_s2_contract.py fails otherwise), and run `just types` if the generated types change.
- No secrets in code, logs or chat. Never read or print .env files; .env.example lists the variable names.
- Synthetic data only: no real bills, people or GSTINs.
- No English mid-flow on Tamil, Kannada or Hindi screens. Mark new wording in those languages NEEDS NATIVE REVIEW.
- Ask before adding a dependency.
- CI must be green. For web changes run `npm run lint` and `npm run build` in web/. For backend changes run `just test` and `just lint`.

Commit, push, and open a pull request titled "B-14: Kaaval model planner" that says what changed, how you checked it (for screens: on the Vercel preview, at phone and desktop width) and what is left. Do not merge it.
````

</details>

### B-15: E-invoice signed QR verification

**Owner:** Person 2 · **Size:** M · **Milestone:** Later · **Depends on:** nothing  
**Labels:** `lane:B`, `enhancement` · **Plan file:** `docs/plans/S3-B-15-e-invoice-signed-qr-verification.md`

**Why:** It would confirm an invoice is registered, but no official production public key had been found.

**Acceptance criteria**
- [ ] First re-check whether NIC or GSTN publishes the production key; if not, record that with the pages checked and stop.
- [ ] If it does: verify the QR payload's signature and show valid / invalid / not an e-invoice QR.
- [ ] Any new dependency is proposed and approved first.

<details><summary>Planning prompt</summary>

````text
You are working on LedgerGuard, in this repository. It turns a small business's bills into accountant-ready records and follows every GST discrepancy to human sign-off. It prepares and flags; it never files. The backend is FastAPI in backend/ (deployed on Render); the web app is Next.js in web/ (deployed on Vercel). The demo uses one synthetic business, id sri-murugan, with people ramesh (owner), lakshmi (bookkeeper) and prakash (CA), chosen by the X-Person-Id header.

Task B-15: E-invoice signed QR verification
Why: It would confirm an invoice is registered, but no official production public key had been found.
Done when:
- First re-check whether NIC or GSTN publishes the production key; if not, record that with the pages checked and stop.
- If it does: verify the QR payload's signature and show valid / invalid / not an e-invoice QR.
- Any new dependency is proposed and approved first.

Read these first:
- AGENTS.md (its rules override anything else)
- docs/plans/S2-backend-for-mock-v3.md (PR 9 plan, e-invoice)
- docs/plans/S2-live-data.md

Then write a short plan to docs/plans/S3-B-15-e-invoice-signed-qr-verification.md, using the headings in docs/plans/_TEMPLATE.md: goal, scenarios covered, contracts touched, steps (with the files and the test or check that proves each), out of scope, risks and open questions. Check the code before assuming an endpoint or field exists. Name any new dependency and why it is needed.

Do not write any code yet. Show me the plan and wait for my approval.
````

</details>

<details><summary>Starting prompt (after the plan is approved)</summary>

````text
You are working on LedgerGuard, in this repository. It turns a small business's bills into accountant-ready records and follows every GST discrepancy to human sign-off. It prepares and flags; it never files. The backend is FastAPI in backend/ (deployed on Render); the web app is Next.js in web/ (deployed on Vercel). The demo uses one synthetic business, id sri-murugan, with people ramesh (owner), lakshmi (bookkeeper) and prakash (CA), chosen by the X-Person-Id header.

The plan in docs/plans/S3-B-15-e-invoice-signed-qr-verification.md is approved. Build it.

Task B-15: E-invoice signed QR verification
Why: It would confirm an invoice is registered, but no official production public key had been found.
Done when:
- First re-check whether NIC or GSTN publishes the production key; if not, record that with the pages checked and stop.
- If it does: verify the QR payload's signature and show valid / invalid / not an e-invoice QR.
- Any new dependency is proposed and approved first.

Read AGENTS.md and docs/plans/S3-B-15-e-invoice-signed-qr-verification.md first. Run `git fetch`, then create the branch feat/B-15-e-invoice-signed-qr-verification from origin/main.

Rules:
- Follow AGENTS.md. Rules decide pass/fail, never a model; the browser never does money arithmetic; anything that leaves the app needs a person's recorded OK; never state ITC eligibility.
- If an API model or schema changes, change web/src/lib/story/types.ts in the same PR (backend/tests/test_s2_contract.py fails otherwise), and run `just types` if the generated types change.
- No secrets in code, logs or chat. Never read or print .env files; .env.example lists the variable names.
- Synthetic data only: no real bills, people or GSTINs.
- No English mid-flow on Tamil, Kannada or Hindi screens. Mark new wording in those languages NEEDS NATIVE REVIEW.
- Ask before adding a dependency.
- CI must be green. For web changes run `npm run lint` and `npm run build` in web/. For backend changes run `just test` and `just lint`.

Commit, push, and open a pull request titled "B-15: E-invoice signed QR verification" that says what changed, how you checked it (for screens: on the Vercel preview, at phone and desktop width) and what is left. Do not merge it.
````

</details>

### B-16: Confirm the outside services live: GSTIN providers and Lyzr data terms

**Owner:** Person 2 · **Size:** S · **Milestone:** Later · **Depends on:** nothing  
**Labels:** `lane:A`, `documentation` · **Plan file:** `docs/plans/S3-B-16-confirm-the-outside-services-live.md`

**Why:** No call to either GSTIN provider has been made with a real key, and Lyzr's data terms are unknown, so Lyzr is used for sample data only.

**Acceptance criteria**
- [ ] The repo owner runs just gstin-live once with their own GSTIN and key; differences from the recorded fixtures are fixed.
- [ ] Lyzr's retention and training terms are written down with their source; the sample-only limit stays unless they allow more.
- [ ] No key or real GSTIN is committed or logged.

<details><summary>Planning prompt</summary>

````text
You are working on LedgerGuard, in this repository. It turns a small business's bills into accountant-ready records and follows every GST discrepancy to human sign-off. It prepares and flags; it never files. The backend is FastAPI in backend/ (deployed on Render); the web app is Next.js in web/ (deployed on Vercel). The demo uses one synthetic business, id sri-murugan, with people ramesh (owner), lakshmi (bookkeeper) and prakash (CA), chosen by the X-Person-Id header.

Task B-16: Confirm the outside services live: GSTIN providers and Lyzr data terms
Why: No call to either GSTIN provider has been made with a real key, and Lyzr's data terms are unknown, so Lyzr is used for sample data only.
Done when:
- The repo owner runs just gstin-live once with their own GSTIN and key; differences from the recorded fixtures are fixed.
- Lyzr's retention and training terms are written down with their source; the sample-only limit stays unless they allow more.
- No key or real GSTIN is committed or logged.

Read these first:
- AGENTS.md (its rules override anything else)
- docs/plans/S2-live-data.md
- docs/adr/0006-lyzr-sample-only.md
- docs/plans/S2-backend-for-mock-v3.md (PR 8 plan)

Then write a short plan to docs/plans/S3-B-16-confirm-the-outside-services-live.md, using the headings in docs/plans/_TEMPLATE.md: goal, scenarios covered, contracts touched, steps (with the files and the test or check that proves each), out of scope, risks and open questions. Check the code before assuming an endpoint or field exists. Name any new dependency and why it is needed.

Do not write any code yet. Show me the plan and wait for my approval.
````

</details>

<details><summary>Starting prompt (after the plan is approved)</summary>

````text
You are working on LedgerGuard, in this repository. It turns a small business's bills into accountant-ready records and follows every GST discrepancy to human sign-off. It prepares and flags; it never files. The backend is FastAPI in backend/ (deployed on Render); the web app is Next.js in web/ (deployed on Vercel). The demo uses one synthetic business, id sri-murugan, with people ramesh (owner), lakshmi (bookkeeper) and prakash (CA), chosen by the X-Person-Id header.

The plan in docs/plans/S3-B-16-confirm-the-outside-services-live.md is approved. Build it.

Task B-16: Confirm the outside services live: GSTIN providers and Lyzr data terms
Why: No call to either GSTIN provider has been made with a real key, and Lyzr's data terms are unknown, so Lyzr is used for sample data only.
Done when:
- The repo owner runs just gstin-live once with their own GSTIN and key; differences from the recorded fixtures are fixed.
- Lyzr's retention and training terms are written down with their source; the sample-only limit stays unless they allow more.
- No key or real GSTIN is committed or logged.

Read AGENTS.md and docs/plans/S3-B-16-confirm-the-outside-services-live.md first. Run `git fetch`, then create the branch feat/B-16-confirm-the-outside-services-live from origin/main.

Rules:
- Follow AGENTS.md. Rules decide pass/fail, never a model; the browser never does money arithmetic; anything that leaves the app needs a person's recorded OK; never state ITC eligibility.
- If an API model or schema changes, change web/src/lib/story/types.ts in the same PR (backend/tests/test_s2_contract.py fails otherwise), and run `just types` if the generated types change.
- No secrets in code, logs or chat. Never read or print .env files; .env.example lists the variable names.
- Synthetic data only: no real bills, people or GSTINs.
- No English mid-flow on Tamil, Kannada or Hindi screens. Mark new wording in those languages NEEDS NATIVE REVIEW.
- Ask before adding a dependency.
- CI must be green. For web changes run `npm run lint` and `npm run build` in web/. For backend changes run `just test` and `just lint`.

Commit, push, and open a pull request titled "B-16: Confirm the outside services live: GSTIN providers and Lyzr data terms" that says what changed, how you checked it (for screens: on the Vercel preview, at phone and desktop width) and what is left. Do not merge it.
````

</details>

### B-17: Contract and database follow-ups from the PR #24 review

**Owner:** Person 2 · **Size:** L · **Milestone:** Later · **Depends on:** nothing · **Existing issue:** #25  
**Labels:** `contract` · **Plan file:** `docs/plans/S3-B-17-contract-and-database-follow-ups.md`

**Why:** Gaps in the first contracts that grow riskier once real data arrives. Rule-pack immutability from this list is already done (PR 11).

**Acceptance criteria**
- [ ] Rule-pack schema: VERIFIED needs a full source; version > 1 needs supersedes; date patterns; effective_to defined; per-pack value schema; consider a rule_result_packs table.
- [ ] API: pagination, declared error models and 501s, typed evidence_refs, a message field for hedged wording, one public passport identifier.
- [ ] Database: TRUNCATE blocked on all immutable tables, size and sha256 CHECKs, remaining mutable evidence tables, approvals.action_type as an enum, consistent actor identity.
- [ ] Money tests run on Postgres; nits 16-20 and the snapshot_as_of null mismatch are resolved.
- [ ] Split into several contract PRs; a released rule pack gets a new version, never an edit. Each item is first checked against today's code.

<details><summary>Planning prompt</summary>

````text
You are working on LedgerGuard, in this repository. It turns a small business's bills into accountant-ready records and follows every GST discrepancy to human sign-off. It prepares and flags; it never files. The backend is FastAPI in backend/ (deployed on Render); the web app is Next.js in web/ (deployed on Vercel). The demo uses one synthetic business, id sri-murugan, with people ramesh (owner), lakshmi (bookkeeper) and prakash (CA), chosen by the X-Person-Id header.

Task B-17: Contract and database follow-ups from the PR #24 review
Why: Gaps in the first contracts that grow riskier once real data arrives. Rule-pack immutability from this list is already done (PR 11).
Done when:
- Rule-pack schema: VERIFIED needs a full source; version > 1 needs supersedes; date patterns; effective_to defined; per-pack value schema; consider a rule_result_packs table.
- API: pagination, declared error models and 501s, typed evidence_refs, a message field for hedged wording, one public passport identifier.
- Database: TRUNCATE blocked on all immutable tables, size and sha256 CHECKs, remaining mutable evidence tables, approvals.action_type as an enum, consistent actor identity.
- Money tests run on Postgres; nits 16-20 and the snapshot_as_of null mismatch are resolved.
- Split into several contract PRs; a released rule pack gets a new version, never an edit. Each item is first checked against today's code.

Read these first:
- AGENTS.md (its rules override anything else)
- GitHub issue 25 and its comments (gh issue view 25 --comments)
- schemas/rule_pack.schema.json
- backend/app/api/models/
- rulepacks/manifest.sha256

Then write a short plan to docs/plans/S3-B-17-contract-and-database-follow-ups.md, using the headings in docs/plans/_TEMPLATE.md: goal, scenarios covered, contracts touched, steps (with the files and the test or check that proves each), out of scope, risks and open questions. Check the code before assuming an endpoint or field exists. Name any new dependency and why it is needed.

Do not write any code yet. Show me the plan and wait for my approval.
````

</details>

<details><summary>Starting prompt (after the plan is approved)</summary>

````text
You are working on LedgerGuard, in this repository. It turns a small business's bills into accountant-ready records and follows every GST discrepancy to human sign-off. It prepares and flags; it never files. The backend is FastAPI in backend/ (deployed on Render); the web app is Next.js in web/ (deployed on Vercel). The demo uses one synthetic business, id sri-murugan, with people ramesh (owner), lakshmi (bookkeeper) and prakash (CA), chosen by the X-Person-Id header.

The plan in docs/plans/S3-B-17-contract-and-database-follow-ups.md is approved. Build it.

Task B-17: Contract and database follow-ups from the PR #24 review
Why: Gaps in the first contracts that grow riskier once real data arrives. Rule-pack immutability from this list is already done (PR 11).
Done when:
- Rule-pack schema: VERIFIED needs a full source; version > 1 needs supersedes; date patterns; effective_to defined; per-pack value schema; consider a rule_result_packs table.
- API: pagination, declared error models and 501s, typed evidence_refs, a message field for hedged wording, one public passport identifier.
- Database: TRUNCATE blocked on all immutable tables, size and sha256 CHECKs, remaining mutable evidence tables, approvals.action_type as an enum, consistent actor identity.
- Money tests run on Postgres; nits 16-20 and the snapshot_as_of null mismatch are resolved.
- Split into several contract PRs; a released rule pack gets a new version, never an edit. Each item is first checked against today's code.

Read AGENTS.md and docs/plans/S3-B-17-contract-and-database-follow-ups.md first. Run `git fetch`, then create the branch feat/B-17-contract-and-database-follow-ups from origin/main.

Rules:
- Follow AGENTS.md. Rules decide pass/fail, never a model; the browser never does money arithmetic; anything that leaves the app needs a person's recorded OK; never state ITC eligibility.
- If an API model or schema changes, change web/src/lib/story/types.ts in the same PR (backend/tests/test_s2_contract.py fails otherwise), and run `just types` if the generated types change.
- No secrets in code, logs or chat. Never read or print .env files; .env.example lists the variable names.
- Synthetic data only: no real bills, people or GSTINs.
- No English mid-flow on Tamil, Kannada or Hindi screens. Mark new wording in those languages NEEDS NATIVE REVIEW.
- Ask before adding a dependency.
- CI must be green. For web changes run `npm run lint` and `npm run build` in web/. For backend changes run `just test` and `just lint`.

Commit, push, and open a pull request titled "B-17: Contract and database follow-ups from the PR #24 review" that says what changed, how you checked it (for screens: on the Vercel preview, at phone and desktop width) and what is left. Do not merge it.
````

</details>

### B-18: GSP test-environment adapter for GSTR-2B and GSTIN search

**Owner:** Person 2 · **Size:** L · **Milestone:** Later · **Depends on:** nothing · **Existing issue:** #26  
**Labels:** `lane:A`, `S10` · **Plan file:** `docs/plans/S3-B-18-gsp-test-environment-adapter-for.md`

**Why:** Shows the path from uploaded files to a real data provider, with test data only.

**Acceptance criteria**
- [ ] A GstDataSource port with FileUpload (default) and GspTestEnv, which refuses non-test keys.
- [ ] Recorded fixtures; a parity test gives the same records and rule results through both.
- [ ] The UI labels the data 'GSP test environment - mock data'. Without GSP_* variables FileUpload is used. Read only.

<details><summary>Planning prompt</summary>

````text
You are working on LedgerGuard, in this repository. It turns a small business's bills into accountant-ready records and follows every GST discrepancy to human sign-off. It prepares and flags; it never files. The backend is FastAPI in backend/ (deployed on Render); the web app is Next.js in web/ (deployed on Vercel). The demo uses one synthetic business, id sri-murugan, with people ramesh (owner), lakshmi (bookkeeper) and prakash (CA), chosen by the X-Person-Id header.

Task B-18: GSP test-environment adapter for GSTR-2B and GSTIN search
Why: Shows the path from uploaded files to a real data provider, with test data only.
Done when:
- A GstDataSource port with FileUpload (default) and GspTestEnv, which refuses non-test keys.
- Recorded fixtures; a parity test gives the same records and rule results through both.
- The UI labels the data 'GSP test environment - mock data'. Without GSP_* variables FileUpload is used. Read only.

Read these first:
- AGENTS.md (its rules override anything else)
- GitHub issue 26 (gh issue view 26)
- .env.example
- docs/adr/0007-no-portal-access.md

Then write a short plan to docs/plans/S3-B-18-gsp-test-environment-adapter-for.md, using the headings in docs/plans/_TEMPLATE.md: goal, scenarios covered, contracts touched, steps (with the files and the test or check that proves each), out of scope, risks and open questions. Check the code before assuming an endpoint or field exists. Name any new dependency and why it is needed.

Do not write any code yet. Show me the plan and wait for my approval.
````

</details>

<details><summary>Starting prompt (after the plan is approved)</summary>

````text
You are working on LedgerGuard, in this repository. It turns a small business's bills into accountant-ready records and follows every GST discrepancy to human sign-off. It prepares and flags; it never files. The backend is FastAPI in backend/ (deployed on Render); the web app is Next.js in web/ (deployed on Vercel). The demo uses one synthetic business, id sri-murugan, with people ramesh (owner), lakshmi (bookkeeper) and prakash (CA), chosen by the X-Person-Id header.

The plan in docs/plans/S3-B-18-gsp-test-environment-adapter-for.md is approved. Build it.

Task B-18: GSP test-environment adapter for GSTR-2B and GSTIN search
Why: Shows the path from uploaded files to a real data provider, with test data only.
Done when:
- A GstDataSource port with FileUpload (default) and GspTestEnv, which refuses non-test keys.
- Recorded fixtures; a parity test gives the same records and rule results through both.
- The UI labels the data 'GSP test environment - mock data'. Without GSP_* variables FileUpload is used. Read only.

Read AGENTS.md and docs/plans/S3-B-18-gsp-test-environment-adapter-for.md first. Run `git fetch`, then create the branch feat/B-18-gsp-test-environment-adapter-for from origin/main.

Rules:
- Follow AGENTS.md. Rules decide pass/fail, never a model; the browser never does money arithmetic; anything that leaves the app needs a person's recorded OK; never state ITC eligibility.
- If an API model or schema changes, change web/src/lib/story/types.ts in the same PR (backend/tests/test_s2_contract.py fails otherwise), and run `just types` if the generated types change.
- No secrets in code, logs or chat. Never read or print .env files; .env.example lists the variable names.
- Synthetic data only: no real bills, people or GSTINs.
- No English mid-flow on Tamil, Kannada or Hindi screens. Mark new wording in those languages NEEDS NATIVE REVIEW.
- Ask before adding a dependency.
- CI must be green. For web changes run `npm run lint` and `npm run build` in web/. For backend changes run `just test` and `just lint`.

Commit, push, and open a pull request titled "B-18: GSP test-environment adapter for GSTR-2B and GSTIN search" that says what changed, how you checked it (for screens: on the Vercel preview, at phone and desktop width) and what is left. Do not merge it.
````

</details>

### B-19: Real sign-in

**Owner:** Person 2 · **Size:** L · **Milestone:** Later · **Depends on:** B-07  
**Labels:** `lane:A`, `contract` · **Plan file:** `docs/plans/S3-B-19-real-sign-in.md`

**Why:** The demo header is not a password, so no real business can use the app.

**Acceptance criteria**
- [ ] A person signs in with a mobile OTP; the session decides who they are and which business, replacing X-Person-Id and client_id for real businesses.
- [ ] The permissions matrix and its test cover the new callers; sample demo access still works.
- [ ] The provider and any new dependency are proposed and approved first.

<details><summary>Planning prompt</summary>

````text
You are working on LedgerGuard, in this repository. It turns a small business's bills into accountant-ready records and follows every GST discrepancy to human sign-off. It prepares and flags; it never files. The backend is FastAPI in backend/ (deployed on Render); the web app is Next.js in web/ (deployed on Vercel). The demo uses one synthetic business, id sri-murugan, with people ramesh (owner), lakshmi (bookkeeper) and prakash (CA), chosen by the X-Person-Id header.

Task B-19: Real sign-in
Why: The demo header is not a password, so no real business can use the app.
Done when:
- A person signs in with a mobile OTP; the session decides who they are and which business, replacing X-Person-Id and client_id for real businesses.
- The permissions matrix and its test cover the new callers; sample demo access still works.
- The provider and any new dependency are proposed and approved first.

This depends on: B-07 "Per-person demo copies". Check in the code and git log that they are merged into main; if not, say so before planning further.

Read these first:
- AGENTS.md (its rules override anything else)
- docs/permissions.md
- docs/plans/S2-backend-for-mock-v3.md (D2; PR 7 'Limits to know'; PR 11)
- docs/runbook.md

Then write a short plan to docs/plans/S3-B-19-real-sign-in.md, using the headings in docs/plans/_TEMPLATE.md: goal, scenarios covered, contracts touched, steps (with the files and the test or check that proves each), out of scope, risks and open questions. Check the code before assuming an endpoint or field exists. Name any new dependency and why it is needed.

Do not write any code yet. Show me the plan and wait for my approval.
````

</details>

<details><summary>Starting prompt (after the plan is approved)</summary>

````text
You are working on LedgerGuard, in this repository. It turns a small business's bills into accountant-ready records and follows every GST discrepancy to human sign-off. It prepares and flags; it never files. The backend is FastAPI in backend/ (deployed on Render); the web app is Next.js in web/ (deployed on Vercel). The demo uses one synthetic business, id sri-murugan, with people ramesh (owner), lakshmi (bookkeeper) and prakash (CA), chosen by the X-Person-Id header.

The plan in docs/plans/S3-B-19-real-sign-in.md is approved. Build it.

Task B-19: Real sign-in
Why: The demo header is not a password, so no real business can use the app.
Done when:
- A person signs in with a mobile OTP; the session decides who they are and which business, replacing X-Person-Id and client_id for real businesses.
- The permissions matrix and its test cover the new callers; sample demo access still works.
- The provider and any new dependency are proposed and approved first.

Read AGENTS.md and docs/plans/S3-B-19-real-sign-in.md first. Run `git fetch`, then create the branch feat/B-19-real-sign-in from origin/main.

Rules:
- Follow AGENTS.md. Rules decide pass/fail, never a model; the browser never does money arithmetic; anything that leaves the app needs a person's recorded OK; never state ITC eligibility.
- If an API model or schema changes, change web/src/lib/story/types.ts in the same PR (backend/tests/test_s2_contract.py fails otherwise), and run `just types` if the generated types change.
- No secrets in code, logs or chat. Never read or print .env files; .env.example lists the variable names.
- Synthetic data only: no real bills, people or GSTINs.
- No English mid-flow on Tamil, Kannada or Hindi screens. Mark new wording in those languages NEEDS NATIVE REVIEW.
- Ask before adding a dependency.
- CI must be green. For web changes run `npm run lint` and `npm run build` in web/. For backend changes run `just test` and `just lint`.

Commit, push, and open a pull request titled "B-19: Real sign-in" that says what changed, how you checked it (for screens: on the Vercel preview, at phone and desktop width) and what is left. Do not merge it.
````

</details>

### B-20: Read the GST registration certificate for onboarding

**Owner:** Person 2 · **Size:** M · **Milestone:** Later · **Depends on:** F-11  
**Labels:** `lane:A`, `enhancement` · **Plan file:** `docs/plans/S3-B-20-read-the-gst-registration-certificate.md`

**Why:** Onboarding only simulates reading the certificate.

**Acceptance criteria**
- [ ] An uploaded REG-06 is classified and read, with per-field confidence; the person confirms each field.
- [ ] Document text is treated as data (injection tests); synthetic certificates only.
- [ ] The onboarding screen uses it; types.ts updated.

<details><summary>Planning prompt</summary>

````text
You are working on LedgerGuard, in this repository. It turns a small business's bills into accountant-ready records and follows every GST discrepancy to human sign-off. It prepares and flags; it never files. The backend is FastAPI in backend/ (deployed on Render); the web app is Next.js in web/ (deployed on Vercel). The demo uses one synthetic business, id sri-murugan, with people ramesh (owner), lakshmi (bookkeeper) and prakash (CA), chosen by the X-Person-Id header.

Task B-20: Read the GST registration certificate for onboarding
Why: Onboarding only simulates reading the certificate.
Done when:
- An uploaded REG-06 is classified and read, with per-field confidence; the person confirms each field.
- Document text is treated as data (injection tests); synthetic certificates only.
- The onboarding screen uses it; types.ts updated.

This depends on: F-11 "Onboarding 1: mobile and OTP, GST certificate, GSTIN check with consent". Check in the code and git log that they are merged into main; if not, say so before planning further.

Read these first:
- AGENTS.md (its rules override anything else)
- backend/app/agents/document.py
- docs/plans/S3-frontend-app.md (section 3.5)
- docs/howto/add-prompt.md

Then write a short plan to docs/plans/S3-B-20-read-the-gst-registration-certificate.md, using the headings in docs/plans/_TEMPLATE.md: goal, scenarios covered, contracts touched, steps (with the files and the test or check that proves each), out of scope, risks and open questions. Check the code before assuming an endpoint or field exists. Name any new dependency and why it is needed.

Do not write any code yet. Show me the plan and wait for my approval.
````

</details>

<details><summary>Starting prompt (after the plan is approved)</summary>

````text
You are working on LedgerGuard, in this repository. It turns a small business's bills into accountant-ready records and follows every GST discrepancy to human sign-off. It prepares and flags; it never files. The backend is FastAPI in backend/ (deployed on Render); the web app is Next.js in web/ (deployed on Vercel). The demo uses one synthetic business, id sri-murugan, with people ramesh (owner), lakshmi (bookkeeper) and prakash (CA), chosen by the X-Person-Id header.

The plan in docs/plans/S3-B-20-read-the-gst-registration-certificate.md is approved. Build it.

Task B-20: Read the GST registration certificate for onboarding
Why: Onboarding only simulates reading the certificate.
Done when:
- An uploaded REG-06 is classified and read, with per-field confidence; the person confirms each field.
- Document text is treated as data (injection tests); synthetic certificates only.
- The onboarding screen uses it; types.ts updated.

Read AGENTS.md and docs/plans/S3-B-20-read-the-gst-registration-certificate.md first. Run `git fetch`, then create the branch feat/B-20-read-the-gst-registration-certificate from origin/main.

Rules:
- Follow AGENTS.md. Rules decide pass/fail, never a model; the browser never does money arithmetic; anything that leaves the app needs a person's recorded OK; never state ITC eligibility.
- If an API model or schema changes, change web/src/lib/story/types.ts in the same PR (backend/tests/test_s2_contract.py fails otherwise), and run `just types` if the generated types change.
- No secrets in code, logs or chat. Never read or print .env files; .env.example lists the variable names.
- Synthetic data only: no real bills, people or GSTINs.
- No English mid-flow on Tamil, Kannada or Hindi screens. Mark new wording in those languages NEEDS NATIVE REVIEW.
- Ask before adding a dependency.
- CI must be green. For web changes run `npm run lint` and `npm run build` in web/. For backend changes run `just test` and `just lint`.

Commit, push, and open a pull request titled "B-20: Read the GST registration certificate for onboarding" that says what changed, how you checked it (for screens: on the Vercel preview, at phone and desktop width) and what is left. Do not merge it.
````

</details>
