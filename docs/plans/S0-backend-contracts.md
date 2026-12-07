# S0-backend-contracts plan

Lane: B · Issue: #2 (S0/B), with S1/B issues #3 and #4 · Author: B · Date: 2026-12-06 · Status: approved by owner 2026-12-06

## Goal
By 11:00 Day 1, A and C can build against merged contracts (DB schema, pack format, Decision Card schema, API models), and the S0 exit holds on the backend: upload → original stored with SHA-256 → shown (RQ-01). The first five rules for S1 (NS-10, NS-13) follow in PR-2.

## Decisions already made (owner, 2026-12-06)
1. Audit events are written from S1 onward (upload, extraction, rule evaluation); `chain_id` is defined now. S4 only adds `just verify-audit` and the NS-29 tamper test.
2. Lane B owns `backend/app/db/`, `backend/app/api/` and `backend/app/main.py`. After S0, changes there go in PRs labelled `contract`.
3. Originals live in Postgres `bytea` behind a `StorageAdapter` interface. Max upload 5 MB. A test proves a stored file's hash never changes.
4. CI is fixed in PR-1a. No `hashFiles()` in a job-level `if`; both jobs always run and skip steps when `backend/pyproject.toml` or `web/package.json` is missing. The backend job gets a Postgres service container so the immutability trigger is tested.
5. `.claude/settings.json` deny rule narrowed so `.env.example` is readable (diff shown before saving).
6. GSTINs: synthetic only in the repo (see Risk 7).
7. No branch protection (GitHub Free, private repo). Issues created: 23.
8. Revised 2026-12-06 (owner, after fresh review): `released_at` is REQUIRED in every pack (date the version was released into the repo; system time) and `learned_at` = `released_at` (00:00 UTC). No fallback to `source.fetched_at` or `effective_from`. The `uv add` calls for exactly the dependencies in the Step 1 table need no further approval; anything else is asked first.
9. `data/private/` is gitignored. GSTIN check-digit verification uses only GSTINs the owner supplies from the team's own purchase bills in `data/private/gstins.txt`; nothing found online. A `just check-gstin-algo` recipe is added in PR-2.

## Scenarios and requirements covered
- S0 exit: RQ-01 (SHA-256, batch of 25, 5 MB cap, originals unchanged), RQ-03 (lineage columns, API model and a lineage test).
- S1, lane B part: NS-10, NS-13, RQ-06, K1, K2 (pack id + version + valid date + `learned_at` on every rule result), NS-30 (marked hedged; blocking Ready to sign is S4's state machine and must be named there), RQ-04 (UNCERTAIN flag in the extraction model and ARITHMETIC), K5 (table, model-to-schema test; the verifier call and card writer are lane A).
- Handed to lane A, not covered here: NS-21 and RQ-05 (document classification; B stores `doc_type`), the extraction Decision Card writer, perceptual-hash dedupe NS-09.
- Storage only here, logic later: K6 hash columns (hashing is written at S1 per decision 1, verification in S4), RQ-07 `ims_action`, RQ-09 enums, RQ-11 roles and approvals.
- Not covered: NS-12 approval attempt in the audit log (S3).

## Contracts touched
Yes. Contract surface goes first in PR-1a, reviewed by A and C:
- `schemas/rule_pack.schema.json` (new), including required `released_at` (system time; `learned_at` = `released_at`, see Risk 3).
- `schemas/decision_card.schema.json`: no edit. docs/14 §7 says `score`, the schema says `rank`; the schema wins. The docs/14 §7 example is corrected (`score` → `rank`) in PR-1a (owner approved).
- `backend/app/api/models/` (Pydantic API models), `backend/app/db/` (tables and first migration).

## PR split
- **PR-1a, contract PR (label `contract`):** uv scaffold, DB models and migration, API models, `rule_pack.schema.json`, `StorageAdapter` interface, `GET /health`, CI fix with the Postgres service, `settings.json` change. No behaviour beyond health.
- **PR-1b:** pack loader, starter packs, the S0 document endpoints, audit-event writer.
- **PR-2:** the five rules, the rule-result service, and tests.

PR-1a is the Day 1 11:00 target. 1b and 2 follow the same day.

## Steps

### 1. uv project in `backend/` (PR-1a)
`uv init --directory backend --app`, pin Python 3.13 (`.python-version`, `requires-python = ">=3.13"`). Each `uv add` needs your OK one by one.

| Dependency | Purpose | In your prompt? |
| --- | --- | --- |
| `fastapi[standard]` | API plus `fastapi dev` for `just dev` (pulls in uvicorn) | yes |
| `sqlmodel` | tables and sessions | yes |
| `alembic` | migrations | yes |
| `psycopg[binary]` | Postgres driver | yes |
| `pydantic` | API models (via FastAPI) | yes |
| `pyyaml` | read rule packs | yes |
| `jsonschema` | validate packs and cards against their schemas | **addition** |
| `python-multipart` | FastAPI file upload | **addition** |
| dev: `ruff`, `pytest` | `just lint`, `just test` | yes |
| dev: `httpx` | FastAPI `TestClient` | **addition** |

Skipped: `pydantic-settings`; config is plain `os.environ` reads of the names in `.env.example` (readable once decision 5 lands).
Test: `test_s0_health_returns_200`.

### 2. Tables and first migration (PR-1a)
Files: `backend/app/db/models.py`, `backend/alembic/versions/0001_initial.py`. Money is `Numeric(18,2)` read as `Decimal`, never float. Enums are strings.

| Table | Key columns and rules |
| --- | --- |
| `clients` | id, name, gstin, state_code, default supplier filing frequency |
| `users` | id, client_id, name, email, `role` ∈ STAFF / OWNER / ACCOUNTANT (all enum values are UPPER_SNAKE, defined once in `app/db/enums.py`; the models and the migration generate their CHECKs from it) |
| `documents` | id, client_id, `sha256`, mime, size (≤ 5 MB), original_filename, `storage_backend` (POSTGRES), `storage_key`, `content` bytea (nullable; CHECK `storage_backend <> 'POSTGRES' OR content IS NOT NULL`), channel, uploaded_by, uploaded_at. Immutable: no update or delete path, plus Postgres triggers raising on `UPDATE`/`DELETE`/`TRUNCATE`. Unique (client_id, sha256). |
| `document_fingerprints` | id, document_id, `kind` (PERCEPTUAL_HASH, NS-09), `value`, computed_at. Append-only (trigger); unique (document_id, kind). Replaces the old nullable `documents.perceptual_hash`, which could never be filled on an immutable table. |
| `passport_documents` | passport_id, document_id, role ∈ ORIGINAL / CORRECTION / CREDIT_NOTE / SUPPLIER_REPLY. Corrections are new documents linked here (non-negotiable 3, RQ-03). |
| `extractions` | id, document_id, `version`, doc_type, `fields` JSON (value, confidence, UNCERTAIN per field), model_name, prompt_version, decision_card_id. Append-only; unique (document_id, version). |
| `rule_results` | id, extraction_id, passport_id (nullable), rule_id, status PASS / FAIL / UNCERTAIN, expected, actual (text, Decimal-safe), evidence_refs JSON, `pack_id`, `pack_version`, `pack_status`, `valid_date`, `learned_at` (= pack `released_at`), evaluated_at |
| `passports` | id, `ref` (display `LG-0017`, from Postgres sequence `passport_ref_seq` via `lg_next_passport_ref()`), client_id, type (10 types), state, closed_reason, `version` (optimistic lock), attempt_count, opened_at, closed_by, closed_at. CHECK: `CLOSED` needs closed_reason, closed_by and closed_at (non-negotiable 2). |
| `decision_cards` | decision_id, passport_id (integer id, nullable; the card JSON uses the same integer), agent, card JSON, verifier_ok, created_at. Append-only (trigger). |
| `audit_events` | id, **`chain_id`**, seq, `client_id`, event_type, `actor_type` (USER / AGENT / SYSTEM), `actor_id`, payload JSON, `prev_hash` ("" at seq 1), `hash`, created_at. Unique (chain_id, seq). Append-only (trigger). |
| `approvals` | id, passport_id, decision_id, action_type, requested_by, approved_by, approved_at, status, reason (role gate is S3). CHECK: `APPROVED` needs approved_by and approved_at. |
| `gstr2b_snapshots` | id, client_id, `as_of`, `sha256`, source_filename, imported_at |
| `gstr2b_records` | id, snapshot_id, supplier_gstin, invoice_no, invoice_no_normalised, invoice_date, taxable, igst, cgst, sgst, `ims_action` ∈ NONE / ACCEPT / REJECT / PENDING, filing_period |

**`chain_id` rule (defined now):** `chain_id` is the passport id (`LG-0017`) once a passport exists. Before that, events use `doc:<document_id>`. When a passport is opened from a document, its first event records `links_chain: doc:<document_id>` with that chain's last hash, so lineage connects without rewriting history. **Pinned encoding (`app/audit/chain.py`, golden-vector tests):** hashed fields are exactly `chain_id, seq, client_id, event_type, actor_type, actor_id, payload, created_at`. `canonical_json` = sorted keys, separators `(",", ":")`, `ensure_ascii=False`, UTF-8; Decimal as a plain string, datetime as UTC ISO 8601 with microseconds and `Z`, date as `YYYY-MM-DD`; floats and naive datetimes are rejected. `hash = sha256_hex(prev_hash_or_"" + canonical_json(event))`, `prev_hash = ""` at seq 1. The `LINKS_CHAIN` event (payload `links_chain: doc:<id>`, last hash and seq of that chain) is implemented by `link_passport_chain`.

Tests:
- `test_rq03_migration_creates_all_tables` (upgrade on an empty DB, plus a model-vs-migration drift check).
- `test_rq01_document_row_is_immutable` (repository layer, on SQLite).
- `test_rq01_document_trigger_blocks_update_and_delete` (**Postgres service in CI**).
- `test_rq01_unique_client_sha256`.
- `test_rq03_extractions_are_append_only`.
- `test_rq09_passport_enums_and_version_lock` (stale `version` update is rejected).
- `test_rq07_ims_action_enum`.
- `test_rq11_user_role_enum`.
- `test_k6_audit_unique_chain_seq`.

### 3. CI fix and Postgres service (PR-1a)
`.github/workflows/ci.yml` is lane C's folder; this change is in PR-1a by owner decision 4, and C reviews it.
- Remove job-level `if: hashFiles(...)`. Both jobs always run. A first step sets an output `present` (`test -f backend/pyproject.toml`), and every later step has `if: steps.detect.outputs.present == 'true'`. Job names stay `backend` and `web`.
- Backend job: `services: postgres` (image tag pinned, health check), `DATABASE_URL` set for the job, `uv python` from `.python-version`.
- Web job: Node version taken from `web/` once it exists; until then the step is skipped. The Node 22 vs 26 choice stays open for C.
Test: the PR's own CI run; a deliberate failing test on a throwaway branch proves the job fails when it should.

### 4. Rule-pack schema, loader, starter packs
Schema in PR-1a; loader and packs in PR-1b. Files: `schemas/rule_pack.schema.json`, `backend/app/rules/packs.py`, `rulepacks/gst/*.yaml`.
- Schema per `rulepacks/README.md` plus `released_at`. `status = VERIFIED` requires `verified_by`.
- Loader runs in the FastAPI lifespan and raises on any failure. Checks beyond the schema: file name matches `pack` + `version`; `supersedes` chain is gap-free; no overlapping effective ranges; listed golden-test files exist; golden tests are executed through a small runner.
- `resolve(pack_id, on_date)` returns the version in force on the valid date (K2). `learned_at` = `released_at` (required, no fallback).
- **Existing packs the loader must load:** `gst.tolerances` v1 (holds the ₹1 line and total tolerances `line_amount_inr` and `invoice_total_inr`, and `match_date_window_days`, `max_correction_attempts`) and `gst.banned_phrases` v1 (for the S3 linter).
- **New packs (UNVERIFIED):** `gst.state_codes`, `gst.gstin_format`, `gst.tax_rates_demo`, `gst.timing_windows`, `gst.invoice_required_fields` (citation to be confirmed at the source). Values are copied from the official source at implementation time with `url`, `citation`, `fetched_at` and `sha256`, never from memory; anything I can't retrieve stays a labelled stub and is listed in the PR.
- **`gst.tolerances` v2 (DESIGN_CHOICE):** adds `field_confidence_min`; v1 is never edited.
- Golden tests live in `backend/tests/rulepacks/`.

Tests:
- `test_k1_invalid_pack_fails_startup` (one case each: bad status, VERIFIED without verified_by, missing field, supersedes gap, overlap, file name mismatch, missing golden file).
- `test_k1_loader_runs_in_app_lifespan` (a bad pack stops app startup).
- `test_k1_existing_starter_packs_load`.
- `test_k1_changing_a_value_needs_no_code`.
- `test_k2_resolve_picks_version_by_valid_date`.
- `test_k2_learned_at_equals_released_at`.
- `test_k1_golden_tests_are_executed`.
- `test_k1_no_regulatory_constants_in_rule_code` (AST scan of `backend/app/rules/` with a small allowlist limited to 0, 1, empty string and rule-ID constants; string literals that equal a value from any loaded pack fail the test, which closes the leak path).

### 5. Pydantic API models and S0 endpoints
Models in PR-1a, endpoints in PR-1b. Files: `backend/app/api/models/*.py`, `backend/app/main.py`.
- Models: `UploadResponse` (document id, sha256, `duplicate_of`), `DocumentOut`, `ExtractionOut` (per-field value, confidence, UNCERTAIN), `RuleResultOut` (rule_id, status, expected, actual, `pack_ref{id, version, status}`, valid_date, learned_at, hedged flag when the pack is UNVERIFIED), `PassportOut`, `LineageOut`, `ApprovalOut`, `DecisionCardOut`.
- Money is `Decimal`, serialised as a string.
- `StorageAdapter` interface (`put` returns a key stored in `documents.storage_key`; `get(key)`; `sha256(key)`) with a `PostgresByteaStorage` implementation (key = SHA-256). Upload rejects files over 5 MB with 413.
- Endpoints: `POST /documents` (multi-file), `GET /documents`, `GET /documents/{id}`, `GET /documents/{id}/file`. Everything else is model-only so C can run `just types`.
- Every upload writes an `audit_events` row (`document.uploaded`) in the same transaction as the document row.

Tests:
- `test_rq01_upload_stores_sha256_and_original_unchanged` (re-read bytes later; hash still equals the stored one).
- `test_rq01_batch_of_25_files_each_hashed`.
- `test_rq01_file_over_5mb_rejected`.
- `test_rq01_reupload_links_to_existing_document`.
- `test_rq01_get_endpoints_return_document_and_file`.
- `test_k6_upload_writes_audit_event_same_transaction` (a forced failure leaves neither).
- `test_k5_decision_card_model_matches_schema` (both directions).
- `test_rq03_lineage_returns_document_extraction_rule_result_chain`.
- `test_money_serialised_as_string`.
- `test_s0_openapi_json_lists_document_routes` (what `just types` consumes).

### 6. First rules (PR-2, after PR-1b)
Files: `backend/app/rules/{gstin,arithmetic,tax_type,duplicate,missing_field}.py`, plus a rule-result service that writes `rule_results` and an audit event (`rule.evaluated`) per run. Pure functions `(inputs, packs) -> RuleResult(rule_id, status, expected, actual, evidence_refs, pack_refs)`; `Decimal` throughout; values from packs only.

| Rule | Behaviour | Tests |
| --- | --- | --- |
| GSTIN_FORMAT / GSTIN_CHECKSUM | Structure from `gst.gstin_format`; check character from the pack's declared algorithm. Result carries pack status so wording is hedged while UNVERIFIED. | `test_ns10_gstin_checksum_fails`, `test_ns10_gstin_checksum_passes` |
| ARITHMETIC (line, total) | Tolerance from `gst.tolerances`; fields below `field_confidence_min` return UNCERTAIN and are listed in `evidence_refs`. | `test_ns13_arithmetic_fails_when_digit_misread`, `test_ns13_low_confidence_field_is_flagged`, `test_rq06_arithmetic_passes_within_tolerance` |
| TAX_TYPE | State codes from pack: same → CGST+SGST, different → IGST. No rates needed: PASS or FAIL (UNCERTAIN only for missing inputs). | `test_rq06_tax_type_fails_igst_on_intrastate`, `test_rq06_tax_type_passes` |
| TAX_RATE | Charged head vs taxable value × rate in `gst.tax_rates_demo` for HSN and date; UNCERTAIN "CGST/SGST rate not confirmed" when the pack has none. | `test_rq06_tax_rate_uncertain_when_cgst_sgst_rate_not_confirmed` |
| DUPLICATE | Same supplier GSTIN + normalised invoice no. + date within the client. | `test_rq06_duplicate_fails`, `test_rq06_duplicate_passes` |
| MISSING_FIELD | Required fields per doc type from `gst.invoice_required_fields`. | `test_rq06_missing_field_fails`, `test_rq06_missing_field_passes` |

Also:
- `test_k2_rule_result_stores_pack_id_version_valid_date_learned_at`.
- `test_ns30_unverified_pack_result_is_marked_hedged`.
- `test_rq06_rule_service_writes_results_and_audit_event`.
- `test_nn6_rule_and_api_output_has_no_itc_eligibility_wording` (every rule message and `RuleResultOut` text is run through the `gst.banned_phrases` list; wording is "potential reconciliation issue").
S4 must state that READY_TO_SIGN is blocked on UNVERIFIED-only results (NS-30).

### 7. Settings change (PR-1a)
`.claude/settings.json` deny list narrowed (approved): deny Read for `./.env`, `./.env.local`, `./.env.*.local`, `./.env.production`, `./.env.development`, `./.env.staging`, `./.env.test`, so `.env.example` is readable. Saved in PR-1a.

### 8. Handover
After PR-1a merges, tell A (card and model imports) and C (`/openapi.json`, `just types`). Re-run `plan-checker` on this revision before code.

## Out of scope
Matching, IMS logic, timing rule (S2). State machine, approval gate, autonomy levels, linter (S3). `just verify-audit` and the NS-29 tamper test (S4). Agents, prompts, runtime, extraction, classification (lane A). Frontend and deploys (lane C). Eval harness (S5). D2 hold-out set (must not be written by B).
## Risks / open questions
1. **Node version.** CI pins Node 22, local is 26. C decides when `web/` exists.
2. **5 MB cap with bytea.** Fine for synthetic bills. Postgres free-tier size limits apply; revisit if D4 uploads are large.
3. **`learned_at`.** Uses required `released_at`; no fallback (revised after review).
4. **Chain linking.** The `doc:<id>` → passport link event (above) needs A's agreement, because document-agent cards have `passport_id = null`.
5. **Test databases.** Unit tests on SQLite, trigger and migration tests on the CI Postgres service. Locally those need `DATABASE_URL` pointing at a dev Postgres; I won't assume one.
6. **Time.** PR-1a is large but contract-only; 1b and 2 are same-day stretch. If 11:00 slips, pack loader and endpoints move later and A and C still get the models.
7. **GSTIN check-digit verification.** All GSTINs in the repo (tests, packs, data) are synthetic. Later the owner puts about 20 GSTINs from the team's own purchase bills in gitignored `data/private/gstins.txt`; `just check-gstin-algo` (added in PR-2) checks the algorithm against them locally. No GSTINs found online, none committed; the pack records only the count checked and the date, and stays UNVERIFIED until a CA confirms.
8. **No-constants test** may still need allowlist tuning.
9. **Neon/Supabase.** Dev and demo DBs need your accounts and a `DATABASE_URL`.
10. **Branch protection.** None on a private Free repo, so review and CI-green are by convention. Consider turning it on if the repo goes public or the plan changes.
