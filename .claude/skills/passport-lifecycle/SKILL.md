---
name: passport-lifecycle
description: Use when working on Compliance Exception Passports, their states and transitions, approvals, the audit log, or the hash chain.
---
# Passport lifecycle

States: OPEN → WAITING_OWNER | WAITING_SUPPLIER → RECHECKING → READY_TO_SIGN → CLOSED.
Closed reasons: RESOLVED (rule passes on new evidence) · OVERRIDDEN (human, reason required) · NOT_AN_ISSUE (human, reason required).

- Only a human sets CLOSED. Agents may move between OPEN, WAITING_* and RECHECKING (L1).
- READY_TO_SIGN needs a PASS on the failing rule from a pack that is VERIFIED or DESIGN_CHOICE.
- New evidence → re-extract → re-run rules → RECHECKING → next state. Count attempts; escalate to accountant after 2 failed attempts (NS-17).
- Every transition writes an `audit_event` in the same DB transaction.
- Audit events are hash-chained per passport: `hash = sha256(prev_hash + canonical_json(event))`. `just verify-audit` recomputes it (K6, NS-29).
- Optimistic locking with a `version` column on passports.
- Passport types: VALUE_MISMATCH, TAX_TYPE, GSTIN_INVALID, MISSING_FIELD, DUPLICATE, MISSING_IN_2B, UNKNOWN_IN_2B, TIMING, SPLIT_MERGE, CREDIT_NOTE_UNMATCHED.
