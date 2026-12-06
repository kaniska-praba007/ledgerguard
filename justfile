# LedgerGuard recipes. Windows uses PowerShell 7; CI uses its own steps.
set windows-shell := ["pwsh", "-NoLogo", "-NoProfile", "-Command"]
set dotenv-load := true

default:
    @just --list

# First-time setup after backend/ and web/ are scaffolded
setup:
    uv sync --directory backend
    cd web; npm install

# Run API and web together (two terminals are fine too)
dev:
    uv run --directory backend python -m fastapi dev app/main.py

web:
    cd web; npm run dev

test:
    uv run --directory backend python -m pytest -q

lint:
    uv run --directory backend python -m ruff check .
    if (Test-Path web/package.json) { cd web; npm run lint }

# Safe to call before scaffolding exists (used by the Claude Code hook)
fmt:
    if (Test-Path backend/pyproject.toml) { uv run --directory backend python -m ruff format . --quiet }

# Regenerate TypeScript types from the running API's OpenAPI schema
types:
    cd web; npx openapi-typescript http://localhost:8000/openapi.json -o src/lib/api-types.ts

seed:
    uv run --directory backend python -m app.scripts.seed

eval set="D2":
    uv run --directory backend python -m eval.run --set {{set}}

verify-audit:
    uv run --directory backend python -m app.audit.verify

migrate msg:
    uv run --directory backend python -m alembic revision --autogenerate -m "{{msg}}"
    uv run --directory backend python -m alembic upgrade head
