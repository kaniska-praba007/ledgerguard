# S1-mock-v3 plan

Lane: C · Issue: none (user brief, 10 Dec 2026) · Author: kaniskapraba-007 · Date: 2026-12-10

## Goal
Turn the merged v1 mock (PR #44) into a clean, complete product mock that shows the tagline: **agentic** (Kaaval plans, notices, drafts, follows up, learns; humans approve what matters), **compliance resolution** (followed until the government record proves it fixed), **network** (owner, supplier, bookkeeper, CA, government record), and **usability** (understood at a glance by a 35–60-year-old owner on a budget Android phone, in Tamil or Kannada). Still mock mode, no backend change; all data in `web/src/lib/mock/`. Deadline 15 Dec 2026.

## Scenarios and requirements covered
Mock brief storyboard steps 1–9 and the 5 signature moments (`docs/research/00-summary.md`); R8 screens O1–O7, M1–M3, C1–C2, S1, R; R8 §4 interaction modes; R9 voice rules. Bills `hosur-013` (0457) and `hosur-004` (cement 28%, NS-26).

## Contracts touched
None. No schema, API model or rule-pack change. Mock Decision Cards stay shaped like `schemas/decision_card.schema.json`; custom rules (P5) are mock-only and shaped like a rule-pack entry (version, effective date, source, status), not written to `rulepacks/`.

---

## 1. Phase 0 review: findings

A fresh reviewer, given only 74 screenshots (13 screens, phone 390px and desktop 1440px, Tamil and English) and the brief's user, use-case and feasibility frame, returned 33 issues. Ranked here by impact on the first 30 seconds, trust, agentic clarity and the demo. Size: Q quick, M medium, L large. **Phase** says where each is fixed.

| # | Issue | Hurts | Size | Phase |
|---|---|---|---|---|
| 1 | The agent never says what it did, is doing or will do. After "Send" nothing shows sent / waiting / next check; "Chased 9 Dec, fixed 12 Jan" has nothing between | agentic, demo, trust | M | P2 timeline, P3 feed + plan |
| 2 | The unknown tiles record is **deemed accepted on 14 Dec because nobody acted**: the demo shows the owner ignoring the agent, with no reminder or escalation. Stale "Lakshmi can still reject it" after the 20 Dec close | trust, agentic, demo | M | P2 (flow), P3 (escalation proposal) |
| 3 | "Accounts closed ✓" and passport "Signed off" while a flag is still Open with no decision | trust, demo | M | P4 |
| 4 | Handwritten numerals misread: ₹90,600 reads "₹q0,600", ₹9,000 "₹q,000"; step "1" reads "/"; green strike-through ₹9,000 illegible. **Confirmed by me** | first 30 s, trust | Q | P1 |
| 5 | Demo pill and mic cover the primary buttons and the "to pay" row on phone | first 30 s, demo | Q | P1 |
| 6 | Persona + language rows take ~20% of the phone fold; date wraps | first 30 s | Q | P1 |
| 7 | "₹9,000 came back" overclaims: no cash arrives; credit becomes usable in the December return | trust | Q | P2 (copy, see push-back 4) |
| 8 | On 14 Jan home still shows November; nothing visibly changed | first 30 s, demo | M | P2 |
| 9 | ₹59,000 means two things: "credit confirmed ₹59,000" and "bill ₹59,000" | first 30 s, trust | Q | P2 (label, see push-back 5) |
| 10 | No loop after "Open WhatsApp": no "Sent? Yes / Not yet", no waiting state | agentic | M | P2 |
| 11 | Send screen shows Kannada with no Tamil meaning where the owner approves it | trust | Q | P2 |
| 12 | Owner must pick the contact himself; no "To:" shown | first 30 s, trust | Q | P2 (show "To:", keep no-number link; push-back 3) |
| 13 | Lakshmi, Karthik, Prakash appear with no role | network, trust | Q | P1 (role chips), P4 (team card) |
| 14 | Network invisible to the owner | demo | M | P2 icon chain, P4 |
| 15 | Capture "✓ Correct, save" is ambiguous on a wrong (28%) bill; confirm is below the fold | trust, first 30 s | Q | P2 |
| 16 | Rate mismatch never moves (same line 9 Dec → 14 Jan) | agentic | M | P2 (own case flow) |
| 17 | Two Bengaluru suppliers; "the Bengaluru supplier fixed it" is ambiguous | demo | Q | P2 (always name the supplier) |
| 18 | Ruled lines strike through wrapped text, worst in Tamil | first 30 s | Q | P2 |
| 19 | Mic has no label; unclear what it does | first 30 s | Q | P6 (P1 adds label) |
| 20 | Raw dataset and file names in the bookkeeper view | trust, demo | Q | P4 |
| 21 | Uploads header clipped on phone | polish | Q | P1 |
| 22 | Bookkeeper to-do list sits last and has no actions | agentic | M | P4 |
| 23 | No client switcher for the bookkeeper | demo | M | P4 |
| 24 | Story and repo text leaks into the passport ("(story)", "docs/research/02…") | trust, demo | Q | P4 |
| 25 | Passport case log stops at 9 Dec; no actor/time/hash per event | trust, agentic | M | P4 |
| 26 | Passport: SHA-256 wraps to a lone "4"; raw enums `DRAFT_SUPPLIER_QUERY`, `L2` | polish | Q | P4 |
| 27 | P5 tiles flag is CA-only jargon; owner never learns the CA is checking something | trust, network | Q | P4 |
| 28 | "Why?" explains the past only; step 4 edges towards an eligibility statement | agentic, compliance | Q | P2 |
| 29 | Unknown record "uploaded 8 Dec" but raised 10 Dec and absent on 9 Dec | trust | Q | P2 (fixture date) |
| 30 | "Yes, it's mine" leads nowhere | agentic | Q | P2 (→ capture) |
| 31 | "11 minutes" looks measured but is a sample figure | trust (no invented stats) | Q | P3 (compute from demo actions) |
| 32 | 14 Dec hierarchy muddled: Kaaval repeats all four numbers; tiles is grey text with no action | first 30 s | Q | P2 |
| 33 | Desktop owner = phone column on a maroon pattern; Demo pill detached | demo | Q | P1 |

Found by me, not the reviewer:
- **Hydration error on every khata load**: `KaavalSays` renders `actions` (a `<div>`) inside its `<p>` (invalid nesting). Fix in P1.
- **Story data baked into components**: `0457`, `ims-tiles`, names and routes are hard-coded in 15 files. Fix in P1.
- **Locale parity**: story strings are type-checked (`DeepStrings`), but the JSON chrome isn't; `ta.json` has one key the others don't. P1 adds a check.

**Keep (reviewer):** the four-number khata and the ₹22,600 vs ₹31,600 choice; "amounts are read from the photo, never from voice"; the supplier-language message with its English fact line and "you send it yourself"; the closure proof line from the December GSTR-2B; the passport's evidence → rule → arithmetic → decision layout with gated sign-off.

**Use-case coverage today:** first day (with or without history): none. Normal day of bills: one capture screen. 9th–14th crunch: strongest, but breaks after Send and lets the tiles case lapse. Supplier never responds: none. Wrong extraction: "Something's wrong" leads nowhere, and the 28% case is a supplier error, not a misread. Change language: works but costs header space; change team: none.

---

## 2. Design direction (applies to every phase)

Keep the v1 identity: it is specific to the subject and the reviewer liked it. Tighten it.
- **Palette** (existing tokens): bahi maroon `--bahi` for the shell, paper `--paper`, ink `--ink`, red ink `--red-ink` for stuck, settled green `--settled`, brass `--brass` for Kaaval. On desktop the maroon pattern goes; paper fills the window.
- **Type:** Noto Sans + Noto Sans Tamil/Kannada/Devanagari for everything. **Digits move to a clear printed face** (Noto Sans tabular, semibold); Kalam stays only for the month heading on the khata page, never for a number.
- **Icon vocabulary** (one component, `web/src/components/icons/`): shop = you, truck = supplier, seal = government list, ₹ coin = money, people = team, lamp = Kaaval; states ✓ / ✗ / ⏳ with colour and shape (never colour alone).
- **Month strip** on owner screens: 8 · 11 · 14 · 20 · next 14, with a today marker.
- **One memorable thing:** the khata page and its red line settling to green on closure. Everything else stays quiet.
- **Motion:** only in answer to a tap (sheet opens, card becomes the WhatsApp sheet, amounts count) plus the one closure moment. `prefers-reduced-motion` turns all of it into instant changes.

---

## 3. Plan by phase

Each phase: one branch (`feat/mock-v3-pN`, from the previous), one PR, not merged. Each commit passes `npm.cmd run lint` and `npm.cmd run build`. Each PR carries before/after screenshots at 390px and 1440px, taken with the same script as Phase 0.

### P1 Foundations (PR 1, `feat/mock-v3-p1`)
1. **Demo layer.** A `DemoProvider` turned on by `?demo=1` (remembered for the session) or a hidden gesture (long-press the date). Without it: real date, signed-in role, no stepper. With it: one **Demo menu** holding the date stepper, "View as…" (owner / bookkeeper / CA), phone-frame toggle and reset. Fixes #5, #6, #33.
2. **Sample business as data.** `web/src/lib/mock/businesses/sri-murugan.ts` holds the business, people, suppliers, bills, cases and events. Components take case IDs and read through the existing repo interface; no `0457`, names or routes in components. Routes become `/case/[caseId]/…`.
3. **Roles.** Owner, bookkeeper and CA each get a home (`/home`, `/desk`, `/ca`). The header persona switch is deleted. Until P5 sign-in, a plain role chooser at `/start` sets the simulated signed-in role.
4. **Bookkeeper naming.** "Bookkeeper" / "கணக்கர்" / "ಲೆಕ್ಕಿಗ" / "मुनीम" everywhere in the UI; "Munim" removed from UI strings and route names (`/munim` → `/desk`). Non-English strings marked `NEEDS NATIVE REVIEW`.
5. **Language state.** One remembered language per person (defaults: owner and bookkeeper Tamil, CA English), stored per person and applied by redirecting to the locale prefix. The user's explicit pick wins over the default, and survives reloads and role changes. The supplier-message language is a separate per-supplier setting shown as a chip on the message. **Check:** `npm.cmd run check:i18n`, a dependency-free Node script that fails if any key in any locale (JSON chrome and story TS) is missing or extra. It runs inside `lint`. JSX literal strings in story components are banned with `react/jsx-no-literals` (already available through `eslint-config-next`'s React plugin).
6. **Layout.** Phone full-bleed. Tablet and desktop responsive: owner home in two columns (khata page + Kaaval panel), not a phone column. The phone frame exists only as a Demo toggle.
7. **Visual system.** Icon vocabulary, month strip, digit font swap (#4), bottom padding so nothing sits under the nav (#5), hydration fix, uploads header (#21), role shown with every name (#13).

### P2 Owner screens at a glance (PR 2)
- One screen, one number, one action; Kaaval says one line (~12 English words; judged by meaning in Tamil and Kannada, which run longer). Text cut by at least half; I'll report before/after word counts per screen.
- **Khata page:** only the four numbers and cash to pay on the ruled page; rules drawn from the line-height so they sit under the text in every script (#18). Other items become chips below (stuck bill, rate mismatch, unknown record).
- **Chase card:** ₹22,600 vs ₹31,600 as two sized bars; "2 days left" as a countdown ring; the bill's ₹59,000 labelled "bill total incl. tax" (#9).
- **WhatsApp hand-off:** primary "Open WhatsApp" (`wa.me/?text=`, no number); message as a WhatsApp-style bubble in the supplier's language with a language chip and a one-line meaning in the owner's language (#11); "To: Nandi Paint Distributors" shown (#12); honest copy "WhatsApp is ready, just tap send". On return: "Sent? Yes / Not yet" (#10).
- **"Why?":** bottom sheet with an icon chain (supplier ✗ → government ⏳ → your ₹9,000 ⏳), one line each, arithmetic as blocks, tap-to-zoom bill, a final "What I'm doing next" step (#28), rule references under "For your CA". "Potential reconciliation issue" wording only.
- **Case timeline → closure:** chased → supplier deadline → government list → money back, becoming the celebration on 14 Jan; plus a December page showing "+₹9,000 from bill 0457" (#8).
- **Three self-contained case flows:** chase (0457), unknown record (tiles), rate mismatch (cement 28% → "ask Kaveri for a corrected bill" draft; #16). Each opens from a nudge, a link or a khata chip and returns cleanly. The unknown-record demo path becomes: owner taps "I didn't buy it" → proposal to the bookkeeper → she records the rejection on the portal (#2); "Yes, it's mine" → capture (#30). Fixture upload date aligned (#29). Capture button "Reading is right, save" above the fold (#15). Supplier always named (#17).
- **Transitions:** card → chase → sheet as one object (View Transitions API where supported, a plain cut otherwise); sheets for "Why?", Edit, voice; counting amounts; red line settles on closure; reduced motion respected.

### P3 The agentic layer (PR 3)
- **"What Kaaval did"** feed: bills read, returns matched, mismatches found, reminders drafted; each with time, icon and "Why did you do this?" opening its evidence (a Decision Card in plain words). Side panel on desktop; one tap from the khata page on phone.
- **Monthly plan** card at month start, ticked off as the demo date moves.
- **Proposals queue:** what Kaaval wants to do, why, evidence, Approve / Edit / Skip. An L2 approval records who and when.
- **Autonomy visible:** L0–L1 act silently with "Done. Undo?"; L2 always asks; nothing at L3 exists anywhere in the UI.
- **Confidence as behaviour:** high confidence acts; low confidence asks one question ("Is this 1 or 7?" on a cropped digit), using a synthetic low-confidence bill added to the sample business.
- **Visible learning:** after a correction, Kaaval offers to remember it, and later says when it applied it, with Undo. See push-back 1 for the example.
- "11 minutes" becomes time computed from the demo's own actions, labelled (#31).

### P4 The network (PR 4)
- **Supplier page** `/s/[token]` (no login, supplier's language): "Ramesh's bill 0457 is missing from your return", [Added it] [Something's wrong]. The owner's case updates at once ("Nandi says added ⏳"), but closes only on the government record. See push-back 2.
- **Team card** on the owner home: bookkeeper and CA, with what each did last.
- **Bookkeeper home:** client switcher with 3 sample clients (#23); a work queue first (bills to check, files to upload, questions to answer), each with an action and due date (#22); month checklist ✓ / ⏳ / due; "Done for today". Friendly file labels (#20).
- **CA workspace** (desktop): clients sorted by ₹ at risk and days to deadline, opening each Exception Passport. **Passport fixes:** an L2 action always shows its approval record; "Held out of the month" explained in one line and rounded like the rest; Notes collapsed; full case log with actor, time and hash (#25); sign-off blocked until every flag is decided or explicitly carried (#3); no story or repo text (#24); human labels for enums, short hash with copy (#26); owner sees "Your CA is checking one item" (#27).
- **Roadmap card** (labelled "Coming"): supplier also on LedgerGuard → their agent gets the request and fixes it with their approval.

### P5 Onboarding, connections and rules (PR 5)
- **Sign-in:** mobile + OTP (simulated, labelled), language, role.
- **Owner onboarding:** (1) GST registration certificate (REG-06) photo → fields read and confirmed one by one; (2) optional Udyam certificate → number and classification exactly as printed (see push-back 6); (3) business type, filing frequency, places of business; (4) data path: fresh start / with history (bulk drop → agent's summary to confirm) / through the CA (prefilled invite); (5) invite bookkeeper and CA by WhatsApp link; (6) first bill checked, aiming for about a minute. Never asks for Aadhaar or portal passwords. Sample certificate images are synthetic and stamped SAMPLE.
- **Connections and consents:** GST data via provider with OTP consent, bank via Account Aggregator (Roadmap), Telegram, WhatsApp; each with access scope, expiry, Revoke and an access log. All labelled Simulated.
- **Custom rules:** plain words → structured rule → validation: refused with a reason if it contradicts an official rule; impact preview on past bills; tax-outcome rules need the CA's approval, convenience rules only the owner; versioned, attributed, switchable. The mock handles a fixed set of example phrases and says plainly when it can't turn a sentence into a rule.

### P6 Hands-free (PR 6)
- Mic as a primary mode: hold to talk, large target, labelled; transcript simulated.
- Speaker button: browser `speechSynthesis` in the current language when the device has a voice, otherwise "Voice not available on this device".
- Voice decisions: after "send it", Kaaval repeats back and shows two big Yes / No buttons; amounts always as digits.
- Low confidence: asks again or offers two big choices.

---

## 4. Push-backs and decisions

1. **The learning example would cross L3.** "Always treat shop-floor tiles as own use?" is an ITC-eligibility conclusion (s.17(5)(d)), which AGENTS.md rules 2 and 6 forbid us to make. **Proposal:** the learned rule is "Always send shop-floor tiles bills to your CA to check", and a rule that changes a tax outcome goes through the P5 CA-approval path. The rule-change example in P3 becomes "Kaveri's bills: always ask for a corrected bill when the rate differs".
2. **The supplier page changes a research decision.** R8 says "LedgerGuard never messages suppliers" and "no data held by us" beyond the bill. A link in the owner's message is still sent by the owner, but the supplier's tap means we process a third party's response (DPDP, R6). **Proposal:** keep it, with an unguessable expiring token, only the bill fields already on the owner's bill, no tracking, a one-line notice on the page, and the label "Simulated". The case never closes on the supplier's word.
3. **Keep the no-number WhatsApp link** (v1 decision 3: no real person can be messaged by a test click). The reviewer asked to pre-fill the number. **Proposal:** show "To: Nandi Paint Distributors" for clarity, keep `wa.me/?text=` in the mock, and note that production uses the saved number.
4. **"₹9,000 came back" overclaims** (reviewer #7): no cash arrives; the credit lowers January's payment. **Proposal:** headline "₹9,000 credit is back ✓", subline "You pay ₹9,000 less in January", keeping the celebration. This needs your OK because it changes signature moment 5's wording.
5. **₹59,000 collision** (reviewer #9). The reviewer suggested changing the bill total, but the figures are fixed by R2 §9 and the manifest (no invented figures). **Proposal:** label it "bill total incl. tax" and never put the two ₹59,000s on one screen.
6. **Udyam thresholds:** I won't write micro/small/medium thresholds. The onboarding step shows only what the certificate says. Fetching current definitions from udyamregistration.gov.in or msme.gov.in is possible later if you want them shown.
7. **"Real date" vs a dated sample.** The sample business's month is November 2026. On the real date (10 Dec) that lines up. After about 20 Jan the product layer would show a stale month. **Proposal:** the product uses the real date; if it falls outside the sample's window, the page says "Sample business, data up to 14 Jan 2027" rather than inventing a new month.
8. **Screenshots in PRs.** GitHub can't take image uploads from `gh`. **Proposal:** push before/after PNGs to an orphan `screenshots` branch and link them from the PR body, so code branches stay small. The alternative is committing them under `docs/screenshots/`.
9. **Scope vs 15 Dec.** Six PRs in five days is tight at this quality bar. **Proposed order and cut line:** P1 → P2 → P3 are the core (agentic + usability); P4 next (network). If time runs short, I'd trim P5 to sign-in + REG-06 + the three data paths + consents (custom rules as one worked example), and P6 to the speaker button + Yes/No confirmation. I'll tell you at the end of each PR where we stand.
10. **No new dependencies planned.** The i18n check is a Node script, and the lint rule comes from the existing ESLint config. Sheets and motion are CSS plus the View Transitions API. If something needs a package, I'll ask first.

**Decisions (10 Dec 2026):** all ten accepted. Exact wording chosen: the learned rule is "Always send shop-floor tile bills to your CA to check"; the closure is "₹9,000 credit is back ✓" with "You pay ₹9,000 less in January" (updated in R0, R8, R9 and the story copy); outside the sample window the page says "Sample business, data up to 14 Jan 2027". If scope must be cut, P6 goes before P5.

## 5. Data contract (what the screens read and write)

The screens never import fixtures. They read one snapshot and send actions, through `web/src/lib/story/repo.ts`. Today the mock answers both from `web/src/lib/mock/`; a backend that serves the same shapes can replace it without touching a screen. Types live in `web/src/lib/story/types.ts` (the source of truth; this is a summary).

**Conventions.** Money is a decimal string (`"9000.00"`), never a float. Dates are ISO `yyyy-mm-dd` in IST. `Lang = "ta" | "kn" | "hi" | "en"`. Every figure that came from research carries `source`; sample items carry `badge: "SAMPLE"`.

**Read: `StorySnapshot`** (one business, one period, as of a date)

| Field | Type | Notes |
|---|---|---|
| `asOf` | IsoDate | The date the server computed for (real date, clamped to `dataWindow`) |
| `dataWindow` | `{from, to}` | Dates the sample has data for; outside it the UI shows the "data up to" notice |
| `business` | `Business` | `id, name, town, state, stateCode, gstin, scheme, filing, sample` |
| `people` | `Person[]` | `id, name, role: owner \| bookkeeper \| ca \| family, lang` (default language) |
| `suppliers` | `Supplier[]` | `id, name, city, state, gstin, lang` (message language), `waNumber` (null in the mock) |
| `bills` | `Bill[]` | Header totals + `lines[]` (HSN, qty, rates, tax heads), `imageUrl`, `badge`, `source` |
| `month` | `MonthFigures` | `period, taxCollected, creditConfirmed, stuck, toPay, toPayIfFixed, creditIfFixed, fixBy, payBy, basis: estimate_ims \| final_2b, stuckCaseIds` |
| `calendar` | `MonthCalendar` | `marks[]` of `{date, kind: kaaval_check \| supplier_cutoff \| gov_list \| pay_by \| next_gov_list}`; drives the month strip |
| `cases` | `Case[]` | Union on `kind`, below |
| `latestCapture` | `{billId, caseId?} \| null` | The last bill photographed, and the case it raised |
| `caFlags` | `CaFlag[]` | Questions only the CA decides: `id, title, detail, amount, ruleRef, options[]` |
| `uploads` | `UploadRecord[]` | Files the bookkeeper uploaded: `kind, period, at, by, badge, fileName, findings[]` |
| `close` | `MonthClose \| null` | `closedOn, ownerMinutes (Sourced), caSignedOff? {on, by}` |
| `passportId` | string | The Exception Passport for this period |

**Cases** (each one opens on its own at `/case/{id}`; no case depends on another being visited)

- `supplier_chase`: `billId, supplierId, amountAtStake, stage (waiting_supplier → fixed → verified), fixBy, checkOn, lastClaimDate, chasedOn, claimReturnDue, fixedOn?, verifiedOn?, rechasedOn? (the second reminder, if one was sent), events[] {at, kind, note, evidenceRef?, by?, time?}, caNotes[]`. Closed only when the government list shows the bill (`verifiedOn`), never on the supplier's word.
- `unknown_record`: `supplierLabel, supplierGstinMasked, supplierTown, description, taxable, tax, seenIn, seenOn, deemedAcceptOn, recommended: "reject", status, decision?, decided? {on, by, time?, assumed?}, portalDone? {on, by, time?, assumed?}`. The record is never "deemed accepted because nobody acted": the owner's answer (`decided`) and the bookkeeper's portal step (`portalDone`) are both recorded with who and when; `assumed` marks steps the sample story fills in rather than a tap in this browser.
- `rate_mismatch`: `billId, hsn, printedRate, ruleRate, printedTax, ruleTax, rulePack {id, version, status, effectiveFrom, citation}, status: "held", caNotes[]`. The rate comes from the rule pack, never from the screen.

**Write: `Action`** (the server records who and when; nothing here files, pays or changes an original amount)

| `type` | Payload | Autonomy |
|---|---|---|
| `message_opened` | `caseId, round: 1 \| 2, lang` | L2: the owner opens WhatsApp with the draft (the approval) |
| `message_sent` | `caseId, round: 1 \| 2` | L2: the owner says they sent it ("Sent? Yes"); we cannot see WhatsApp, so this is their word, and the case still closes only on the government list |
| `call_chosen` | `caseId` | L1 |
| `unknown_decided` / `unknown_decision_undone` | `caseId, choice: reject \| pending \| mine` | L2, undoable until the return |
| `capture_confirmed` | `billId` | L1 |
| `deposit_confirmed` | `period` | L1 (records the owner's own payment) |
| `portal_action_recorded` | `caseId` | L2: the bookkeeper acted on the portal |
| `ca_decided` | `flagId, option, note` | L2: CA |
| `signed_off` | `period, note` | L2: CA |

**Repository functions the screens call:** `useStory() → {story, state, me, outsideWindow}`, `act(action)`, and pure selectors over the snapshot (`billById, supplierById, personById, personByRole, caseById, chaseCases, unknownCases, rateCases, stuckCase`) plus `supplierOfCase(story, case)` (the supplier a chase or rate case is about) and `messageStatus(state, caseId, round) → {opened?, sent?}`, and `caseHref.{open, send, why, closed}`. Rate cases use the same `message_opened` / `message_sent` actions with `round: 1` for "ask for a corrected bill".

**P3, the agentic layer (shapes mirror PR #46).** The snapshot carries four optional lists. Each English `summary` / `why` / `title` goes to the CA's log; the owner's screen builds its own line from the item's `kind` and the records it points at, in the reader's language.

| Field | Shape |
|---|---|
| `plan` | `PlanItem {id, runKind: ims_check \| chase \| gov_list \| deposit \| closure_check, dueOn, status, ranOn?, summary, decisionIds[]}` |
| `feed` | `FeedItem {id, at, time?, kind, actor {type, id}, summary, caseId?, decisionId?, evidenceRefs[]}` |
| `proposals` | `Proposal {id, at, agent, kind, caseId?, ruleId?, why, decisionId, draft?, approverRoles[], status, decided?}` |
| `learnedRules` | `LearnedRule {id, version, title, scope, effect, changesTaxOutcome, status, proposedOn, proposedFrom, acceptedBy?, caApprovedBy?, source}` |

P3 actions: `capture_corrected`, `proposal_approved`, `proposal_skipped`, `rule_accepted`, `rule_declined`, `rule_ca_approved` (as in #46). A `send_chase` proposal is approved by `message_opened` (the approval is opening WhatsApp with the draft), and an `ims_action` proposal by `unknown_decided`.

**Additions to #46**, adopted by the backend contract (03aed80, `backend/tests/test_s2_contract.py`) with the same shapes:
1. `FeedKind` gains `rule_applied`; `FeedItem` gains `ruleId?`, `level?: L0 | L1 | L2` and `undone?: {by, on, time}`. Without them the screen cannot show "Done. Undo?" or say which rule it used.
2. Action `step_undone {feedId}`: undo a reversible (L0–L1) step. #46 has undo only for the tiles answer.
3. `ProposalKind` gains `confirm_reading`, with `question?: {billId, field, options[], answer?}`: low confidence asks one question with two big answers. The answer is the existing `capture_corrected`.
4. `GET /api/decisions/{id}` → `DecisionView {decisionId, agent, autonomyLevel, inputs[], ruleRef?, confidence: high | low, verifier: passed | rejected, approval?}`: what "Why did you do this?" shows (a view of the Decision Card).
5. Optional `params?: LineParams` on `PlanItem`, `FeedItem` and `Proposal`: `{billId?, supplierId?, uploadId?, amount?, count?, date?, round?, action?, answer?}`, so the server names counts and amounts and the screen does not infer them from `evidenceRefs`. In `types.ts`; no screen reads it yet.

**Proposed REST mapping** (for lane A/B to confirm in a contract PR; not built here)

| Call | Returns |
|---|---|
| `GET /api/me` | `{person: Person, businessIds[], prefs: {lang}}` |
| `PUT /api/me/prefs` | `{lang}` (the person's explicit choice; wins over the role default) |
| `GET /api/businesses/{id}/snapshot?as_of=yyyy-mm-dd` | `StorySnapshot` |
| `GET /api/cases/{id}` | `Case` (for a deep link opened before the snapshot loads) |
| `POST /api/businesses/{id}/actions` | body `Action`; returns the new `StorySnapshot` and the recorded `{by, at}` |

Client-only state, never sent: the demo layer (`lg.demo.v1`, sessionStorage) and the device's language before sign-in.

## 6. Status after P3 (10 Dec 2026)

Start P4 from this section and §3–§5; no chat history is needed.

**Done.**
- P1 #45 (merged): demo layer, role homes, remembered language, the four-locale string check, the data contract.
- P2 #47 (merged): owner screens at a glance.
- P3 #48 (open, `feat/mock-v3-p3`), two parts:
  - Copy cuts: a shorter fact line, the next two timeline steps, "From the photo".
  - The agentic layer: What Kaaval did, the month's plan, proposals, autonomy badges with Undo, one low-confidence question, and learned rules.
- The backend mirrors the P3 shapes (03aed80, on the same branch): `plan`, `feed`, `proposals`, `learnedRules`, `DecisionView`, `step_undone`, and optional `params?: LineParams` on plan items, feed items and proposals (no screen reads `params` yet).

**Next: P4–P6** (full scope in §3).
- **P4 The network:** supplier page `/s/[token]`; team card; bookkeeper home (client switcher, work queue, checklist, friendly file labels); CA workspace and the passport fixes (#3, #24–#27); the roadmap card. Findings marked P4 in §1.
- **P5 Onboarding, connections and rules:** simulated sign-in, owner onboarding (REG-06, Udyam, data paths, invites), connections and consents, custom rules.
- **P6 Hands-free:** mic as a primary mode, speaker button, voice Yes / No confirmation.
- **Cut order:** if time runs short, cut P6 first, then trim P5 (to sign-in, REG-06, the three data paths and consents, with custom rules as one worked example). P4 is not cut.
- Branch each phase from `origin/main` after the previous PR merges (`feat/mock-v3-p4`, and so on).

**Contract rule.** Any change to `web/src/lib/story/types.ts` (a field, an interface, a union member, an `Action` type) turns the backend drift test `backend/tests/test_s2_contract.py` red until `backend/app/api/models/story.py` mirrors it on the same branch. Make the web and backend changes together, or ask lane A/B to push the mirror to your branch before the PR merges. Run `just test` to see it.

**Two checks for review.**
1. Bill A-117 (hosur-007) fails its GSTIN check (NS-10). The feed reports it; the bookkeeper's follow-up (ask Kaveri for a corrected bill, with Ramesh's OK) is P4 work.
2. After the 11 Dec cut-off, the story assumes Ramesh sent the first reminder on 9 Dec (as the P2 chase timeline does). The feed shows that approval as given on 9 Dec with no clock time, because it is the story's assumption, not a tap.

**Learned rules act only inside the app.**
- "Shop-floor tile bills go to Prakash" (effect `route_to_ca`) only puts the bill in Prakash's (the CA's) queue in the app. It is L1 and can be undone.
- Anything that leaves the app needs Ramesh's OK every time, including a corrected-bill request to Kaveri. A learned rule may draft it, never send it.
- The Kaveri rule's effect is `draft_corrected_bill_request`. Its proposal says "Next time I'll draft it; you OK each send". Checked on 10 Dec: no code path sends on a rule.

**P4 note: the CA's tiles decision** (`CA_FLAGS` `p5-own-shop-tiles`, ₹3,600).
- The default path is as R2, unchanged: the credit is blocked and reversed.
- If the CA picks "not blocked", the snapshot changes: credit confirmed becomes ₹62,600 (₹59,000 + ₹3,600) and cash to pay becomes ₹28,000 (₹31,600 − ₹3,600).
- The owner's khata shows those figures too, from the same snapshot.

## Out of scope
Backend, API wiring, real OTP, real speech recognition, real uploads (browser-only, labelled), real WhatsApp numbers, any write to `rulepacks/`, `schemas/` or `data/`.

## Risks / open questions
- All Tamil, Kannada and Hindi copy (including the new bookkeeper terms) is draft until native review.
- Cutting text by half in Tamil may lose nuance R9 relied on. I'll keep the full line behind the speaker button and "Why?".
- The View Transitions API isn't in every Android WebView; the fallback is a plain cut, which is acceptable.
- R2 §9's purchase list still differs from `d1-hosur` (v1 risk, lane B). The mock keeps using only the shared bills.
