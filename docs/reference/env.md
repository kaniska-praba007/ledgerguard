# Environment variables

Real values go in `.env` (local, never committed) or the host's dashboard. Placeholders below are not real.

"Where": **L** `.env` locally · **R** Render → Environment · **V** Vercel (or `web/.env.local`) · **GH** GitHub repository settings · **auto** set by the platform.

## Database

| Variable | Purpose | Needed | Where | Placeholder |
|---|---|---|---|---|
| `DATABASE_URL` | The database | Required | L, R | `postgresql+psycopg://user:password@host/db?sslmode=require` |
| `MIGRATION_DATABASE_URL` | Direct connection for startup migrations (else `DATABASE_URL`) | Optional | R | `postgresql+psycopg://user:password@direct-host/db` |
| `TEST_DATABASE_URL` | `just test-db` and Postgres tests | Optional | L | `postgresql+psycopg://user:password@test-host/db` |

## App

| Variable | Purpose | Needed | Where | Placeholder |
|---|---|---|---|---|
| `SUPPLIER_LINK_SECRET` | Signs supplier and bill image links; without it both answer 503 | Required | L, R | `<long-random-string>` |
| `DEMO_MODE` | `1`/`true`: demo date stepper and practice uploads for sample businesses | Optional (off) | L, R | `1` |
| `CORS_ALLOWED_ORIGINS` | Web addresses allowed to call the API (default `http://localhost:3000`) | Required when deployed | R | `https://your-app.vercel.app` |
| `CORS_ALLOWED_ORIGIN_REGEX` | Optional regex for dynamic preview origins (e.g. Vercel previews) | Optional | R | `^https://ledgerguard-ai-[a-z0-9-]+\.vercel\.app$` |
| `AGENT_RUN_TOKEN` | Protects the agent-run routes; without it they answer 401 | Optional | L, R | `<long-random-string>` |
| `PUBLIC_API_URL` | The API's public address, put in front of bill image links. Not needed on Render | Optional | L | `https://api.example.com` |
| `PROCESSING_TIMEOUT_SECONDS` | A stuck bill reads as failed after this (default 600) | Optional | R | `600` |
| `RULEPACKS_DIR` | Load rule packs from another folder | Optional | L | `C:/path/to/rulepacks` |
| `RENDER` | Present on Render: trust its caller-address headers | auto | auto | |
| `RENDER_EXTERNAL_URL` | Public address on Render, used for image links | auto | auto | |
| `PORT` | Port the container listens on (default 10000) | auto | auto | `10000` |

## Rate limits (per hour; default 30 each)

All optional, on R or L. Placeholder `30`.

| Variable | Limits |
|---|---|
| `RATE_LIMIT_UPLOADS_PER_HOUR` | Uploads and imports |
| `RATE_LIMIT_PROCESS_PER_HOUR` | Processing runs |
| `RATE_LIMIT_SUPPLIER_PER_HOUR` | Supplier replies |
| `RATE_LIMIT_RESETS_PER_HOUR` | Demo resets |
| `RATE_LIMIT_ASK_PER_HOUR` | Ask Kaaval questions |
| `RATE_LIMIT_LINK_CODES_PER_HOUR` | Chat connect codes |
| `RATE_LIMIT_GSTIN_PER_HOUR` | GSTIN checks |
| `RATE_LIMIT_AUDIT_PER_HOUR` | Audit chain checks |

## Models and agents

| Variable | Purpose | Needed | Where | Placeholder |
|---|---|---|---|---|
| `GEMINI_API_KEY` | Gemini | Optional; without it bills are not read | L, R | `<gemini-api-key>` |
| `GEMINI_MODEL_EXTRACT` | Model that reads bills | With the key, to read bills | L, R | `<model-id>` |
| `GEMINI_MODEL_ESCALATE` | Model for the second pass | With the key, to read bills | L, R | `<model-id>` |
| `GEMINI_MODEL_TEXT` | Model that words drafts | Optional (standard wording) | L, R | `<model-id>` |
| `GEMINI_TEXT_THINKING_LEVEL` | `minimal`, `low`, `medium`, `high` for Gemini 3 (default `low`; empty: model default) | Optional | L, R | `low` |
| `GROQ_API_KEY` | Second choice for drafts | Optional | L, R | `<groq-api-key>` |
| `GROQ_MODEL` | Groq model | With the key | L, R | `<model-id>` |
| `OPENAI_COMPAT_BASE_URL` | Third choice: any OpenAI-compatible endpoint (all three or none) | Optional | L, R | `https://llm.example.com/v1` |
| `OPENAI_COMPAT_API_KEY` | Its key | Optional | L, R | `<api-key>` |
| `OPENAI_COMPAT_MODEL` | Its model | Optional | L, R | `<model-id>` |
| `AGENT_LIVE_DRAFT_LANGS` | Languages a model may write in. Empty: none | Optional | L, R | `en` |
| `AGENT_KILL_SWITCH` | Anything but empty/`0`/`false`/`no`/`off` stops all model calls and agent actions | Optional | R | `0` |
| `AGENT_DAILY_COST_CAP_USD` | Model spend per UTC day; needs both prices, or no model is called | Optional | R | `1.00` |
| `AGENT_PRICE_INPUT_USD_PER_MTOK` | Price per million input tokens | With a cap | R | `<price>` |
| `AGENT_PRICE_OUTPUT_USD_PER_MTOK` | Price per million output tokens | With a cap | R | `<price>` |
| `AGENT_RUNTIME` | `local` (default) or `lyzr` | Optional | L, R | `local` |
| `LYZR_API_KEY` | Lyzr | For Lyzr | L, R | `<lyzr-api-key>` |
| `LYZR_AGENT_ID_MATCHER` | Lyzr agent id (printed by `just lyzr-sync`) | For Lyzr | L, R | `<agent-id>` |
| `LYZR_AGENT_ID_CHASER` | Same | For Lyzr | L, R | `<agent-id>` |
| `LYZR_AGENT_ID_EXPLAINER` | Same | For Lyzr | L, R | `<agent-id>` |
| `LYZR_PROVIDER_ID` | Override the provider `lyzr-sync` sets | Optional | L | `OpenAI` |
| `LYZR_MODEL` | Override the model | Optional | L, R | `gpt-4o-mini` |
| `LYZR_LLM_CREDENTIAL_ID` | Override the credential | Optional | L | `lyzr_openai` |

## Telegram

All of the first three, or Telegram is off.

| Variable | Purpose | Needed | Where | Placeholder |
|---|---|---|---|---|
| `TELEGRAM_BOT_TOKEN` | The bot | For Telegram | L, R | `<bot-token>` |
| `TELEGRAM_WEBHOOK_SECRET` | Proves an update came from Telegram | For Telegram | L, R | `<long-random-string>` |
| `TELEGRAM_BOT_USERNAME` | Used in the connect link (no @) | For Telegram | L, R | `your_bot` |
| `CHANNEL_LINK_TTL_MIN` | Minutes a connect code lasts (default 10) | Optional | R | `10` |

## GSTIN lookup

| Variable | Purpose | Needed | Where | Placeholder |
|---|---|---|---|---|
| `GSTIN_PROVIDER` | `offline` (default: nothing is sent), or `sandbox` / `live` to switch lookups on | Optional | L, R | `offline` |
| `GSTIN_SANDBOX_API_KEY` | Sandbox key (`key_live…` real, `key_test…` test data) | Optional | L, R | `<sandbox-key>` |
| `GSTIN_SANDBOX_API_SECRET` | Sandbox secret | With the key | L, R | `<sandbox-secret>` |
| `GSTIN_PROVIDER_KEY` | Older name, still read as the Sandbox key if it starts `key_` | Don't use | | |
| `GSTIN_FALLBACK_PROVIDER_KEY` | gstinapi.in key | Optional | L, R | `<gstinapi-key>` |
| `GSTIN_LIVE_DAILY_CAP` | Real lookups per UTC day (default 5; `0`: none) | Optional | R | `5` |
| `GSTIN_SMOKE_GSTIN` | The GSTIN `just gstin-live` looks up | For that recipe | L | `<your-gstin>` |

## Web

| Variable | Purpose | Needed | Where | Placeholder |
|---|---|---|---|---|
| `NEXT_PUBLIC_API_URL` | The API's address | Required | V | `http://localhost:8000` |
| `NEXT_PUBLIC_DEMO_CLIENT_ID` | Business the bill screens show | Optional | V | `1` |
| `NEXT_PUBLIC_DEMO_PERSON_ID` | Person the web app signs in as | Optional | V | `demo-owner` |
| `NEXT_PUBLIC_USE_MOCK` | `true`: offline mock, labelled in the UI | Optional | V | `false` |

`NEXT_PUBLIC_*` values are visible to anyone using the site. Never put a secret in one.

## Tests and CI

| Variable | Purpose | Where |
|---|---|---|
| `AGENT_LIVE_TEST` | `1` lets the real-model tests run (`just agents-live` sets it) | set by the recipe |
| `GSTIN_LIVE_TEST` | `1` lets the real-lookup test run (`just gstin-live` sets it) | set by the recipe |
| `RENDER_URL` | Address the `keep-warm` workflow pings | GH (repository variable) |

## In `.env.example` but not read by the code

`SARVAM_API_KEY`, `STALENESS_DAYS`, `GSP_PROVIDER`, `GSP_TEST_API_KEY`, `GSP_TEST_API_SECRET`, `GSP_TEST_BASE_URL`. Reserved for planned work.
