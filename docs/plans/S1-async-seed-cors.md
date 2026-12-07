# S1-async-seed-cors plan

Lane: A / B · Issue: #3 · Author: kaniskapraba-007 · Date: 2026-12-07

## Goal
Make the S1 backend deployable: a seeded demo client, `/process` that does not outlive a proxy
timeout, and CORS from the environment.

## Scenarios and requirements covered
RQ-01, K6, NS-32

## Contracts touched
`ProcessResponse` (now 202 with `document_id`, `status`) and `ResultsOut` (adds `status`, `error`;
`decision_id` and `processed_at` stay nullable). Two new audit event types: `PROCESSING_STARTED`,
`PROCESSING_FAILED`. The owner asked for one PR, so these are not split out.

## Steps
1. `app/scripts/seed.py`, `just seed [ENV_VAR_NAME]`: one client, three users; test runs it twice.
2. `app/processing.py`: state is the latest of PROCESSING_STARTED / DECISION_CARD_WRITTEN /
   CARD_REJECTED / PROCESSING_FAILED on `doc:<id>`, so no migration. A row lock on the document
   serialises starts (409). The background task uses its own session; the pipeline's single
   transaction is unchanged. Tests: 202, 409, failure recorded, nothing half-written, race on
   Postgres.
3. CORS middleware from `CORS_ALLOWED_ORIGINS`; preflight test.

## Out of scope
A job queue or retries; `web/` changes (PR #39).

## Risks / open questions
- A restart mid-run would leave PROCESSING for ever: after `PROCESSING_TIMEOUT_SECONDS`
  (default 600) it reads as FAILED and may be re-processed. A late result from the old run is
  discarded.
