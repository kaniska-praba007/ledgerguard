# S2-backend-for-mock-v3 plan

Lane: B (lead), with A (agents, runtime) and C (contract review only) · Issue: none (user brief, 10 Dec 2026) · Author: kaniskapraba-007 · Date: 2026-12-10

## Goal
Serve the mock v3 data contract (docs/plans/S1-mock-v3.md §5) from the backend, so lane C can swap `web/src/lib/story/repo.ts` from the mock to the API on Sun 13 Dec with no screen changes. Every figure and case must come from imported data, deterministic rules and scheduled agent runs, not from fixtures. This also meets the S2 exit check in docs/BUILD_PLAN.md: a 2B snapshot is imported with its IMS field and stored with `as_of` and a hash, then matched in tiers, and mismatch and timing cases open.

## Scenarios and requirements covered
- Matching and import: NS-02, NS-03, NS-04, NS-06, NS-07, RQ-07, RQ-08, RQ-10
- Rules and rule packs: NS-26 (cement at 28%, hosur-004), NS-30 (no Ready-to-sign on an UNVERIFIED pack alone), NS-31 (stale 2B)
- Agents: NS-12 (approver matrix on L2), NS-17 (attempts), NS-32 (verifier rejects), RQ-12, RQ-17 (Lyzr parity)
- Audit: NS-29
- Story: R2 §9 figures, R8 §5.1 storyboard dates, the mock brief's 5 signature moments

## Contracts touched
1. **API models.** Pydantic mirrors of `StorySnapshot`, `Action`, `Case` and friends (web/src/lib/story/types.ts is the source of truth), plus the additions in §2.3. These go in their **own PR first (PR 1)**, reviewed by lanes A and C.
2. **Database.** Migration `0002`, described in §3.
3. **Rule packs.** New and versioned packs, described in §4. These need no code change to release.
4. **`AgentRuntime` port.** It gains `run_watcher` and concrete request types for exception and resolution. This is a lane A contract, so it also goes in PR 1.
5. **`schemas/decision_card.schema.json`.** No change expected. If one is needed, it goes in PR 1.

---

## 1. What exists today, and the gap

| Contract needs | Backend has | Gap |
|---|---|---|
| `business` (town, state, scheme, filing, sample) | `clients` (name, gstin, state_code, default_filing_frequency) | slug, town, state name, scheme, `is_sample` |
| `people` (role owner/bookkeeper/ca/family, lang) | `users` (role STAFF/OWNER/ACCOUNTANT) | BOOKKEEPER and FAMILY roles, `lang`, a `lang_pref` the person chose, a slug |
| `suppliers` (city, state, lang, waNumber) | none (GSTIN only on extractions) | `suppliers` table, including filing frequency for timing |
| `bills` (header, lines, imageUrl, sha256, badge, source) | documents + extractions (fields and line_items) | `external_ref` (manifest id such as `hosur-013`), `badge`, `source`. imageUrl for sample bills stays `/sample-bills/<id>.html`, and the sha256 is the manifest's `html_sha256` |
| `month` (the four numbers, if-fixed figures, basis, dates) | nothing | Deterministic figures module (§5) and timing pack v2 |
| `calendar` | `gst.timing_windows` v1 (3B 20th only; GSTR-1 due date STUB) | Pack v2 with the 11th, the 14th and IMS deemed acceptance; agent schedule pack |
| `cases` (chase / unknown / rate) | `passports` (types MISSING_IN_2B, UNKNOWN_IN_2B; no RATE type) | RATE_MISMATCH type; `period`, `subject` refs (bill, 2B record), `external_ref`; stage derived (§6) |
| `case.events[]` (business date, kind, by, time) | `audit_events` (system time only) | Business date `on` in the payload; new event types; derived calendar events (§6) |
| Rate case `ruleTax` | TAX_RATE gives a PASS/FAIL and the rates | TAX_RATE carries the expected amount at the pack rate (the mock comment asks for this) |
| `caFlags` + `ca_decided` | approvals only | `ca_flags` table (raised by a person, with options and evidence), decision as an approval |
| `uploads` (kind, period, at, by, findings) | `gstr2b_snapshots` (2B only) | `import_batches` of kind GSTR_2B / IMS_2A_VIEW / GSTR_1 / SALES_REGISTER / BILLS, with `received_on`, findings |
| `close` (closedOn, ownerMinutes, caSignedOff) | nothing | Period events (deposit, sign-off) on a `period:<client>:<yyyy-mm>` chain |
| `latestCapture` | documents | Derived: the latest bill as of the date, plus its case |
| `passportId` (the CA's evidence pack for the month) | `passports` are per case | `<business-slug>-<period>`, e.g. `sri-murugan-2026-11`. Naming clash noted: backend "passport" = one case, contract "passport" = the month's pack |
| Sales, "tax collected" | nothing | `sales_records` from a sales register CSV or GSTR-1 JSON |
| Plan, feed, proposals, learned rules (mock P3, not yet in §5) | Decision Cards, approvals, audit chain | §2.3 additions, `agent_runs`, `learned_rules` |

---

## 2. API

### 2.1 Read and write (the §5 REST mapping, as proposed there)
| Call | Returns | Notes |
|---|---|---|
| `GET /api/me` | `{person, businessIds[], prefs}` | Demo sign-in: header `X-Person-Id` (see decision D2) |
| `PUT /api/me/prefs` | `{lang}` | Stored on the user; wins over the role default |
| `GET /api/businesses/{id}/snapshot?as_of=` | `StorySnapshot` | `as_of` clamped to `dataWindow`, as the mock does |
| `GET /api/cases/{id}` | `Case` | Same builder as the snapshot |
| `POST /api/businesses/{id}/actions?as_of=` | `{snapshot, recorded: {by, at}}` | `as_of` (DEMO_MODE only) is the story date the action is filed under; the real time is recorded too |

### 2.2 Imports (bookkeeper)
`POST /api/businesses/{id}/imports` (multipart: `kind`, `period`, file). Every import is stored like a document: original bytes, SHA-256 and `received_on`, and an import is never edited. It returns the import record with its findings.

### 2.3 Additions the contract doesn't have yet (for lanes A and C to agree in PR 1)
- Snapshot fields `plan: PlanItem[]`, `feed: FeedItem[]`, `proposals: Proposal[]` and `learnedRules: LearnedRule[]`. They are optional, so today's screens ignore them and P3 reads them.
- `CaseEventKind` gains `supplier_said` (the P4 supplier page) and `drafted`.
- Actions `proposal_approved` / `proposal_skipped` (`proposalId`, optional `editedText`), and `rule_accepted` / `rule_declined` / `rule_ca_approved` (`ruleId`).
- `GET /api/businesses/{id}/figures/{period}/trace`: every figure broken down into records, bills, amounts and pack refs (scope item 4).
- `POST /api/businesses/{id}/runs?as_of=`: the demo's "run as of date X" (DEMO_MODE only). It runs every due run up to that date in order, and is idempotent.
- `POST /api/agent-runs/tick`: the production trigger, called daily by a cron (decision D4). It runs whatever is due today.
- `POST /api/supplier-responses/{token}`: the supplier page (P4), labelled Simulated. The response is recorded as evidence and never closes a case.
- `POST /api/businesses/{id}/demo/reset` (DEMO_MODE): see decision D5.

---

## 3. Database (migration 0002)
- `clients`: add `slug`, `town`, `state_name`, `scheme`, `is_sample`. `users`: add `slug`, `lang`, `lang_pref`; add roles BOOKKEEPER and FAMILY.
- `suppliers`: client_id, gstin, name, city, state, lang, wa_number, filing_frequency (MONTHLY/QRMP/UNKNOWN).
- `documents`: add `external_ref`, `badge`, `source`. They are set at insert and still immutable.
- `import_batches` (replaces `gstr2b_snapshots`, which no code uses yet): kind, period, received_on, received_by, sha256, original bytes, file name, badge, `as_of`. Append-only.
- `return_records` (generalises `gstr2b_records`): batch_id, section (B2B, CDNR…), supplier_gstin, trade_name, invoice_no and its normalised form, invoice_date, taxable, igst/cgst/sgst/cess, `ims_action`, supplier filing date and period, `itc_available` (the portal's flag, as imported). Append-only.
- `sales_records`: batch_id, period, invoice_no, date, buyer_gstin (nullable for B2C), place of supply, taxable, igst/cgst/sgst, rate.
- `matches`: return_record_id, document_id/extraction_id, tier (EXACT/NORMALISED/CANDIDATE), keys compared, run_id. Append-only; a re-match writes new rows.
- `passports`: add `period`, `kind_ref` (bill document id or return record id), `external_ref`; add type RATE_MISMATCH.
- `ca_flags`: client, period, title, detail, amount, rule_ref, options JSON, evidence refs, raised_by. Decisions are approvals.
- `agent_runs`: client, period, kind (IMS_CHECK_8, CHASE_9, GSTR2B_14, DEPOSIT_20, CLOSURE_NEXT_14), due_on, ran_on, as_of, runtime (local/lyzr), status, decision_ids. Unique (client, period, kind), so a run happens once.
- `learned_rules`: client, rule key, version, supersedes, scope (supplier / HSN / description), effect, `changes_tax_outcome`, status (PROPOSED/ACTIVE/DECLINED/AWAITING_CA), proposed_from (the correction's event), proposed_by_agent, accepted_by, ca_approved_by. Changes are new versions, never edits.
- Enum additions (no DB CHECK on event types): audit events CASE_OPENED, CASE_EVENT, ACTION_RECORDED, IMPORT_RECEIVED, MATCH_RUN, FIGURES_COMPUTED, AGENT_RUN, PROPOSAL_*, RULE_*; agent action DRAFT_SUPPLIER_QUERY already exists, and SEND_REMINDER and PROPOSE_RULE are added.

Postgres tests (triggers on the new append-only tables, the migration up from 0001) run via `just test-db`.

---

## 4. Rule packs (regulation is data)
- **`gst.timing_windows` v2** (UNVERIFIED). It adds: the GSTR-1 monthly due date (the 11th), the IFF window (already in v1), the GSTR-2B generation date (the 14th) and IMS deemed acceptance. Each carries the official source that would settle it (CBIC notification for the GSTR-1 date; GSTN IMS advisory). The s.16(4) date stays.
- **`gst.credit_utilisation` v1** (UNVERIFIED): s.49(5), Rule 88A order. IGST credit goes first to IGST, then to CGST/SGST; CGST credit to CGST, then IGST; SGST credit to SGST, then IGST; no CGST↔SGST cross-use.
- **`ops.agent_schedule` v1** (DESIGN_CHOICE): the 8th IMS check, the 9th chase, how to split leftover IGST between CGST and SGST (R2 §9.3 step ② "split evenly"), and the reminder day. These are our settings, not law.
- **`gst.tax_rates_demo`**: no new version. TAX_RATE only adds the expected amount to its result (code, not data).

---

## 5. The four numbers (deterministic, `backend/app/rules/figures.py`)
All of it is `Decimal`, as pure functions of `(period, imports as of the date, bills, cases, packs)`.

- **Tax collected** = output tax on the period's sales records.
- **Credit confirmed** = the period's credit from 2B records (before the 14th: the IMS/2A view, `basis: estimate_ims`) that match a bill (EXACT or NORMALISED), are not rejected in IMS, and have no open hold. Holds are an open rate case (hosur-004, IGST ₹7,756.98) or an undecided CA flag that reverses credit (P5, ₹3,600, R2 §9.2 "availed and reversed").
- **Stuck** = credit on the period's bills with an open supplier chase (not in the 2B). TIMING items are excluded and shown apart.
- **To pay** = the Rule 88A set-off of credit confirmed against tax collected, using `gst.credit_utilisation`.
- **If fixed** = the same set-off with stuck added (creditIfFixed, toPayIfFixed).

The trace endpoint lists every record behind every figure. A golden test pins R2 §9: ₹90,600 / ₹59,000 / ₹9,000 / ₹31,600 / ₹22,600, and ₹68,000 credit if fixed. A unit test also covers the set-off steps ① ② ③ and the cross-check "output − credit = cash".

---

## 6. Case lifecycle
- **Supplier chase** (MISSING_IN_2B). The 8th run opens it as OPEN when a bill isn't in the IMS/2A view. The 9th run drafts the chase and moves it to WAITING_SUPPLIER; owner approval is a `chase_opened` action, which records the person and time.
  - After the 11th with the bill still absent, the case is **missed**; the event is derived from the calendar pack and shown with its source. The 14th run reads the 2B: still absent means **carried**, with the next cut-off and the s.16(4) last date.
  - The next 14th run finds the bill in the new 2B, so the case gets **verified**, `verifiedOn` is set and the passport moves to READY_TO_SIGN. See decision D1 for who sets CLOSED.
  - A supplier-page response or a supplier message is evidence (`supplier_said`). It never closes a case.
- **Unknown record** (UNKNOWN_IN_2B). A 2B or IMS record that matches no bill. It is shown from the day it is seen, with `deemedAcceptOn` from the pack. `unknown_decided` is L2 and can be undone until the return. After the deemed date with no decision, the status is deemed_accepted.
- **Rate mismatch** (RATE_MISMATCH). Opened from a TAX_RATE FAIL. It is held out of the four numbers, and the rule pack ref is shown.
- **Value mismatch** (the BUILD_PLAN exit check: ₹18,000 vs ₹16,000) is detected and a passport opens, but the §5 contract has no case kind for it yet. The snapshot leaves it out, and it is listed as a contract gap.
- **Timing.** A QRMP supplier's bill before its quarter's IFF/2B, or a 31st-of-month bill within the period window, is categorised as TIMING. It gets no chase and shows "not late yet" (NS-06, NS-07).
- Every transition writes an audit event in the same transaction (hash chain), and every L2 step needs an approval with a user and a time (NS-12 approver matrix: only owner approves chase, CA approves flags and learned rules that change tax).

---

## 7. The agentic loop (scope 7–10)
Each scheduled run is one agent step through `AgentRuntime`. It produces a Decision Card that the verifier checks before anything changes; a rejected card changes nothing (NS-32). It also writes feed events (audit), and creates proposals (approvals PENDING) for anything at L2.

| Run (date from packs) | Agent behind the port | Does | L |
|---|---|---|---|
| 8th: IMS check | EXCEPTION (`run_exception`) | Match the IMS/2A view against bills; open chase, unknown and timing cases | L1 |
| 9th: chase | RESOLUTION (`run_resolution`) | Draft one message per supplier in the supplier's language (template-first, versioned templates `p-chase-01.{kn,ta,hi,en}`, banned-phrase linter); propose sending | L2 proposal |
| 14th: 2B | WATCHER (`run_watcher`, new) | Read the latest 2B import (or say it's missing and propose the bookkeeper upload it), recompute figures, mark carried, flag unknown records before deemed acceptance, propose IMS actions | L1 + L2 proposals |
| 20th: deposit | WATCHER | Deposit reminder with the to-pay figure and the Rule 88B note | L1 |
| Next 14th: closure | WATCHER | Check the new 2B for carried bills; verify or re-chase | L1 + L2 proposal |

- **Agents decide nothing about money.** They call rule functions (matcher, figures, timing) as tools; the card cites the rule results; the verifier recomputes every number in a claim. LocalRuntime agents are deterministic (template + rules). An LLM is used only where the Lyzr adapter runs, and only to pick from the allowed actions and phrase the rationale.
- **Scheduling.** `agent_runs` holds one row per (business, period, kind). `due_runs(as_of)` lists what is due. The production cron calls `/api/agent-runs/tick` daily with the real date, and the demo calls `/runs?as_of=` for each demo date (9, 10, 11, 14, 20 Dec, 14 Jan). Re-running a date is a no-op. The snapshot filters runs, events and imports by business date ≤ `as_of`, so stepping the demo back still shows the earlier state.
- **Plan and feed.** The plan lists the period's runs from `agent_runs` and the schedule pack, ticked when they have run. The feed reads audit events and Decision Cards (plain-English summary, plus a "Why?" pointing at the card).
- **Learning (9).** When a correction is recorded (a capture corrected, an IMS choice, a CA decision), the resolution agent may propose a learned rule: versioned, attributed, status PROPOSED.
  - The owner or bookkeeper accepts it. A rule with `changes_tax_outcome` goes to AWAITING_CA and is never auto-applied.
  - Examples follow the mock decisions: "Always send shop-floor tile bills to your CA to check" (routes only), and "Kaveri's bills: always ask for a corrected bill when the rate differs".
  - Active rules shape later proposals, each citing the rule id. They never change a tax figure without a CA approval.
- **Lyzr (10).** `LyzrRuntime` implements the same port behind `AGENT_RUNTIME=lyzr`. Lyzr agents receive the same inputs and tool results and return a proposed action. Our verifier checks the card exactly as for local.
  - A parity test replays the sample month through both runtimes and asserts the same proposed actions per run (RQ-17). In CI it uses recorded Lyzr responses; a live run is opt-in through `just` with keys.
  - The Lyzr API details are UNVERIFIED until I read their current docs.

---

## 8. The sample business (scope 6)
New set `data/synthetic/sms-2026-11/` (SYNTHETIC, badge SAMPLE), generated by `gen_bills --profile sri-murugan`, plus a manifest that cites R2 §9 line by line.

- **Purchase bills.** R2 §9.2 P1, P2 (cement 18%, Krishnagiri, 5 Nov), P3a (3 invoices, Nandi Paint), P4 and P5 (own-shop tiles).
  - Reused unchanged from d1-hosur, so the mock's sha256s stay valid: **hosur-013** = P3b, bill 0457, and **hosur-004** = cement at 28% (extra to R2, held).
  - The other d1-hosur bills stay a rules test set and are **not** in the sample month. This is the fix for the R2-vs-d1-hosur mismatch: the month's purchases are exactly R2 §9.2, plus hosur-004 held.
- **Sales.** S1 (B2C 5%), S2 (B2B 18%, several invoices), S3 (IGST to Bengaluru), as a sales register CSV and a GSTR-1-style JSON.
- **November IMS/2A view (8 Dec).** P1, P2, P3a, P4, P5, hosur-004, and the unknown tiles record (taxable ₹40,000, tax ₹7,200). 0457 is absent.
- **November GSTR-2B (14 Dec).** The same, with 0457 absent. The unknown record is shown rejected, the story path. The December GSTR-2B (14 Jan) shows 0457 (supplier filed 12 Jan).
- **People, suppliers, CA flag P5, and the story's CA sign-off assumption** (labelled, as in the mock).
- **Loading.** `just demo-load` runs `uv run --env-file ../.env.demo …` against the Neon demo branch: migrate, load, run the schedule up to a date. I never read `.env.demo`; it's passed to uv.
- **Bills skip the LLM.** Bills load as documents with an extraction copied from the manifest (`model_name: "synthetic-manifest"`, labelled), so no live Gemini call is needed.

---

## 9. PRs, in order (one branch each from origin/main after the previous merges)
| # | Branch | Lane | Contents | Proof |
|---|---|---|---|---|
| 1 | `feat/S2-contract` | A+B, review A and C | API models for snapshot and actions plus the §2.3 additions; routes as 501 stubs; `AgentRuntime` port additions; this plan | `test_s2_contract_*`: models round-trip the mock's own snapshot JSON for each demo date (exported from web/ as a fixture, read-only) |
| 2 | `feat/S2-B-reconcile` | B | Migration 0002; importers (2B JSON, 2B Excel*, IMS/2A, GSTR-1 JSON, sales CSV); tiered matcher; timing; case opening; TAX_RATE expected amount; packs v2 | `test_ns02_*`, `ns03`, `ns04`, `ns06`, `ns07`, `ns26`, `ns30`, `ns31`; `just test-db` for triggers and migration |
| 3 | `feat/S2-B-figures-sample` | B | `figures.py` + trace; the sample data set; loader; `just demo-load` | `test_r2s9_four_numbers_exact`; trace sums equal figures |
| 4 | `feat/S2-A-agent-loop` | A | Exception/resolution/watcher agents; `agent_runs`; tick and run-as-of; proposals; plan and feed; chase templates and linter | `test_s2_loop_sample_month_*` steps 8 Dec → 14 Jan and checks cards, proposals, feed, cases at each date; `ns32` |
| 5 | `feat/S2-snapshot-actions` | A+B | Snapshot builder, `/me`, actions (L2 approvals), case lifecycle, supplier response, demo reset | `test_s2_snapshot_matches_mock_*`: per demo date, the API snapshot equals the mock's except agreed differences (ids, extra bills); `ns12` |
| 6 | `feat/S2-A-learning` | A | Learned rules, CA path | `test_s2_learned_rule_changes_tax_needs_ca` |
| 7 | `feat/S7-A-lyzr` | A | `LyzrRuntime` + recorded parity | `test_rq17_lyzr_parity_sample_month` |

**Cut line for Sunday:** PRs 1–5 are needed for the swap. 6 and 7 follow. Today is Thu 10 Dec, so this is tight. If it slips, PR 4 ships the 8th, 9th and 14th runs first and the 20th and closure runs a day later; I'll say where we stand at each PR.

*Excel import needs a new dependency (see D3).

## PR 2 plan: reconcile (approved 10 Dec 2026, implemented)
Branch `feat/S2-B-reconcile` from origin/main (`15dac22`). Lane B, plus the one import route. No contract or `web/` change.

**Steps**, with `just test` after each:
1. **Packs.** `gst.timing_windows` v2 (UNVERIFIED): monthly GSTR-1 due day, QRMP quarterly due day, GSTR-2B day, IMS deemed acceptance, each naming the official source that would settle it. `gst.tolerances` v3 (DESIGN_CHOICE): invoice-number normalisation, month-end window, how many later periods to search.
2. **Migration 0002**, only what this PR uses: `clients.slug`, `clients.is_sample`, `users.slug`, roles BOOKKEEPER and FAMILY; new `suppliers` (GSTIN, name, filing frequency), `import_batches`, `return_records`, `sales_records`, `matches`; `passports.period` and subject reference (unique, so a re-run opens nothing twice); type RATE_MISMATCH. `gstr2b_snapshots` and `gstr2b_records` are dropped; the migration stops if either holds a row. Imports, records and matches are append-only (ORM guard and Postgres triggers).
3. **Imports.** GSTR-2B JSON and Excel (`openpyxl`, approved in D3), IMS/2A view JSON, GSTR-1 JSON, sales register CSV. Original bytes, SHA-256, `as_of` and `received_on` are stored with an IMPORT_RECEIVED audit event. An unknown layout is rejected whole. Layouts are UNVERIFIED; test files are synthetic. `POST /api/businesses/{id}/imports` replaces its 501: bookkeeper only, demo header, sample businesses only (D2).
4. **Matcher** (`rules/matching.py`, pure). EXACT: GSTIN, invoice number, date. NORMALISED: normalised number, date within the pack window. CANDIDATE: anything ambiguous (two hits, conflicting prefixes), left for a person. One record matches at most one bill; amount is never a key. A match whose amounts differ beyond tolerance is a value mismatch.
5. **Timing** (`rules/timing.py`, pure). An absent bill is TIMING, with its expected date, if the supplier is QRMP and the quarter's due date has not passed, or it is a month-end bill that may land in the next period. A bill found in a later period is matched, with a timing note.
6. **Cases** (`passports/reconcile.py`): `reconcile(client, period, as_of)` reads only what had been received by `as_of`, writes matches, and opens, in OPEN, with audit events in the same transaction:
   - supplier chase (MISSING_IN_2B): bill absent and not TIMING. A TIMING passport becomes this one once its date passes.
   - unknown record (UNKNOWN_IN_2B): record with no bill and no candidate.
   - rate mismatch (RATE_MISMATCH): from a TAX_RATE FAIL, which now also carries the expected tax amount.

   It is a service with no HTTP trigger. PR 4 calls it from the agent run, behind a verified Decision Card.

**Tests:** `ns02` (same amount, no false match), `ns03` (INV/24-25/0045 = 45), `ns04` (unknown record, deemed-acceptance date), `ns06` (QRMP, not late yet), `ns07` (31st bill, next period), `ns26` (hosur-004 judged by the pack in force on its invoice date; rate case opens), one accept and one reject per importer, re-run is a no-op, 18,000 vs 16,000 flagged (BUILD_PLAN S2 exit). `just test-db` for the upgrade from 0001 and the triggers.

**Choices (all approved, 10 Dec 2026)**
1. A value mismatch opens a VALUE_MISMATCH passport as a fourth type, because the S2 exit check needs it. The snapshot still leaves it out (§6).
2. A supplier with UNKNOWN filing frequency is treated as monthly, and the case says the frequency is assumed.
3. NS-30 and NS-31 move out of this PR: both limit how a case *advances*, and nothing advances cases until PR 4 and 5.

**Follow-ups (not in this PR)**
| Item | Goes to |
|---|---|
| Business, people and supplier display fields; document `external_ref`, `badge`, `source`; sample files and loader | PR 3 |
| `gst.credit_utilisation` pack, figures, trace | PR 3 |
| `agent_runs`, agent schedule pack, Decision Cards for reconcile, verifying a case from a later 2B | PR 4 |
| NS-31 staleness limit (agents don't advance on a stale 2B) | PR 4 |
| `ca_flags`; NS-30 guard on Ready to sign | PR 5 |
| `learned_rules` | PR 6 |
| A person deciding a CANDIDATE match (stored now; no action or screen for it) | PR 5, needs a contract addition |
| A business received date for bills (reconcile uses the invoice date for `as_of`) | PR 3 |
| SPLIT_MERGE and CREDIT_NOTE_UNMATCHED cases (credit note rows are imported and stored, not matched) | Unscheduled |
| Contract kind for value mismatch (lanes A and C) | Unscheduled |

## PR 3 plan: the four numbers and the sample business (approved 10 Dec 2026, implemented)
Branch `feat/S2-B-figures-sample` from origin/main (`c227b68`). No LLM calls. No change to API models, `schemas/` or `web/`.

**Steps**, with `just test` after each:
1. **Migration 0003.** `documents`: `received_on`, `external_ref`, `badge`, `source` (set at insert). Display fields on `clients` (town, state name, scheme), `users` (lang) and `suppliers` (city, state, lang, WhatsApp number). `clients.retired_at`. New `ca_flags`, and append-only `ca_flag_decisions` (option, who, when; the latest counts).
2. **Received on.** Reconcile reads a bill from `received_on` if set, otherwise from its invoice date. The invoice date still decides its tax period and matching. New uploads get today's date (IST).
3. **Packs.** `gst.credit_utilisation` v1 (UNVERIFIED; s.49(5), Rule 88A). `gst.tolerances` v4 (DESIGN_CHOICE) adds the even split of leftover IGST credit.
4. **Figures** (`rules/figures.py`, pure, `Decimal`), from what had been received by `as_of`:
   - Tax collected: the period's GSTR-1, or the sales register if there is none. Never both added.
   - Credit confirmed: records in the 2B (before it arrives, the latest IMS view) that match a bill, are not rejected, and are not held by a rate mismatch or by a CA flag that is undecided, "blocked" or "temporary".
   - Stuck: the period's bills that are absent from that record and not just early.
   - Cash to pay: the set-off of credit confirmed against tax collected. "If fixed": the same with stuck added; fix-by and pay-by dates come from the timing pack.
5. **Trace.** `GET /figures/{period}/trace` replaces its 501. Each figure lists its sales rows, bills, records, holds and set-off steps, with why each is in or out, and the packs used. Sample businesses only, since there is no sign-in yet.
6. **Sample data** `data/synthetic/sms-2026-11/` (SYNTHETIC): R2 §9.2 purchases, with hosur-013, hosur-004 and hosur-007 reused byte for byte; sales register CSV and GSTR-1 JSON; IMS views of 8 and 10 Dec (the unknown tiles record appears on the 10th, as in the mock); 2Bs of 14 Dec and 14 Jan; people, suppliers and the P5 CA flag.
7. **Loader and `just demo-load`.** Migrates, then in one transaction creates copy N (`sri-murugan-run-N`), stores the bills with manifest extractions (`synthetic-manifest`), runs the real rules, `receive_import` and `reconcile` at each story date. `sri-murugan` means the newest copy. Copies older than the last 10 are retired: refused by the API, rows kept. The recipe clears any `DATABASE_URL` loaded from `.env` before `uv run --env-file ../.env.demo`, because an existing variable would win and load the wrong database.

**Golden test** `test_r2s9_four_numbers_exact`, on data loaded by the real loader:

| Case | Tax collected | Credit confirmed | Stuck | Cash to pay |
|---|---|---|---|---|
| 14 Dec | 90,600 | 59,000 | 9,000 | 31,600 |
| 0457 fixed by the 11th ("if fixed") | 90,600 | 68,000 | | 22,600 |
| CA marks the P5 tiles "not blocked" | 90,600 | 62,600 | 9,000 | 28,000 |

Also: trace lines sum to each figure; set-off steps; 8 Dec reads as an estimate with the same numbers; loading twice makes two independent copies; the 11th retires the first; a bill received after `as_of` is not counted; `just test-db` for 0003 and the new trigger.

**Answers and additions (approved with the plan)**
1. **hosur-007** is loaded and left out of all four numbers; the trace says why (the GSTIN). No supplier chase. It is the same bill as the mock's A-117. The mock files it under Kaveri Agencies (`29GODOE6094V6ZP`), but the bill prints `29AJKVP3755C9ZU`, which fails the check.
2. **Tiles** means the ₹3,600 shop-floor bill (P5). Until the CA decides it is "held for the CA's decision", never "blocked". The app never decides eligibility.
3. **CA decision** is an audit event (`CA_DECIDED`) with who and when, not a table (replaces step 1's `ca_flag_decisions`). The owner's answer about the unknown record is stored the same way (`OWNER_ANSWERED`). Buttons stay in PR 5.
4. **`demo-load`** was run on the dev database only (`just demo-load-dev`). The demo database needs the user's OK.
- A test pins the sample to the mock's fixtures (`test_s2_sample_mock.py`).
- The unknown ₹7,200 record never counts, in any of: not mine, pending, mine, no action. The four numbers are the same in each, as in the mock. With nothing done in IMS, its trace line starts "Risk".
- Tax is worked out per head (IGST, CGST, SGST), then summed. `gst.credit_utilisation` v1 names s.49 and Rule 88A and stays UNVERIFIED (texts not fetched).
- Copies share stored files: new `originals` table, one row per SHA-256.
- Results depend only on the data and `as_of`: our own settings resolve by their newest release (`PackRegistry.settings_date`), not today.

**Before merging.** Render deploys `main` automatically and does not run migrations, and this code needs migration 0003. Run `demo-load` against the demo database first (it migrates, then loads). The migration only adds, so the code already deployed keeps working.

**Follow-ups from PR 3**
| Item | Goes to |
|---|---|
| Bookkeeper follow-up (not a supplier chase) for a bill whose supplier GSTIN fails its check, e.g. A-117: raise it | PR 4 |
| The same follow-up: show it, and record the bookkeeper's correction as new evidence | PR 5 |
| The loader calls `reconcile` directly, so a loaded copy already has its three cases. The agent runs must expect that and still write their Decision Cards and feed events | PR 4 |
| Demo reset calls the loader, so the deployed image needs `data/synthetic/sms-2026-11` and `d1-hosur` | PR 5, with lane C |
| Snapshot lists more bills than the mock (all of R2 §9.2) and the new bills have no page under `web/public/sample-bills/` | PR 5, with lane C |

## Status (11 Dec 2026)
| PR | State |
|---|---|
| 1 contract | Merged (#46), then aligned with the P2 actions and fields (#49) |
| 1b contract for P3 | In #48, with the P3 screens |
| 2 reconcile | Merged (#50); 410 tests passed with Postgres. GSTR-1 due days, GSTR-2B day and IMS deemed acceptance checked against official pages; IFF window still UNVERIFIED |
| 3 figures and sample | Implemented on `feat/S2-B-figures-sample`; 466 tests pass with Postgres; loaded into the dev database |
| 4 to 7 | Not started |

Added for P3:
- Feed items carry `ruleId`, `level` (L0 to L2) and `undone`; new kind `rule_applied`; new action `step_undone`.
- Proposal kind `confirm_reading` with one `question` and exactly two `options`.
- `GET /api/decisions/{id}` returns `DecisionView`. It answers 501 until PR 5.
- Optional `params` (`LineParams`: record ids, amount, date, round, action, answer) on plan, feed and proposal items, so the screen can write its own line. `summary` and `why` stay English for the CA's log. `types.ts` doesn't read `params` yet.

Still owed:
- PR 4 fills `params`, `level` and `ruleId`.
- PR 5 implements the snapshot, `step_undone` (refusing L2 steps) and the decision view. It passes `as_of` to `catch_up_on_read` and filters feed, events and imports by it.

## Out of scope
Telegram, custom-rule validation (P5), voice, real GSP/portal access, any change in `web/`, cron wiring in deploy config (lane C; I provide the endpoint and recipe).

## Decisions (10 Dec 2026)
1. **Closure.** The 2B match marks the bill verified (L1, reversible), and the owner sees "credit is back" (stage `closed`, `verifiedOn`). A person closes the passport with one tap, with who and when recorded: the CA, or the owner if no CA is linked. Contract: action `case_closed`, field `passportClosed`, event kind `closed`.
2. **Demo header.** `X-Person-Id` chooses the signed-in person. It is accepted only for sample businesses, labelled demo (`Me.demo`), and rejected for any real business.
3. **Dependencies.** `openpyxl` and `httpx` are approved.
4. **Daily trigger.** A GitHub Actions schedule calls `/api/agent-runs/tick` once a day. The tick and "run as of date" endpoints need `Authorization: Bearer $AGENT_RUN_TOKEN` (a GitHub secret plus a Render env var, listed in `.env.example`); without it they answer 401.
5. **Demo reset.** It makes a fresh copy of the sample business, and at most the last 10 copies are kept. Audit rows can't be deleted (non-negotiable 3), so older copies are *retired*: unlisted and refused by the API, but their rows stay.
6. **The P5 decision.** The CA's tiles decision moves the numbers (₹62,600 / ₹28,000 on "not blocked"). That is correct and kept. The default demo path stays as R2 has it.

7. **The demo stepper (D7).** A snapshot read may run the agent steps due up to `as_of` without the token, **only for sample businesses in DEMO_MODE**. Each step runs at most once per sample-business copy, keyed by (copy, period, run kind), and is replayed from its stored result on later reads, so the demo is identical every time. Steps actually run count against the existing PROCESSING rate limit (per client and per IP), all in one count: over the limit nothing runs; replays are free. Real businesses always need the token. Implemented in `app/runtime/catch_up.py` with an insert-once store port (PR 4 backs it with `agent_runs`); tests `test_d7_*` in `tests/test_s2_catch_up.py`.

## Risks / open questions
- **D1 Who closes a chase case.** Your brief says it is "closed only when the next GSTR-2B shows the bill". The passport rules (and a DB constraint) say only a human sets CLOSED. **Recommendation:** the 2B match moves the passport to READY_TO_SIGN and sets `verifiedOn`. The owner's screen shows stage `closed` ("credit is back"), because the government record proves it. Passport CLOSED (RESOLVED) is set by the CA with one tap in the evidence pack, with user and time recorded.
- **D2 Who "me" is.** There is no auth yet, and real OTP is out of scope. **Recommendation:** demo sign-in by `X-Person-Id` (person slug), accepted only for sample businesses and labelled demo; the approver matrix is still enforced by role.
- **D3 Dependencies.**
  - `openpyxl` (pure Python, so Application Control is fine) for the Excel 2B import. Without it, the import is JSON only, plus Excel as CSV export.
  - `httpx` as a main dependency for the Lyzr adapter. It is already installed via `fastapi[standard]`, but it should be declared.
  - No scheduler library: the cron calls the tick endpoint.
  - OK to add both?
- **D4 Real-date schedule.** A daily cron must call `/api/agent-runs/tick`, either a Render cron job or a GitHub Actions schedule. That is lane C deploy config. OK for me to add `.github/workflows/agent-tick.yml`, or should lane C?
- **D5 Demo reset vs append-only.** Audit events can't be deleted. **Recommendation:** reset creates a fresh copy of the sample business (new client, same slug suffix `-run-N`); the old one stays for audit. The alternative is resetting the Neon demo branch.
- **D6 Contract additions (§2.3).** The plan, feed, proposals, learned rules, `supplier_said` and the new actions are not in §5 yet. Lane C's P3 and P4 must agree the shapes in PR 1.
- **Portal formats are UNVERIFIED.** The 2B JSON follows GSTN's published 2B layout (`docdata.b2b[].inv[]`, dd-mm-yyyy). The IMS and 2A view layouts are less well documented. Every sample file is labelled, and the importer rejects unknown layouts rather than guessing.
- **The P5 CA decision moves the numbers.** If the CA chooses "not blocked", credit confirmed becomes ₹62,600 and to pay ₹28,000. That is correct, deterministic behaviour, but the mock never shows it. Is that OK?
- **The unknown-record supplier town ("Hosur")** isn't in a 2B record; it has a GSTIN, trade name and state only. The sample's trade name carries it. In real data the town may be missing.
- Worktree: this branch lives in `C:\dev\ledgerguard-s2` so `main` stays checked out in `C:\dev\ledgerguard`.
