# S3-frontend-app plan

Lane: C (with A/B for the backend gaps) · Issue: none (user brief, 11 Dec 2026) · Author: kaniskapraba-007 · Date: 2026-12-11

## Goal
Turn the mock v3 screens into the full app: every role's screen reads and writes the live API, in four languages, with honest states when something is slow, off or simulated. Submission is 15 Dec 2026 (check the exact time); the prototype must be live by Mon 14 Dec, 12:00.

The work is split into issues in [docs/issues-backlog.md](../issues-backlog.md); IDs like `F-03` below point there.

## Scenarios and requirements covered
NS-04, NS-10, NS-12, NS-25, NS-26, NS-27; RQ-11, RQ-16, RQ-22, RQ-23; K5, K6, K7.

## Contracts touched
None in this document. Changes that issues will need, each in its own contract PR with `web/src/lib/story/types.ts`:
- speech endpoints (B-04);
- the web's way to reach the upload routes for the sample business (B-01): they take a numeric `client_id`, and no screen endpoint returns it;
- WhatsApp consent and send (B-05);
- per-person demo copies (B-07), if it adds anything the web sends.

---

## 1. Product principles

1. **Four languages, one per person.** Tamil, Kannada, Hindi, English. Each person has their own language (defaults: owner and bookkeeper Tamil, CA English). Their explicit pick wins, is saved with `PUT /api/me/prefs`, and survives reloads, role changes and a demo reset. The language never flips mid-flow: no English sentence on a Tamil, Kannada or Hindi screen (GST terms such as GSTR-2B excepted). The supplier-message language is a separate setting per supplier, shown as a chip on the message.
2. **Bookkeeper naming.** Bookkeeper / கணக்கர் / ಲೆಕ್ಕಿಗ / मुनीम. Never "Munim" in English. The assistant is Kaaval; agent names are translated from their `id`.
3. **Visual first, few words.** One screen, one number, one action. Icons plus shape for state, never colour alone. Kaaval says one line. Detail sits behind "Why?".
4. **Mobile and desktop are separate layouts.** They share data and small parts (amount, badge, button), not page structure. A change to the CA's desktop table must not move anything on the owner's phone. The owner is designed at 390px first; the CA at 1440px first.
5. **Hands-free where it helps.** Hear the numbers; ask a question by voice. Never take an amount from voice without showing it as digits for a tap.
6. **Every AI text is marked.** Text carrying `aiWritten` shows "AI-written" with its `facts` listed under it. `aiWritten.fallback: true` shows "Standard wording" instead.
7. **A person approves anything that leaves the app.** Messages are opened and sent by the owner. The app shows whose OK, with date and time. It never files, pays, changes an original amount or says whether ITC is allowed ("potential reconciliation issue"; "held for the CA's decision", never "blocked").
8. **Honest labels.** "Sample data" on every screen of a sample business; "Simulated" on OTP, supplier page and anything else that is not real.
9. **Money is a string from the server.** The browser formats it and never adds, subtracts or compares it to decide anything.

---

## 2. Shared behaviour on every screen

**Calls.** Base URL `NEXT_PUBLIC_API_URL`; header `X-Person-Id` (a person of the sample business: `ramesh`, `karthik`, `lakshmi`, `prakash`); business id `sri-murugan`; `as_of=yyyy-mm-dd` from the demo date. There is no real sign-in ([permissions.md](../permissions.md)).

| State | When | What the screen shows | How the web knows |
|---|---|---|---|
| Loading | Any fetch | A skeleton in the page's shape. After 5 s: "Waking up, about a minute" (the free server sleeps) | Request pending |
| Empty | Nothing to show | One line and an icon, in the person's language, saying what will appear and when | Empty list |
| Error | Network, 5xx | "Couldn't load" and Retry. Last good data stays visible, marked with its time | Failed request |
| Refused | 403, 409 | The reason in the person's language; nothing changes on screen | Status code |
| Too many | 429 | "Try again in N minutes" | `Retry-After` |
| Old copy | 410 | "The demo was reset" and a Reload button | Status code |
| Kill switch on | Agents paused | A banner: "Kaaval is paused. Nothing new will be drafted." Reading and recording still work | `GET /health/deep` → `killSwitch`, checked on load; paused steps also appear in the feed |
| Model fallback used | A model failed or is off | The text shows "Standard wording" instead of "AI-written"; facts stay | `aiWritten.fallback`, `Explanation.fallback`, `DecisionModel.fallback` |
| Practice upload | A visitor's own file in demo mode | "Practice upload: read and checked, not counted in this month" ([ADR 5](../adr/0005-practice-uploads.md)) | An uploaded document of a sample business with no data badge |
| Sample data | Sample business | A "Sample data" mark in the header and beside figures | `business.sample`, `badge: "SAMPLE"`, `Me.demo` |
| Outside the data window | Date past the sample | "Sample business, data up to 14 Jan 2027" | `dataWindow` |

Each screen below lists only what differs. "All shared states" means the table above applies.

**Acceptance for every screen:** works at 390px and 1440px; passes `npm run lint` (includes the i18n key check) and `npm run build`; no English on ta/kn/hi; touch targets at least 44px; respects reduced motion.

---

## 3. Screens by role

Routes are under `/[locale]/` unless noted. **New** marks a route that doesn't exist yet.

### 3.1 Owner (Ramesh, phone first)

#### O-1 Khata (home) · `/khata` · F-02
- **Purpose:** the month in four numbers, and why.
- **API:** `GET /api/businesses/{id}/snapshot` (`month`, `calendar`, `cases`, `close`); `GET /api/businesses/{id}/figures/{period}/trace` for "Why?".
- **States:** all shared. Empty: no bills yet → "Photograph your first bill". `month.basis: estimate_ims` shows "Estimate until the 14th".
- **Accept:** on 14 Dec shows ₹90,600 / ₹59,000 / ₹9,000 / ₹31,600 from the API; "Why?" on each number lists its bills and records from the trace; "stuck" says when it comes back and links to the case; the CA's "not blocked" decision changes it to ₹62,600 / ₹28,000.

#### O-2 What needs me · `/needs` **New** (and a block on `/khata`) · F-03
- **Purpose:** everything waiting for this person, most urgent first.
- **API:** snapshot `proposals` (pending, `approverRoles` includes my role), open questions (`confirm_reading`, `confirm_match`).
- **States:** all shared. Empty: "Nothing needs you" with the next date Kaaval will check.
- **Accept:** each item has one primary button and "Why?"; the count matches Telegram's `/needs` for the same date; an item disappears only when the API says it's decided.

#### O-3 Approvals and case flows · `/case/[caseId]`, `/send`, `/why`, `/closed` · F-04
- **Purpose:** approve and send a supplier message, answer the unknown record, handle the rate case, see closure.
- **API:** snapshot, `GET /api/cases/{id}`, `GET /api/decisions/{id}`, `POST /api/businesses/{id}/actions` (`proposal_approved`, `proposal_skipped`, `message_opened`, `message_sent`, `call_chosen`, `unknown_decided`, `unknown_decision_undone`, `capture_confirmed`, `capture_corrected`, `deposit_confirmed`, `step_undone`), `GET /api/cases/{id}/supplier-link`.
- **States:** all shared. Kill switch: existing drafts can still be approved; no new draft arrives. Fallback draft: "Standard wording". A case the contract doesn't list (A-117, `gstin-hosur-007`) opens from its proposal using `params.billId`.
- **Accept:** the draft is shown in the supplier's language with a meaning line in the owner's; nothing opens WhatsApp without the owner's tap; after approval the screen shows "Approved by Ramesh, <date, time>"; "Sent? Yes / Not yet" records only on Yes; a case shows closed only when the API shows `verifiedOn`.

#### O-4 Uploads · `/capture`, `/upload`, `/bills`, `/bills/[id]` · F-07
- **Purpose:** photograph a bill, see what was read, confirm or correct it.
- **API:** `POST /documents`, `POST /documents/{id}/process`, `GET /documents`, `GET /documents/{id}`, `/results`, `/extractions`; image from the snapshot's `imageUrl` (`/bill-images/<token>`, expires in 15–30 minutes; on 410 reload the snapshot).
- **States:** all shared. Reading: "Still reading". Kill switch: "Stored. It will be read later." Practice upload label. Not a bill: told politely. Low confidence: the field is highlighted and asked.
- **Accept:** a Hosur sample bill uploaded from a phone shows its fields and check results; nothing is saved as confirmed without a tap; the original is never replaced (a correction is a new version).

#### O-5 Ask Kaaval · `/ask` **New** (sheet on phone, side panel on desktop) · F-05
- **Purpose:** a question about this business, answered from its own facts.
- **API:** `POST /api/businesses/{id}/ask` `{question, lang}`.
- **States:** all shared. Refused (`refused.reason`: eligibility, legal advice, filing, out of scope): a kind refusal and "Ask your CA". Fallback or kill switch: the facts are still listed.
- **Accept:** every answer shows "AI-written" or "Standard wording" with its facts, cited ones marked; "Can I claim this credit?" is refused; three suggested questions as chips; no chat history is implied (each question stands alone).

#### O-6 What Kaaval did · `/activity` · F-06
- **Purpose:** the month's plan, every step, what it wants to do, what it has learned.
- **API:** snapshot `plan`, `feed`, `proposals`, `learnedRules`; `GET /api/decisions/{id}`; actions `rule_accepted`, `rule_declined`, `step_undone`, `capture_corrected`.
- **States:** all shared. Empty plan: "The first check is on the 8th". Kill switch: paused lines in the feed. Undo refused (409): the reason.
- **Accept:** every step has "Why did you do this?" with its explanation; L2 steps show whose OK and when; L0–L1 steps offer Undo only where the API allows; the learning demo works (confirm S-212 on 14 Dec, accept the rule, step to 14 Jan, S-231 shows `rule_applied` with Undo).

### 3.2 Bookkeeper (Lakshmi) · `/desk` · F-09

- **Purpose:** a work queue: questions to answer, portal steps to record, files to upload.
- **API:** snapshot `proposals`, `cases`, `uploads`; actions `capture_corrected`, `portal_action_recorded`, `proposal_skipped`, `capture_confirmed`; `POST /api/businesses/{id}/imports?kind=…&period=…`; `GET /api/decisions/{id}`.
- **A-117 follow-up:** the bill's printed GSTIN fails its check. Question `confirm_reading` on `hosur-007`, field `supplier_gstin`: `printed_wrong` (a corrected-bill request is then drafted for the owner) or `read_wrong` (type the right GSTIN; the case closes as not an issue, in her name).
- **Candidate matches:** `confirm_match` ("is this government record this bill?"), two big answers, answered with `capture_corrected` and `field: return_record:<id>`. Accepting then offers a numbering rule.
- **States:** all shared. Empty: "Done for today". Kill switch: the answer is recorded, and the screen says no draft will follow. Import refused: the importer's reason.
- **Accept:** the order holds (the owner sees no corrected-bill request until she answers `printed_wrong`); bill and record are shown side by side for a candidate; each upload row shows SAMPLE or uploaded, who and when; owner-only buttons are not shown to her.

### 3.3 CA (Prakash, desktop first, English) · `/ca`, `/ca/passport/[id]` · F-10

- **Purpose:** decide what only a CA may decide, with evidence, and sign off.
- **API:** snapshot (`caFlags`, `cases`, `feed`, `close`, `passportId`); `GET /api/businesses/{id}/figures/{period}/trace`; `GET /api/decisions/{id}`; actions `ca_decided`, `case_closed`, `rule_ca_approved`, `signed_off`. `GET /passports*` answers 501, so the month's pack is built from the snapshot.
- **Tiles decision (₹3,600, bill `sms-007`):** the CA picks an option and writes a note. Before that every screen says "held for the CA's decision". "Not blocked" moves the owner's numbers to ₹62,600 and ₹28,000.
- **A-045 release (`rate-hosur-004`):** the bill is held (printed rate differs from the rule pack). The CA closes it with a note that accepts the printed rate, which lets the bill count. (Linking a revised invoice isn't possible yet: B-08.)
- **Passport closing:** `case_closed` with a note, per case; sign-off for the period.
- **Case notes:** each case's `caNotes[]` and the agent's note from the 20th, marked AI-written or standard wording.
- **States:** all shared. Empty: "No decisions waiting". UNVERIFIED rule packs shown as such.
- **Accept:** each decision shows evidence → rule (with pack status) → arithmetic → decision; every decision records who and when and shows it; sign-off is disabled while a flag is undecided; a figure's trace lines add up on screen as the API gives them.

### 3.4 Supplier (no login, supplier's language) · `/s/[token]` **New** · F-08

- **Purpose:** "Your bill isn't in your return yet." Two answers: Added it / Something's wrong.
- **API:** `GET /api/supplier-responses/{token}`, `POST /api/supplier-responses/{token}` `{choice, note?}`. The owner gets the link from `GET /api/cases/{id}/supplier-link`.
- **States:** loading; bad or expired token: "This link no longer works"; already answered or sent: a thank-you; 429; error. Always labelled "Simulated". No kill-switch banner, no other business data.
- **Accept:** `/s/<token>` opens without sign-in in the `lang` the API gives; shows only business name, supplier name, bill number, date and total; a one-line privacy notice; the owner's case shows "supplier says added" and does not close.

### 3.5 Onboarding · `/welcome` **New** (from `/start`) · F-11, F-12

Simulated until real sign-in exists; every step says so, and ends in the sample business.

| Step | What | API | Accept |
|---|---|---|---|
| 1 Mobile and OTP | Number, 6-digit code | None (simulated) | No SMS is sent; the code is shown on screen; nothing is stored on a server |
| 2 GST registration certificate (REG-06) | Photo of a synthetic certificate stamped SAMPLE; fields confirmed one by one | None for reading (simulated; real reading is B-20) | Never asks for Aadhaar or a portal password |
| 3 GSTIN check | Check the GSTIN, with the consent line | `POST /api/gstin/check` `{businessId, gstin, subject: "own_business", consentId?, pincode?}` | On `consent_needed`, shows `consentNotice.text` and asks; shows the `live` / `test` / `offline` label; a check-digit mismatch says "please look again", not "wrong" |
| 4 Udyam (optional) | Number and classification | None | Shows only what is printed on the certificate; no thresholds, no skip penalty |
| 5 Data path | Fresh start / I have history / through my CA | None (simulated); history uses the bookkeeper's imports | Three large choices; each says what happens next |
| 6 Invites | Bookkeeper and CA by WhatsApp link | None (`wa.me/?text=`) | The owner sends it; no number is pre-filled |

States: loading, error, 429 on the GSTIN check, sample label. Leaving and returning resumes at the same step.

### 3.6 Connections and consents · `/connections` **New** · F-13

- **Purpose:** what the app can reach, who allowed it, and how to stop it.
- **API:** `GET /api/me/channels`, `POST /api/me/channels/telegram/link`, `DELETE /api/me/channels/{channel}`.
- **Telegram:** show Connect only if `available` includes `telegram`; open `deepLink` (10 minutes, one use); show "Connected" and Disconnect.
- **WhatsApp:** "Opens your own WhatsApp; you press send" until B-05. After it: supplier consent and send (F-21).
- **GSTIN lookup consent:** the notice text, which service is named, and that it is asked at the time of a lookup. There is no revoke endpoint, so the screen doesn't offer one.
- **GST portal and bank:** one "Coming" card each. No fake connect.
- **Accept:** a chat linked from a phone answers `/numbers`; Disconnect stops it; linked Telegram chats survive a demo reset (`test_s3_telegram_the_link_survives_a_demo_reset`).

### 3.7 Settings · `/settings` **New** · F-14

- **Purpose:** this person's language and voice.
- **API:** `GET /api/me`, `PUT /api/me/prefs` `{lang}`. Voice on or off is stored on the device.
- **Accept:** changing language applies at once, on every screen, and after reload; it doesn't change anyone else's; with voice off, nothing speaks and no mic is shown.

### 3.8 Agents · `/agents` **New** · F-15

- **Purpose:** who does what, and what they can never do.
- **API:** `GET /api/agents`.
- **Content:** per agent: translated name and job, tools grouped by `toolKinds` (looks / changes the app / reaches outside), `maxLevel` as plain words (L0 looks, L1 changes things you can undo, L2 asks you first), prompt ids and versions behind "Details". One line: no agent can file, pay or decide your credit.
- **States:** loading, error. No empty state.
- **Accept:** five agents from the API, nothing hard-coded except translations.

### 3.9 Audit check · `/audit` **New** · F-16

- **Purpose:** show that the record hasn't been changed.
- **API:** `GET /api/audit/verify?chain=…`.
- **States:** loading; ok (number of events); broken (the first event that fails, in red); 404 chain; 429.
- **Accept:** reachable from a case and the passport with that chain pre-filled; says what is checked in one line; works with the tamper demo.

### 3.10 Demo date stepper (sample only) · in the Demo menu · F-17

- **Purpose:** walk the month: 9, 10, 11, 14, 20 Dec, 14 Jan.
- **API:** `GET …/snapshot?as_of=` (reading runs the due agent steps once), `POST …/demo/reset`.
- **States:** "Kaaval is catching up" while a step runs; 429 (nothing ran); 410 after someone else's reset.
- **Accept:** shown only when `Me.demo` and `business.sample`; Reset makes a fresh copy and switches to its `businessId`; stepping back shows the earlier state.

---

## 4. The mock-to-live swap

Today `NEXT_PUBLIC_USE_MOCK=true` serves story screens from fixtures, and `MockGate` blocks them otherwise. The swap changes `web/src/lib/story/repo.ts` and a few screens that import mock files directly.

**Rule:** every step is checked on a **Vercel preview** (`NEXT_PUBLIC_USE_MOCK=false`, `NEXT_PUBLIC_API_URL` = the Render API, `NEXT_PUBLIC_DEMO_PERSON_ID=ramesh`, the preview's origin in `CORS_ALLOWED_ORIGINS`) on a phone, before production changes. Run `just smoke-live <api>` first. The mock stays switchable until the last step.

| Order | Screen or part | Mock source it replaces | Live endpoint | Issue |
|---|---|---|---|---|
| 1 | Repo reads, person, loading and error states | `mock/story/snapshot.ts` (`buildSnapshot`), `mock/story/store.ts` | `GET /api/businesses/{id}/snapshot`, `GET /api/me` | F-01 |
| 2 | Demo date and reset | `store.ts` (`STORY_DATES`, `resetStory`) | `?as_of=`, `POST …/demo/reset` | F-17 |
| 3 | Khata and its "Why?" | snapshot builder; figures text in `WhyContent` | snapshot `month`, `…/figures/{period}/trace` | F-02 |
| 4 | Writes | `mock/story/actions.ts` (`applyAction`), `state.opened` / `state.sent` behind `messageStatus` | `POST …/actions` (returns the new snapshot) | F-04 |
| 5 | "Why did you do this?" | `DECISIONS` in `mock/sample/sri-murugan-agent.ts` (`decisionById`) | `GET /api/decisions/{id}` | F-06 |
| 6 | What Kaaval did, needs | `mock/story/agent.ts` | snapshot `plan`, `feed`, `proposals`, `learnedRules` | F-03, F-06 |
| 7 | Message drafts | `mock/story/supplier-messages.ts` | `Proposal.draft` | F-04 |
| 8 | Passport | `mock/story/passport.ts` (`buildPassport`) | snapshot + trace + decisions | F-10 |
| 9 | Bookkeeper uploads | `FINDINGS` table in `UploadsScreen.tsx` | snapshot `uploads`, `POST …/imports` | F-09 |
| 10 | Bill photos | `mock/offline-store.ts`, `public/sample-bills/*.html` | `/documents*`, `imageUrl` | F-07 |
| 11 | Voice | `mock/story/voice-scripts.ts` | `POST …/ask` (typed), speech endpoints (F-19) | F-05, F-19 |
| 12 | Remove `MockGate`; default to live | `MockGate.tsx` | — | F-18 |

**Known differences between mock and API** (the full list is at the top of `backend/tests/test_s2_snapshot_matches_mock.py`):
- the tiles question is on `sms-007`, not A-117;
- the API has more bills and suppliers, and the learning pair `sms-008`, `sms-009`;
- `sms-*` bills have no page under `web/public/sample-bills/` (add one, or show "no image");
- ids differ; never hard-code a proposal, feed or decision id.

---

## 5. Hands-free

| Part | For 15 Dec | With the backend speech endpoints (B-04, F-19) |
|---|---|---|
| Read the four numbers and what needs me | A speaker button using the browser's `speechSynthesis` when the device has a voice for the language; otherwise "Voice not available on this phone" (F-20) | Sarvam text-to-speech, same button, browser voice as fallback |
| Ask Kaaval by voice | Not offered | Hold to talk → `POST /api/speech/transcribe` → the text is shown to edit → `POST …/ask` → answer read aloud |

Proposed endpoints (they don't exist yet; the shapes are settled in B-04's contract PR): `POST /api/speech/transcribe` (audio → `{text, lang}`) and `POST /api/speech/speak` (`{text, lang}` → audio). Both need `X-Person-Id`, rate limits and the kill switch. The Sarvam key stays on the server.

**Rules:** the screen always shows what is being spoken; amounts are digits on screen; a spoken question never approves anything; approving stays a tap.

---

## 6. Cut lines

The prototype is the 3-minute demo in [demo/storyboard.md](../demo/storyboard.md). Every screen in it must work on the live API by Mon 14 Dec, 12:00.

| Tier | What |
|---|---|
| **Must (the prototype, 15 Dec)** | The 10 issues in [issues-backlog.md](../issues-backlog.md): F-01 swap foundation, F-02 khata, F-03 what needs me, F-04 approvals and send, F-18 go live (Person 1); F-08 supplier page, F-17 demo stepper, F-13 Connect Telegram card, F-10 CA (tiles decision, A-045 release, sign-off), F-06 What Kaaval did (Person 2) |
| **Later** | Everything else: the rest of every screen in section 3, Ask Kaaval on the web (the demo uses Telegram `/ask`), uploads on the web (the demo uses Telegram), onboarding, settings, agents and audit screens (scene 9 may use the API page and the terminal), voice, WhatsApp, and all backend items |

**Trimmed in the prototype:** section 3.3 (CA) to the tiles decision, the A-045 release and sign-off; section 3.6 (connections) to the Connect Telegram card. The rest of both is F-22 and F-23.

**Dates:** F-01 merged Sat 12 Dec by 14:00; the whole storyboard walked on a Vercel preview by Sun 13 Dec 21:00; F-18 live Mon 14 Dec 11:00; only fixes until 12:00. The repo owner fixes any contract gap the swap uncovers, the same day.

## Out of scope
Real sign-in and real businesses, filing or paying, GST portal or bank connections, custom rules in plain words, multi-client views.

## Risks / open questions
- **No real sign-in.** Anyone with the demo can act as any sample person and see each other's taps until B-07.
- **Cold start.** The free server takes about a minute to wake; keep-warm is switched on on 14 Dec ([runbook](../runbook.md)).
- **Native review.** ta, kn and hi copy is draft until a native speaker reads it.
- **Kill switch visibility** relies on `/health/deep`, which also wakes the database; fetch it once per load, not per screen.
