# BUILD_PLAN

Prototype for Tech4Bharat 2026, Problem 3.1. Three build days, four days of field sessions and iteration.
Dates ASSUMED: Day 1 = Mon 7 Dec 2026, submission Sun 13 Dec by noon. Confirm on the platform.

Lanes: **A** agents and runtime (Claude Code) · **B** rules, data, evaluation (Claude Code) · **C** frontend (Antigravity) and deploy.

## Principles
- Every slice is a thin end-to-end path on the live URL, not a layer.
- A slice is done only when its scenarios pass in CI and on the deployed app.
- Rules decide; agents propose; humans approve and close.
- Regulation is data: anything a notification can change lives in a versioned rule pack (docs/14 §2), never in code.
- Every agent step writes a Decision Card; code verifies it before anything happens (docs/14 §7).
- Autonomy is enforced in the tool layer: L0–L1 autonomous, L2 needs a recorded approval, L3 impossible (docs/14 §6).
- Web is the only real channel in the build; everything else sits behind a port. External data is a dated, hashed snapshot behind a port.

## Vertical slices

| Slice | Path | Exit criteria | Demo beat | Day |
| --- | --- | --- | --- | --- |
| S0 Skeleton | Upload → store original with hash → show it | Live URL, CI green, DB live, RQ-01 test passes | — | 1 AM |
| S1 One bill, one rule | Upload → classify → extract → rules from packs → passport | NS-10, NS-13, NS-21 pass; RQ-04–06; K1 (packs load, no constants in rule code); each rule result stores pack ID + version; extraction writes a Decision Card (K5) | Bill read with confidence; rule shows "pack v2, UNVERIFIED/VERIFIED" | 1 PM |
| S2 Reconcile | 2B snapshot import with IMS field → tiered match → mismatch and timing passports | NS-02–04, NS-06, NS-07 pass; snapshot stored with as_of + hash | ₹18,000 vs ₹16,000 flagged; timing shown as not late | 2 AM |
| S3 Approval gate | Resolution agent Decision Card → verifier (schema, allowed action, citations exist, numbers recomputed, linter) → L2 approval → simulated send | NS-12, NS-20 pass; K7: L2 without approval impossible (test); RQ-11, RQ-13 | Staff blocked, owner approves; card shown behind "Why?" | 2 PM |
| S4 Recovery loop | Corrected evidence → re-extract → re-validate → Ready to sign → diff → sign-off | NS-08, NS-17, NS-23 pass; K6 hash chain + `just verify-audit`; NS-29 tamper test fails verification | Wrong correction stays open, right one closes | 2 PM–3 AM |
| — **Cut line** — | Everything above must ship. Everything below ships if S0–S4 are green by Day 3 noon. | | | |
| S5 Evaluation | Harness over D1–D3 + LLM-only baseline + agent metrics | RQ-19, RQ-20; citation validity, unapproved L2 count, replay-from-record determinism, abstention precision, all with n | Eval page | 3 |
| S6 Owner language + voice | Hindi/Kannada owner view; voice-note answer → STT → read back in text → owner confirms → used (L1 only) | RQ-16, NS-27 pass; voice never sets an amount without confirmation | Kannada voice reply confirmed on screen | 3 |
| S7 Runtime adapter | Lyzr adapter behind the runtime port | RQ-17 parity: same Decision Card actions for D1 sample | Toggle runtime | 3 |
| S8 Second channel | Telegram adapter on the channel port (text + voice notes) | RQ-02 parity test passes | Bill and voice note from Telegram | 4 |
| S9 Rule-change loop | Simulated notification → watcher drafts pack diff + golden tests → impact scan → CA verifies → data release | NS-26, NS-28 pass; K3, K8, K4 (simulated input only) | "Tolerance changed: 3 open cases affected" | 5 |
| S10 Ideas from sessions | I-04 payment hold, NS-05, NS-11, NS-24, NS-25 | Chosen by field findings | — | 5–6 |

## Critical path
Contracts + DB schema + Decision Card schema + rule-pack format (B, Day 1 by 11am) → extraction (A) → rules (B) → passport state machine + tool-layer autonomy (B) → recovery loop + hash chain (A + B) → evaluation (B).
The frontend (C) builds against generated types and a mock API, so it is never on the critical path.

## Day by day

| Day | A | B | C | End-of-day exit |
| --- | --- | --- | --- | --- |
| 1 | Runtime port + local runtime; Decision Card writer; classification and extraction with confidence; second pass only on money fields and GSTIN when confidence is low or a validator fails | Schema, contracts, Decision Card schema, pack format by 11am; packs: state codes, tolerances, tax rates (demo subset), banned phrases, timing windows; GSTIN, arithmetic, tax-type, duplicate rules + tests | Repo, CI, deploys by noon; upload, bill list, passport list on mock then real API | S0, S1 green on live URL |
| 2 | Resolution agent (template drafts, allowed-action list); verifier; re-extraction on new evidence | 2B snapshot importer with IMS field, tiered matcher, timing rule, state machine, tool-layer autonomy levels, linter, hash-chained audit; **freeze D2 at 6pm (written by A or C)** | Passport detail with evidence highlight, approvals screen, "Why?" panel rendering the Decision Card, rule-status badges | S2, S3 green; S4 started |
| 3 | Recovery loop finish; voice-note STT with read-back confirm; Lyzr adapter (S7) | Eval harness, D3, LLM-only baseline, agent metrics, eval page | Diff view, owner view in 3 languages, staleness banner, demo-mode reset, mobile pass | S4 green by noon; S5–S7 by night; tag v0.1 |
| 4 | Telegram adapter (S8) | CA reviews top packs → mark VERIFIED where confirmed; eval on consented field bills (D4) | Run sessions | Field notes as counts; ranked issue list; pack statuses updated |
| 5 | Watcher (simulated notification) + impact scan (S9) | Fixes; S10 items chosen from sessions | Fixes | v0.2 deployed, eval re-run |
| 6 | Mentor review; second short user round | Final eval run; numbers frozen for the deck | Deck and demo rehearsal | Final change list |
| 7 | Backup demo recording | README, eval report | Demo video, submission | Submitted by noon |

## What we will not build
Live GST portal or GSP access, live GSTIN status, filing, ITC-eligibility conclusions, live regulation fetching (the watcher runs on a supplied notification text), bank-statement parsing and Account Aggregator (roadmap, docs/14 K9), dispatch checklist, PDF export, a real WhatsApp integration.

## Definition of done for the prototype
- All T1 scenarios pass in CI and on the live URL.
- Every agent step has a Decision Card with verifier results; unapproved L2 actions = 0 in the eval.
- `just verify-audit` passes on the demo database and fails on the tamper test.
- Eval page shows D2 results with n, the LLM-only baseline, agent metrics and the D3 injection count from the live system.
- Every rule result shows its pack version and status; every screen carries the synthetic / simulated / not-advice badge.
- README: setup in 5 `just` commands, env key names, known limits.
