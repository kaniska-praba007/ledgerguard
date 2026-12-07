# S1-runtime-extraction plan

Lane: A (stand-in until A is onboarded) · Issue: #2, #3 · Author: Claude Code for owner · Date: 2026-12-07

## Goal
S1 exit check (docs/BUILD_PLAN.md): upload → classify → extract with per-field confidence → six rules from packs → a Decision Card per agent step, each rule result showing pack id, version and status.

## Scenarios and requirements covered
NS-21 (not an invoice), NS-32 (verifier rejects a bad card), NS-26 and NS-30 end to end (Nov intra-state cement bill; hedged UNVERIFIED results). RQ-04, RQ-05, RQ-06, K1, K5.

## Approved decisions (owner, 2026-12-07)
- `google-genai` approved; if Application Control blocks it, stop and report before falling back to httpx.
- Lineage: replace `GET /documents/{id}/extractions`; `/passports/{ref}/lineage` stays 501 until passports exist.
- PR-3a (contract, label `contract`, self-merge on green CI) first. **Gap 2 changed: HSN is NOT flattened.** `line_items` is the contract: each line has `hsn_code, description, quantity, taxable_value, cgst_amount, sgst_amount, igst_amount`, each with its own confidence. TAX_RATE checks each line against `gst.tax_rates_demo` for that line's HSN: PASS when all pass, FAIL listing failing lines, UNCERTAIN listing unconfirmed ones. Flat fields stay for single-line bills and as the totals for ARITHMETIC. Test: mixed bill (cement 14%+14%, toothpaste 2.5%+2.5%) fails on the cement line only.
- `gemini-3.8-flash` confirmed in AI Studio. `just extract-live <file> --record` saves a real response as a fixture.

## Contracts touched (separate PR first, PR-3a)
Found while reading; none can wait:
1. `ExtractedField.value` is `str | None`, but `line_items` is a list of `{hsn_code, quantity, unit_price, amount, ...}`. `arithmetic.check_lines` needs a list. Proposal: `value: str | list[dict[str, str]] | None`, and the line fields are strings (Decimal-safe).
2. Rules read flat `hsn_code`, `taxable_value`, `cgst_amount`... and ignore per-line HSN. Proposal: the document agent also emits the flat `hsn_code` only when every line shares one HSN; otherwise it leaves it empty and flags `uncertain` (TAX_RATE then returns UNCERTAIN, never a guess). Multi-HSN rate checking is S2.
3. `extractions.fields` needs no new keys. Field names (all lowercase, as the rules and `gst.invoice_required_fields` use them): `supplier_name, supplier_address, supplier_gstin, recipient_name, recipient_address, recipient_gstin, recipient_state, invoice_number, invoice_date (ISO), place_of_supply, delivery_address, hsn_code, description, quantity, unit, taxable_value, tax_rate, cgst_amount, sgst_amount, igst_amount, tax_amount, total_value, reverse_charge, irn, document_nature, original_invoice_number, original_invoice_date, line_items`.
4. New `AuditEventType` values (no DB CHECK, so no migration): `DOCUMENT_CLASSIFIED`, `EXTRACTION_CREATED`, `DECISION_CARD_WRITTEN`, `CARD_REJECTED`.

## Design
- **Port** `app/runtime/port.py`: `AgentRuntime` Protocol with `run_document`, `run_exception`, `run_resolution`, each returning a `DecisionCardOut`. `LocalRuntime` in `app/runtime/local.py` implements `run_document`; the other two raise `NotImplementedError("S3")` (exception and resolution agents are not in this scope). Lyzr adapter later (S7).
- **Card writer/verifier** `app/agents/card.py`, `app/agents/verifier.py`.
  - Verifier order (skill): schema (jsonschema against `schemas/decision_card.schema.json`) → action in allowed set → every cited ID exists → every number in claims recomputes from rule results → banned-phrase linter (`gst.banned_phrases`). Any failure: card is NOT stored as accepted, no extraction/rule rows written, a `CARD_REJECTED` audit event records which check failed (NS-32).
  - Cite IDs are natural keys, so the card can be built and verified before any row exists: `doc:<id>`, `field:<name>`, `rule:<RULE_ID>`. They are checked against the in-memory extraction and rule outcomes.
  - Allowed set for DOCUMENT cards: `OPEN_PASSPORT`, `ASK_OWNER`, `REQUEST_RETAKE`, `NO_ACTION`, `ABSTAIN`. NOT_INVOICE → `NO_ACTION` (NS-21). Any FAIL → `OPEN_PASSPORT` is only *proposed*; this PR opens no passport (S1 passport state belongs to B).
  - Hash: `sha256_hex(prev_hash_or_"" + canonical_json(card minus "hash"))`, `temperature` hashed as a normalised decimal string, `ts` as UTC `...Z`. Chain per document: `prev_hash` = hash of the document's previous card (found through `extractions.decision_card_id`), else `null`.
  - Autonomy: all document-agent actions are L0/L1; `approval.required` false.
- **Document agent** `app/agents/document.py` + prompts `app/agents/prompts/p-classify-01.md`, `p-extract-01.md`.
  - Classify (INVOICE / CREDIT_NOTE / BILL_OF_SUPPLY / NOT_INVOICE) with abstain allowed. NOT_INVOICE stops here: no extraction, no rules (NS-21).
  - Extract with Gemini structured output; each field `{value, confidence}`; the `uncertain` flag is set by code when confidence < `field_confidence_min` (read from `gst.tolerances`, not hard-coded).
  - Second pass with `GEMINI_MODEL_ESCALATE`, only on money fields, GSTINs and HSN codes, when confidence is below `field_confidence_min` or a validator fails (GSTIN check via the existing `check_gstin`, line/total arithmetic via existing rule functions). If the passes disagree, keep the first value and mark `uncertain` (abstaining is a correct output, docs/14 §8).
  - Document text is delimited as data in the prompt (injection hygiene, docs/14 §8). Raw model output stored for replay (`raw_output_ref`).
  - The model client is a small `ModelClient` Protocol: `RecordedClient` (reads JSON fixtures, used in all tests/CI) and `GeminiClient` (live, used only by `just extract-live`). Model names come from `GEMINI_MODEL_EXTRACT` / `GEMINI_MODEL_ESCALATE`; nothing hard-coded.
- **Pipeline** `app/pipeline.py`, one transaction, caller commits:
  1. load document and verify the SHA-256 (originals untouched);
  2. classify → `DOCUMENT_CLASSIFIED` audit event;
  3. extract (if not NOT_INVOICE);
  4. `run_rules` (pure) to build the card; verify the card;
  5. if verified: insert card, then `Extraction` (with `decision_card_id`), then `evaluate_extraction` (writes `rule_results` + `RULE_EVALUATED`); audit events for extraction and card;
  6. if rejected: write only the `CARD_REJECTED` event; return 422.
  Rule code in lane B is not modified. `evaluate_extraction` re-runs the same pure rules after the extraction row exists; a test asserts both runs give identical outcomes.
- **Routes** in `app/api/routes.py`:
  - `POST /documents/{id}/process?client_id=` → `ProcessResponse` (doc type, extraction id, decision id, rule results).
  - `GET /documents/{id}/results?client_id=` → fields with confidence and `uncertain`, rule results each with `pack_ref {id, version, status}`, `hedged`, and the plain-language `message`.
  - The 501 stub `GET /documents/{id}/extractions` is replaced by a real route. **Open question: you wrote "lineage stub"; `/passports/{ref}/lineage` needs passports, which don't exist in this slice. I plan to replace `list_extractions` and leave lineage 501 until passports (S3).**
- **Tests** (recorded fixtures in `backend/tests/fixtures/model/`, SYNTHETIC and labelled so; no network in CI):
  - `test_ns21_not_an_invoice_stops_after_classification`
  - `test_ns32_verifier_rejects_unknown_action`, `..._unknown_citation`, `..._number_not_in_rule_result`, `..._banned_phrase`, and "no rows written on reject"
  - `test_card_hash_recomputes` (golden vector, temperature `0`/`0.0`/`0.20`)
  - `test_escalation_only_on_money_gstin_hsn_fields`
  - `test_s1_e2e_november_cement_intra_state`: 14%+14% CGST/SGST on HSN 2523, invoice date November 2025, same-state GSTINs → `TAX_RATE` FAIL (v3 says 9%+9%), `TAX_TYPE` PASS; results hedged UNVERIFIED (NS-26, NS-30).
  - A schema test that every card the agent writes validates against the JSON schema and the Pydantic mirror.
- **`just extract-live <file>`**: one real call through `GeminiClient`, prints fields, confidences and the card to the terminal, writes nothing to the DB, saves the raw output to `backend/tests/fixtures/model/_recorded/` only with `--record`. `set dotenv-load` already loads the root `.env`; I never read or print it.

## Steps (each ends with `just test` green, then a commit `S1(A): ... (NS-xx)`)
0. PR-3a contract PR: items 1 and 4 above, `ExtractedField` change, OpenAPI check. Reviewed before the rest.
1. Port + Decision Card writer, hash, verifier, linter + NS-32 tests.
2. Model client protocol, `RecordedClient`, prompts, classification + NS-21 test.
3. Extraction, per-field confidence, validators, second-pass escalation + tests.
4. Pipeline + routes + audit events + end-to-end November cement test.
5. `just extract-live`, docs, PR-3.

## Out of scope
Exception and resolution agents (S3), passports opening/state (B), 2B matching (S2), Lyzr adapter (S7), Hindi/Kannada via Sarvam, Groq fallback, multi-HSN rate checking, eval datasets (S5). No change to `backend/app/rules/` or `rulepacks/`.

## Risks / open questions
- **Dependency (needs your yes):** the Gemini SDK. Recommendation: `google-genai` in `backend/pyproject.toml` main dependencies. Why: structured output (response schema), image/PDF inputs and retries without writing our own HTTP layer. Risk: Windows Application Control may block a compiled transitive module; I'd check with `uv sync` and `python -m pytest`, and fall back to plain `httpx` against the REST API (httpx is currently dev-only, so it would also need moving to main dependencies) if it is blocked.
- Fixtures start hand-written in the recorded shape (synthetic data only, labelled). Real recordings come from `just extract-live --record` once you have a key and a bill.
- The model ID `gemini-3.8-flash` is taken from `GEMINI_MODEL_EXTRACT`; I can't verify it exists, so the first live call will tell us.
- Confidence from the model is self-reported and uncalibrated; `field_confidence_min` 0.80 is an ASSUMED value (calibration is S5). The UI must not present it as a probability.
- `decision_cards` has no chain column; `prev_hash` lookup goes through `extractions.decision_card_id`. Enough for DOCUMENT cards; passport-level chains will need a contract change (#25).

## Deviations from the approved plan (as built)
- `run_document` returns `DocumentRun(card, extraction, ...)`, not a bare card: the extraction has to cross the port or a Lyzr adapter could not feed the pipeline. The card is still what the verifier checks.
- `GET /documents/{id}/extractions` and `/results` take `client_id`, like the other document routes.
- Gap 2 changed as approved: no flat-HSN rule; lines carry their own HSN. Flat `hsn_code`/`description`/`quantity`/`unit` are filled only for one-line bills.
- No HSN digit-count validator: the digit counts are not in a rule pack yet, and they may not be hard-coded (K1). HSN is escalated on low confidence only.
- `unit_price` is part of the line contract so ARITHMETIC_LINE can run.
