# Deploy

## API (Render)

Config: `render.yaml` and `Dockerfile`. Render deploys `main` after CI passes, only when files under its build filter change (`backend/`, `rulepacks/`, `schemas/`, `data/synthetic/`, `data/reference/`, `Dockerfile`, `.dockerignore`, `render.yaml`).

First time:

1. Render → New → Blueprint → this repository.
2. Type the values it asks for. `DATABASE_URL` is the Neon `demo` branch, **pooled**, starting `postgresql+psycopg://`.
3. Add any other variable you need under Environment ([env.md](../reference/env.md)), for example `AGENT_RUN_TOKEN`, `GEMINI_MODEL_TEXT`, `AGENT_LIVE_DRAFT_LANGS`.

Migrations run when the container starts. If one fails, nothing is changed and the old version keeps serving; look for `migrations:` in the log.

## Web (Vercel)

Project root `web/`. Set `NEXT_PUBLIC_API_URL`, `NEXT_PUBLIC_DEMO_CLIENT_ID` and `NEXT_PUBLIC_DEMO_PERSON_ID`. Then put the Vercel address in Render's `CORS_ALLOWED_ORIGINS`.

## After every deploy

```
curl.exe https://<api>/health/deep
just smoke-live https://<api>
```

`smoke-live` **resets the demo**, so run it before a session, not during one. Kill switch, runtime switch, keep-warm and cold starts: [runbook.md](../runbook.md).

## Roll back

Render dashboard → Deploys → redeploy the previous one. Migrations only add, so older code still works on a newer database.
