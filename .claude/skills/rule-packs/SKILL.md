---
name: rule-packs
description: Use when adding, changing, loading or evaluating rule packs in rulepacks/, or anything about rule versions, effective dates, pack status or staleness.
---
# Rule packs (docs/14 §2)

- One YAML file per pack version: `rulepacks/<domain>/<pack>.v<N>.yaml`. Format: see `rulepacks/README.md`.
- Status: `UNVERIFIED` (regulatory, not yet checked by a CA) · `VERIFIED` (CA name + date in `verified_by`) · `DESIGN_CHOICE` (our own setting, e.g. tolerances).
- Pick the version with `registry.resolve(pack_id, on_date, evaluated_on=None)`. Regulatory packs (UNVERIFIED, VERIFIED) resolve by the invoice / tax-period date (valid time). DESIGN_CHOICE packs (our own settings, e.g. tolerances) resolve by the evaluation date and ignore the invoice date. Never back-date a new DESIGN_CHOICE version. Record that plus `learned_at` (system time) on every RuleResult (K2).
- An UNVERIFIED pack may produce results with hedged wording; a passport cannot reach Ready to sign on an UNVERIFIED result alone (NS-30). Humans can still close with a reason.
- Changing a value = new file with `version` + 1 and `supersedes`. Never edit a released version.
- Every pack has golden tests in `backend/tests/rulepacks/`, using the source's own examples where they exist.
- Loader validates every pack against `schemas/rule_pack.schema.json` at startup; invalid pack = startup failure.
