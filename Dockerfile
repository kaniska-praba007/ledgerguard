# Backend image for Render. Build context is the repo root: the API reads rulepacks/ and schemas/.
# Migrations are NOT run here or at startup: the app uses Neon's pooled URL, and migrations need
# the direct one (docs/reference/neon-setup.md).
FROM python:3.13-slim

COPY --from=ghcr.io/astral-sh/uv:0.13.10 /uv /usr/local/bin/uv

ENV UV_COMPILE_BYTECODE=1 UV_LINK_MODE=copy UV_PYTHON_DOWNLOADS=never PYTHONUNBUFFERED=1

# Dependencies first, so a code change does not reinstall them
WORKDIR /app/backend
COPY backend/pyproject.toml backend/uv.lock ./
RUN uv sync --locked --no-dev

COPY backend/app ./app
COPY rulepacks /app/rulepacks
# Golden tests ship too: loading a pack runs them, and startup fails without them (K1).
COPY backend/tests/rulepacks ./tests/rulepacks
COPY schemas /app/schemas

RUN useradd --create-home --uid 1000 appuser
USER appuser

# One process on purpose: background tasks and the rate-limit counters live in it.
CMD ["sh", "-c", "exec .venv/bin/python -m uvicorn app.main:app --host 0.0.0.0 --port ${PORT:-10000}"]
