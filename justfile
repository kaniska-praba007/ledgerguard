# LedgerGuard recipes. Windows uses PowerShell 7; CI uses its own steps.
set windows-shell := ["pwsh", "-NoLogo", "-NoProfile", "-Command"]
set dotenv-load := true

# PowerShell's execution policy blocks npm.ps1 / npx.ps1; use the .cmd shims on Windows only.
npm := if os_family() == "windows" { "npm.cmd" } else { "npm" }
npx := if os_family() == "windows" { "npx.cmd" } else { "npx" }

default:
    @just --list

# First-time setup after backend/ and web/ are scaffolded
setup:
    uv sync --directory backend
    cd web; {{npm}} install

# Run API and web together (two terminals are fine too)
dev:
    uv run --directory backend python -m fastapi dev app/main.py

web:
    cd web; {{npm}} run dev

test:
    uv run --directory backend python -m pytest -q

lint:
    uv run --directory backend python -m ruff check .
    if (Test-Path web/package.json) { cd web; {{npm}} run lint }

# Safe to call before scaffolding exists (used by the Claude Code hook)
fmt:
    if (Test-Path backend/pyproject.toml) { uv run --directory backend python -m ruff format . --quiet }

# Regenerate TypeScript types from the running API's OpenAPI schema
types:
    cd web; {{npx}} openapi-typescript http://localhost:8000/openapi.json -o src/lib/api-types.ts

# Demo client and users (synthetic, idempotent; marks it a sample so the demo header works). Arg: env var name holding the branch url
seed var="DATABASE_URL":
    uv run --directory backend python -m app.scripts.seed {{var}}

# Upload d1-001, d1-004 and d1-012 (synthetic) to a deployed API. Add --process to also run them.
demo-upload url client="1" *flags:
    uv run --directory backend python -m app.scripts.demo_upload {{url}} --client-id {{client}} {{flags}}

# Upload the Hosur story (hosur-001, hosur-004, hosur-013 = bill 0457; synthetic). Add --process to run them.
demo-upload-hosur url client="1" *flags:
    uv run --directory backend python -m app.scripts.demo_upload {{url}} --client-id {{client}} --set hosur {{flags}}

# Run the demo story against a deployed API: reset, 9 Dec, approval, 14 Dec, learning, "Why?",
# audit, GSTIN (test mode) and a simulated Telegram update. Sample data only. It RESETS the demo.
smoke-live url:
    uv run --directory backend python -m app.scripts.smoke_live {{url}}

# Record the fingerprint of any NEW rule pack file (released ones are never edited)
pack-manifest:
    uv run --directory backend python -m app.rules.manifest

# Fresh copy of the sample business in the DEMO database (.env.demo). Safe to run again.
# DATABASE_URL loaded from .env is cleared first: it would win over --env-file.
# Arg: path to the env file, relative to backend/ or absolute (a worktree has no .env.demo).
demo-load env="../.env.demo":
    Remove-Item Env:DATABASE_URL -ErrorAction SilentlyContinue; uv run --directory backend --env-file "{{env}}" python -m app.scripts.demo_load

# The same, into the dev database (DATABASE_URL from .env)
demo-load-dev:
    uv run --directory backend python -m app.scripts.demo_load

# The sample business's files (synthetic) -> data/synthetic/sms-2026-11
gen-sample:
    uv run --directory backend python -m app.scripts.gen_sample

# Eval (S9): set = D1 | D1-HOSUR | D2-AGENT; mode = gt (rules on ground truth, no model) |
# live (real model calls, keys from .env, inside the cost cap) | recorded (add --from RUN_ID).
# Writes eval/runs/<run_id>/results.md; cite that run id on any slide.
eval set="D2-AGENT" mode="gt" *flags:
    uv run --directory backend python -m eval.run --set {{set}} --mode {{mode}} {{flags}}

# Recompute every audit chain and name the first broken link (read-only). Arg: env var name
verify-audit var="DATABASE_URL":
    uv run --directory backend python -m app.audit.verify {{var}}

# DEMO: edit one audit event so that verify-audit catches it. Refuses anything but a SQLite file.
# Steps: docs/runbook.md
audit-tamper *where:
    uv run --directory backend python -m app.scripts.audit_tamper {{where}}

# Test the GSTIN check algorithm against GSTINs in data/private/gstins.txt (prints counts only)
check-gstin-algo:
    uv run --directory backend python -m app.tools.check_gstin_algo

migrate msg:
    uv run --directory backend python -m alembic revision --autogenerate -m "{{msg}}"
    uv run --directory backend python -m alembic upgrade head

# Connectivity check against a branch; prints server facts, never the URL. Arg: env var name
db-check var="DATABASE_URL":
    uv run --directory backend python -m app.scripts.db_check {{var}}

# Apply migrations to one branch. Arg: name of the env var holding that branch's DIRECT url
db-upgrade var="DATABASE_URL":
    $env:DATABASE_URL = (Get-Item Env:{{var}}).Value; uv run --directory backend python -m alembic upgrade head

# Show migration state and the triggers on documents (read-only)
db-schema var="DATABASE_URL":
    uv run --directory backend python -m app.scripts.db_schema_check {{var}}

# Run the test suite with DATABASE_URL forced to the test branch (dev is never touched)
test-db:
    $env:DATABASE_URL = $env:TEST_DATABASE_URL; uv run --directory backend python -m pytest -v -rs

# One manual, REAL Gemini call on one file (keys come from the root .env via dotenv-load; nothing
# is written to the database). Add --record to save the raw answers as a test fixture.
extract-live file *flags:
    uv run --directory backend python -m app.scripts.extract_live (Resolve-Path "{{file}}").Path {{flags}}

# REAL model calls (Gemini, then Groq) for one supplier draft and one reply reading, on synthetic
# data; both must pass the guardrails. Needs keys and model names in .env. Not run in CI.
agents-live:
    $env:AGENT_LIVE_TEST = "1"; uv run --directory backend python -m pytest -v -rs -s tests/test_live_agents.py

# One REAL call to the GSTIN provider set in .env (GSTIN_PROVIDER=sandbox or live), for
# GSTIN_SMOKE_GSTIN. Prints the source and outcome only. A live call may cost provider credit and
# is not counted against the app's daily cap. Not run in CI.
gstin-live:
    $env:GSTIN_LIVE_TEST = "1"; uv run --directory backend python -m pytest -v -rs -s tests/test_live_gstin.py

# Rebuild the list of synthetic GSTINs that are never sent to the live provider
gstin-synthetic-list:
    uv run --directory backend python -m app.gstin_verify.synthetic

# Trim the downloaded HSN and pincode files into data/reference/ (originals stay out of git).
# Example: just build-reference C:/dev/datasets 2026-12-11
build-reference folder downloaded version="1":
    uv run --directory backend python -m app.scripts.build_reference "{{folder}}" --downloaded {{downloaded}} --version {{version}}

# What providers, models and LLM credentials the Lyzr account can use (read-only; LYZR_API_KEY)
lyzr-models:
    uv run --directory backend python -m app.scripts.lyzr_models

# Make the Lyzr agents match our registry and prompts (writes to your Lyzr account; never
# deletes). `just lyzr-sync --check` changes nothing and fails on drift.
lyzr-sync *flags:
    uv run --directory backend python -m app.scripts.lyzr_sync {{flags}}

# Run the sample month on Local, Lyzr (recorded stand-ins) and a hostile runtime, and write
# docs/eval/conformance.md. No outside calls.
conformance-report:
    uv run --directory backend python -m tests.conformance.report

# The same, plus the month on REAL Lyzr (synthetic data). Costs Lyzr credits. Run lyzr-sync first.
lyzr-live:
    uv run --directory backend python -m tests.conformance.report --live

# REAL model calls: each English prompt 5 times on synthetic inputs, inside the token limit and
# the cost cap. Writes the fallback rate per prompt to docs/eval/draft-live.md. Not run in CI.
draft-live times="5":
    uv run --directory backend python -m app.scripts.draft_live --times {{times}}

# D1 synthetic bills (development only) into data/synthetic/d1/; PDFs via headless Edge
gen-bills count="12" seed="1":
    uv run --directory backend python -m app.scripts.gen_bills {{count}} {{seed}}

# Hosur demo set (synthetic): Tamil Nadu buyer, Karnataka suppliers, bill 0457 -> data/synthetic/d1-hosur
gen-bills-hosur count="13" seed="1":
    uv run --directory backend python -m app.scripts.gen_bills {{count}} {{seed}} --profile hosur
