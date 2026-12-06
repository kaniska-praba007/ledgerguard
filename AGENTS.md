# AGENTS.md: rules for every AI coding tool on this repo

Claude Code reads this through `CLAUDE.md`. Antigravity: add this file to the workspace rules.

## Product in one line
LedgerGuard turns small businesses' bills into accountant-ready records and follows every GST discrepancy, as a Compliance Exception Passport, through to human sign-off. It prepares and flags; it never files.

## Non-negotiables
1. Rules decide pass/fail; LLMs never do. All money math is `Decimal` in `backend/app/rules/`.
2. Human approval (recorded user + time) before any external or books-affecting action (autonomy L2). L3 (filing, ITC-eligibility conclusions, changing an original amount) is impossible by design.
3. Originals are immutable and stored with SHA-256. Corrections are new evidence linked to the same passport.
4. Synthetic data only; mocks and simulations are labelled in the UI.
5. No invented statistics. Any number in UI copy or docs has a source or is labelled ASSUMED.
6. Never state ITC eligibility. Say "potential reconciliation issue".
7. Orchestration-agnostic: agents run behind `AgentRuntime` (local default, Lyzr adapter).
8. Channels behind a port: web first, Telegram second, WhatsApp simulator third.
9. Regulation is data: thresholds, rates, tolerances, state codes, timing windows and banned phrases live in `rulepacks/` with version, effective dates, source and status. Never hard-code them.
10. Every agent step outputs a Decision Card (`schemas/decision_card.schema.json`) that the verifier checks before anything changes.
11. Uncertain GST rules are marked UNVERIFIED with the official source that would settle them.

## Environment (GOTHAM policy)
- Windows 11, PowerShell 7. Global tools: Python 3.13, uv, Node 26, Git, gh, just, Bruno, AWS CLI.
- Python: `uv` only, project-local `.venv` in `backend/`. Never `pip install` globally.
- Node: use the package manager matching the lockfile in `web/`.
- Use `just` recipes for recurring commands.
- Before adding a dependency: check `pyproject.toml` / `package.json`, explain the purpose, then add it.
- Never assume API keys or cloud access; read `.env.example`. Never read or print `.env`.
- Windows Application Control can block compiled modules (`.pyd`) and `.exe` launchers in `.venv`. Prefer `python -m <tool>` over the launcher, and for a blocked compiled module prefer an earlier stable version with a pure-Python fallback (e.g. `sqlalchemy>=2.0,<2.1`), with a comment in `pyproject.toml`. Ask before deleting files or changing policy; if a required package is blocked with no fallback, stop and report.

## Stack
FastAPI + SQLModel + Alembic + Postgres (Neon/Supabase) · Next.js + TypeScript strict + Tailwind + shadcn/ui · Gemini (extraction, drafts) · Sarvam (Hindi/Kannada text, TTS, STT) · Lyzr (adapter) · Groq (fallback).

## Lanes and folder ownership
- A: `backend/app/agents/`, `backend/app/runtime/`, `backend/app/channels/`
- B: `backend/app/rules/`, `backend/app/passports/`, `backend/app/audit/`, `rulepacks/`, `data/`, `eval/`, `schemas/`
- C: `web/`, `.github/`, deploy config
Stay in your lane's folders unless the issue says otherwise. Contract changes (`schemas/`, API models) go in their own PR, reviewed by the other two.

## Conventions
- IDs: scenarios `NS-xx`, requirements `RQ-xx` / `K#`, slices `S#`. Name them in tests, commits and PRs.
- Tests: `pytest` with names like `test_ns10_gstin_checksum_fails`.
- Commit messages: `S2(B): tiered matcher normalised tier (NS-03)`.
- Plans: `docs/plans/<slice>-<topic>.md` from `_TEMPLATE.md`, written before code for anything non-trivial.
- Agent prompts are versioned files in `backend/app/agents/prompts/` with IDs like `p-resolution-03`.
