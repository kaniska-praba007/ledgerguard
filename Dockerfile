# Backend image for Render. Build context is the repo root: the API reads rulepacks/ and schemas/.
# Pending migrations run at startup, before the API serves anything (app/scripts/migrate.py).
FROM python:3.13-slim

COPY --from=ghcr.io/astral-sh/uv:0.13.10 /uv /usr/local/bin/uv

ENV UV_COMPILE_BYTECODE=1 UV_LINK_MODE=copy UV_PYTHON_DOWNLOADS=never PYTHONUNBUFFERED=1

# Dependencies first, so a code change does not reinstall them
WORKDIR /app/backend
COPY backend/pyproject.toml backend/uv.lock ./
RUN uv sync --locked --no-dev

COPY backend/app ./app
COPY backend/alembic.ini ./
COPY backend/alembic ./alembic
COPY rulepacks /app/rulepacks
# Golden tests ship too: loading a pack runs them, and startup fails without them (K1).
COPY backend/tests/rulepacks ./tests/rulepacks
COPY schemas /app/schemas
# HSN/SAC and pincode directories, shown next to bills and the GSTIN check
COPY data/reference /app/data/reference
# The synthetic sample business, for the demo's reset and the story the screens read. Only these:
# its own folder, and the three bills it reuses from d1-hosur.
COPY data/synthetic/sms-2026-11 /app/data/synthetic/sms-2026-11
COPY data/synthetic/d1-hosur/manifest.json data/synthetic/d1-hosur/hosur-004.html \
     data/synthetic/d1-hosur/hosur-007.html data/synthetic/d1-hosur/hosur-013.html \
     /app/data/synthetic/d1-hosur/

RUN useradd --create-home --uid 1000 appuser
USER appuser

# One process on purpose: background tasks and the rate-limit counters live in it.
# If a migration fails the container exits, and Render keeps the previous version serving.
CMD ["sh", "-c", ".venv/bin/python -m app.scripts.migrate && exec .venv/bin/python -m uvicorn app.main:app --host 0.0.0.0 --port ${PORT:-10000}"]
