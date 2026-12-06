# 14 — Regulatory agility, data sources, and the agent decision contract

(Numbered 14 because another planning session already used 12 and 13. Merge as needed.)
Labels: FACT (sourced) · UNVERIFIED · ASSUMED · PROPOSAL.

## 1. Principle
Change lives in **data**, not code. Judgement lives in **agents**, but every agent output is **verified by deterministic code** and **recorded as evidence-linked artifacts**. Agents may act freely on reversible internal steps; anything external or money/legal-adjacent needs a human.

## 2. Rule packs (regulation as versioned, effective-dated data)
Everything that can change by notification or advisory is a rule pack, not a constant in code: tax-rate tables, thresholds (e.g. e-way bill value), due-date calendar, tolerances, state-code table, IMS windows, banned-phrase list, bank-statement parser profiles.
```yaml
pack: gst.thresholds.eway_bill
version: 3
supersedes: 2
effective_from: <date stated in the notification>
effective_to: null
value: { inr: <amount from source> }
status: UNVERIFIED            # UNVERIFIED | VERIFIED | DESIGN_CHOICE
source: { url: <official URL>, citation: "<rule/notification no.>", fetched_at: <ts>, sha256: <hash of fetched text> }
verified_by: null             # CA name + date when VERIFIED
golden_tests: [tests/rules/eway_threshold.yaml]   # includes examples quoted from the source
```
- **Bitemporal**: each evaluation records the rule version in force on the *invoice/tax-period date* (valid time) and the date we learned the rule (system time). Replaying a case "as of" any date is possible.
- **UNVERIFIED gate**: unverified packs may run in shadow mode and show hedged wording, but never close a passport or appear as fact.
- **Staleness policy**: every pack and data snapshot carries `as_of`; if older than N days (config), the UI shows "rules as of <date>" and agents may not auto-advance a case that depends on it.

## 3. Regulation-watcher loop (agentic, human-gated)
1. Watcher agent fetches official sources on a schedule: CBIC notifications/circulars, GSTN advisories and newsletters, PIB, GST Council releases; for banks, RBI/Sahamati circulars. (Only sources it can fetch legitimately; no portal scraping.)
2. Extracts candidate changes into a **structured diff** (which pack, old->new, effective date, source span).
3. Drafts the new pack version + golden tests built from the source's own examples.
4. **Impact scan**: re-evaluates open passports and the regression suite under the new version; produces "N cases would change, here is each diff".
5. Opens a change request (status UNVERIFIED). A CA/accountant reviews and sets VERIFIED. Only then does it affect real outcomes.
6. Deploy = data release (no code change). Rollback = previous version.
Limit to state honestly: the agent finds and drafts; **it cannot certify**. Humans own VERIFIED.

## 4. Data sources: what we rely on (honest matrix)
| Need | Source | Access reality | Prototype | Production path |
|------|--------|----------------|-----------|-----------------|
| GSTR-2B / IMS records | GST portal | No open public API. Access runs through GSP/ASP providers with the taxpayer's own consent (My Profile > Manage API Access, OTP, chosen duration). FACT (portal/GSTN-reported) | **User-uploaded GSTR-2B JSON/Excel + synthetic file** | GSP integration after consent; sandbox uses synthetic GSTINs; GSTN sandbox credentials are reportedly processed fortnightly (ClearTax docs) so do not plan on them inside a 3-day build |
| GSTIN existence/status | GST portal public search (captcha) / GSP "verify" APIs | Don't scrape the portal | Format + checksum only; "status" is a labelled mock | GSP verification API |
| E-invoice / e-way bill | IRP / e-way bill system via GSP | Registration + credentials | Checklist only (no calls) | GSP APIs, sandbox first |
| Tax rates, thresholds, due dates, HSN/SAC | CBIC notifications, GST portal | Published documents, not a live DB | **Versioned rule packs** | Same + watcher loop |
| Bank / UPI cash flow | Bank statements (PDF/CSV) | Easy | **Upload parsers + balance-reconciliation validator** | Account Aggregator: FIU onboarding with an AA via Sahamati's process; sandboxes exist; FIUs typically need regulatory standing or a partner (verify) |
| LLM / OCR / STT | Providers | Keys, quotas, outages | Live optional; mock default | Multi-provider fallback |
**Bottom line for the prototype: no live government or bank database is required.** Every external dataset is a dated, hashed snapshot behind a port; a live adapter is a later swap, not a redesign.

## 5. Where the LLM acts vs where code decides
| Task | Who | Why / safeguard |
|------|-----|-----------------|
| Read messy bills, handwriting, Indic scripts | LLM (vision) | Schema output + checksum/arithmetic validators + per-field confidence; low confidence -> human |
| Classify document type | LLM + validator | Confusion matrix in eval; abstain allowed |
| Decide pass/fail of a rule | **Code** | Deterministic, versioned, tested |
| Generate root-cause hypotheses | LLM | Must cite evidence IDs for/against; verifier checks each citation exists and supports the claim |
| Choose next action / plan investigation | LLM (planner) | Must pick from allowed actions; state machine rejects others |
| Gather evidence (history, similar cases, rule pack lookups) | Agent with read-only tools | Autonomous, logged |
| Draft messages | Template + LLM paraphrase | Linter blocks banned phrases and any number not from a rule result |
| Regulatory change drafting | LLM | Human CA verifies |
| Learn from overrides | Agent proposes rule/pack tweaks | Goes through the change-request path |

## 6. Autonomy levels (agency without recklessness)
- **L0 read/analyse**: fully autonomous (fetch evidence, compare, rank, hypothesise).
- **L1 internal reversible writes**: autonomous (open passport, set priority, schedule a re-check, ask owner to retake a photo).
- **L2 external or books-affecting**: needs recorded human approval (message a supplier, accept an override, sign-off, any simulated filing).
- **L3 never**: real filing, ITC-eligibility conclusions, changing an original amount.

## 7. Decision Card (every agent step writes one; this is the audit/reasoning record)
```json
{
  "decision_id": "dc-000123", "passport_id": 17, "ts": "...", "agent": "RESOLUTION", "autonomy_level": "L2",
  "inputs": { "evidence_ids": ["ev-1","ev-2"], "rule_pack_versions": {"gst.match.tolerance": 2}, "snapshot_as_of": {"gstr2b": "..."} },
  "tools_called": [ {"tool": "reconcile", "args_hash": "...", "result_ref": "res-77"} ],
  "hypotheses": [ {"cause": "supplier_reported_wrong_amount", "supports": ["ev-1"], "against": [], "rank": 1},
                  {"cause": "timing_not_yet_reflected", "supports": [], "against": ["ev-2"], "rank": 2} ],
  "proposed_action": { "type": "DRAFT_SUPPLIER_QUERY" },
  "rationale": { "claims": [ {"text": "Invoice and supplier record differ by the stated amount", "cites": ["ev-1","ev-2","rule:M-002@v2"]} ] },
  "confidence": "RULE_VERIFIED | UNCERTAIN | NEEDS_PROFESSIONAL_REVIEW",
  "verifier": { "schema_ok": true, "citations_valid": true, "action_in_allowed_set": true, "linter_ok": true, "arithmetic_recomputed": true },
  "approval": { "required": true, "by": null, "at": null },
  "model": { "name": "<pinned>", "prompt_version": "p-14", "temperature": 0 },
  "prev_hash": "<hash of previous event>", "hash": "<hash of this record>"
}
```
- **Traceability is built from verifiable artifacts** (evidence IDs, rule versions, tool calls, approvals), **not from the model's free-text thinking**, which is not a reliable record of why it acted. The human-readable explanation is generated *from* the Decision Card and a checker confirms every cited ID exists and supports the statement.
- **Card hash (pinned in S0)**: `card.hash = sha256_hex(prev_hash_or_"" + canonical_json(card without "hash"))`. `prev_hash` is the previous card's hash in the same chain (`""` for the first; the card JSON stores it as `null`, hashed as `""`). `canonical_json` is `app.audit.chain.canonical_json`, with the same rules as the audit chain: sorted keys, compact separators, UTF-8, Decimal as a plain string, UTC datetimes with microseconds and `Z`, floats and naive datetimes rejected. The only float in a card is `model.temperature`; for hashing it is first converted to a normalised plain decimal string (`0` and `0.0` both become `"0"`, `0.20` becomes `"0.2"`). `ts` and `approval.at` are hashed as UTC `...Z` strings in the same form.
- **Tamper-evident**: audit events are hash-chained (each stores the previous hash); a verify command recomputes the chain.
- **Replay**: re-run any decision from stored inputs (mock runtime) and compare; a difference is a regression.

## 8. Accuracy and reliability controls
- Pinned model + prompt versions; temperature 0; structured outputs; golden-set regression gate in CI (fail the build below thresholds you set from measured baselines).
- Double extraction (two passes or two models) + validators (GSTIN checksum, line items sum to total, words vs figures); disagreement -> ask human. Abstaining is a correct output.
- Idempotent tools, timeouts, one retry, fallback provider, durable job queue, circuit breaker; degraded mode (docs/04).
- Calibration check: confidence buckets vs actual correctness on the hold-out set; report it.
- Prompt-injection hygiene: document text is delimited data; outputs schema-validated; adversarial set in eval.

## 9. Eval metrics specific to agent quality (report with n)
Citation validity rate (target 100%) · unsupported-claim rate · action-in-allowed-set rate · unapproved L2 actions (target 0) · replay determinism rate · abstention precision (did it ask when it should) · rule-version correctness on date-shifted cases (NS-26) · time-to-adopt a rule change (watcher -> verified pack) on a simulated notification.

## 10. Requirements to add (paste into REQUIREMENTS)
| REQ | Tier | Requirement | Acceptance |
|-----|------|-------------|-----------|
| K1 | P0 | Regulation is data: rule packs with version, effective dates, source, status | Changing a threshold needs no code change; tests cover pack loading |
| K2 | P0 | Bitemporal evaluation; each result stores rule versions | "As of" replay reproduces results |
| K3 | P1 | Impact scan on pack change | Lists changed cases with diffs |
| K4 | P2 | Regulation-watcher agent drafts pack changes + golden tests; human verifies | Simulated notification -> reviewed pack in <1 working session |
| K5 | P0 | Decision Card for every agent step; verifier results stored | 100% of steps have a card with valid citations |
| K6 | P1 | Hash-chained audit log + verify command | Tampering test fails verification |
| K7 | P0 | Autonomy levels enforced in the tool layer | L2 without approval is impossible (test) |
| K8 | P1 | Staleness warnings for rules/data snapshots | Banner + no auto-advance when stale |
| K9 | P1 | Bank-statement parser profiles + balance-reconciliation validator | Statement with broken balance chain is rejected with reason |