---
name: decision-card
description: Use when building or changing any agent, the AgentRuntime port, the verifier, autonomy levels, prompts, or the "Why?" explanation of an agent step.
---
# Decision Cards and autonomy (docs/14 §6–7)

- `AgentRuntime` has three methods: `run_document`, `run_exception`, `run_resolution`. Each returns a Decision Card matching `schemas/decision_card.schema.json`. Nothing else.
- The local runtime is the default and the one tests run against. The Lyzr adapter must produce cards with the same actions on the D1 sample (RQ-17).
- Verifier, in order: schema valid → action in allowed set for the passport state → every cited evidence/rule ID exists → every number in claims recomputes from rule results → linter passes (banned phrases from the `gst.banned_phrases` pack). Any failure: reject, no state change, log (NS-32).
- Autonomy: L0 read/analyse and L1 internal reversible writes run directly. L2 (supplier message, override, sign-off, simulated filing) is enforced in the tool layer: without an approval record the tool raises. L3 does not exist as a tool.
- Explanations shown to users are generated from the card, never from free-text model reasoning.
- Hypothesis scores are shown as a ranking, not as percentages, until calibrated.
- Pin model name and prompt ID on every card. Store raw model output for replay-from-record.

## Card contract and audit payloads (pinned in S0, owner-approved)
- Enum values are UPPER_SNAKE (`agent`, `confidence`, `proposed_action.type`); source of truth is `backend/app/db/enums.py`.
- `passport_id` is the integer `passports.id` (null before a passport exists) and `approval.by` is the integer `users.id`. Extra properties are forbidden in the model and the schema; a stored card must round-trip exactly. `decision_cards` is append-only: record approvals in `approvals`, never by editing a card.
- Audit event payloads go through `app.audit.chain.canonical_json`: **floats and naive datetimes are rejected**. Send money, confidences and scores as `Decimal` or `str`, and timezone-aware datetimes. Write events with `append_event` / `link_passport_chain`, which store the payload already normalised so the row re-hashes exactly.
- Card hash: `card.hash = sha256_hex(prev_hash_or_"" + chain.canonical_json(card without "hash"))`, same rules as the audit chain (see docs/14 §7). `model.temperature` is the only float on a card: hash it as a normalised plain decimal string (`0.0` → `"0"`, `0.20` → `"0.2"`) because `canonical_json` rejects floats. `ts` and `approval.at` hash as UTC `...Z` strings.

## As built in S1 (PR-3)
- Port: `app/runtime/port.py`. `run_document(DocumentRequest) -> DocumentRun(card, extraction, raw_outputs, classification)`: the card is the audit record, the extraction is the agent's structured result. `run_exception` / `run_resolution` return a bare card (S3). A Lyzr adapter must return the same `DocumentRun`.
- Cite IDs are natural keys so a card can be verified before any row exists: `doc:<document_id>`, `field:<name>`, `rule:<RULE_ID>`. A number in a claim must appear in a cited rule result or field value (compared by value).
- Verifier: `app/agents/verifier.py`, stops at the first failing check, later flags stay False. `app/pipeline.py` re-verifies against freshly recomputed rule outcomes and the hash chain, and never trusts the runtime's own flags. Rejected: rollback, only a `CARD_REJECTED` audit event. `/process` runs this in the background (`app/processing.py`): `PROCESSING_STARTED` is committed first, and any other failure leaves only `PROCESSING_FAILED`.
- Card chain per document: `prev_hash` is the `card_hash` of the last `DECISION_CARD_WRITTEN` event on `doc:<id>`.
- Raw model output is stored content-addressed (`sha256:<hash>`) inside the audit payloads; `model.raw_output_ref` points at it.
- Second pass: only money, GSTIN and HSN fields (`app/agents/fields.py:ESCALATE_FIELDS`); policy is documented at the top of `app/agents/document.py`.
- Prompts: `app/agents/prompts/p-classify-01`, `p-extract-01`, `p-extract-escalate-01`. Change a prompt = new ID.
- Tests use recorded fixtures (`backend/tests/fixtures/model/`, SYNTHETIC); `just extract-live <file> [--record]` is the only live call.
