# Day 1 first prompts

Paste these to start each lane. Claude Code: `/model opusplan`, then Shift+Tab into plan mode before pasting.

## B: rules, data, eval (start first, contracts by 11:00)

> Read AGENTS.md, docs/BUILD_PLAN.md (S0, S1), docs/13 and docs/14. Use the gst-rules, rule-packs and passport-lifecycle skills.
> Plan the backend scaffold and contracts, and save the plan to docs/plans/S0-backend-contracts.md using the template:
> 1. uv project in backend/ (FastAPI, SQLModel, Alembic, psycopg, pydantic, pyyaml, ruff, pytest). Check what is installed first and explain each dependency.
> 2. Tables: clients, users (role staff/owner/accountant), documents (sha256, immutable), extractions (versioned), rule_results (pack id, version, valid date, learned_at), passports (type, state, version), audit_events (prev_hash, hash), approvals, gstr2b_records (ims_action, snapshot as_of, hash).
> 3. schemas/rule_pack.schema.json and the pack loader with startup validation.
> 4. Pydantic API models for upload, extraction, rule result, passport, decision card.
> 5. First rules: GSTIN format + check, arithmetic per line + total, tax type, duplicate, missing field, with NS-10 and NS-13 tests.
> Then run the plan-checker subagent on it. Don't write code until I approve.

## A: agents and runtime

> Read AGENTS.md, docs/BUILD_PLAN.md (S1–S3), docs/14 §5–8 and schemas/decision_card.schema.json. Use the decision-card skill.
> Plan docs/plans/S1-runtime-extraction.md:
> 1. AgentRuntime port with run_document / run_exception / run_resolution, each returning a Decision Card; LocalRuntime implementation.
> 2. Document agent: classify (invoice / credit note / bill of supply / not invoice), extract fields with per-field confidence using Gemini structured output; second pass only for money fields and GSTIN when confidence is low or a validator fails.
> 3. Verifier (schema, allowed action, citation IDs exist, numbers recompute, linter).
> 4. Prompt files versioned in backend/app/agents/prompts/.
> 5. Tests with recorded model outputs (no live calls in CI) for NS-21 and NS-32.
> Wait for B's contracts PR before implementing anything that touches the DB.

## C: frontend (Antigravity)

> Read AGENTS.md (add it to workspace rules), docs/BUILD_PLAN.md and docs/12 §7 (demo script).
> In web/: Next.js App Router, TypeScript strict, Tailwind, shadcn/ui, next-intl for en / hi / kn with Noto Sans Devanagari and Kannada.
> Screens for Day 1, against a mock API: upload (camera-first on mobile, batch on desktop), bill list with status chips, passport list.
> Types come from `just types` (openapi-typescript) once B's API is up; until then use a hand-written mock matching docs/14 §7.
> Every screen shows the "Synthetic data · simulated filing · not advice" badge.
> Deploy web/ to Vercel and wire CI from .github/workflows/ci.yml by noon.
