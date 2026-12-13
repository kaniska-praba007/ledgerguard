# LedgerGuard AI

LedgerGuard turns a small business's bills into accountant-ready records and follows every GST discrepancy, as a Compliance Exception Passport, through to human sign-off. **It prepares and flags; it never files.**

- Rules decide pass or fail. A language model only writes words, and code checks them.
- A person approves, by name and time, before anything is sent or changes the books.
- Originals are never changed. Each is stored with its SHA-256.
- All data in this repository is **synthetic**. Simulations are labelled in the app.

Architecture: [docs/architecture.md](docs/architecture.md). Backend guide: [docs/backend/](docs/backend/README.md). How-tos: [docs/howto/](docs/howto/README.md). [Contributing](CONTRIBUTING.md). Orchestrator test results: [docs/eval/conformance.md](docs/eval/conformance.md).

## What you need

- Python 3.13 and [uv](https://docs.astral.sh/uv/)
- Node and npm (CI uses Node 22)
- [just](https://just.systems/), and PowerShell 7 on Windows
- A Postgres database (we use Neon). SQLite is enough for a quick local try.

No model key is needed to run it: without one, agents use their standard wording.

## Setup

```
just setup
```

Copy `.env.example` to `.env` and `web/.env.example` to `web/.env.local`. Neither copy is committed.

For a local run, set in `.env`:

- `DATABASE_URL`: your Postgres URL, or `sqlite:///ledgerguard.db` (the file is created in `backend/`)
- `DEMO_MODE`: `1`, so the date stepper can run the sample month
- `SUPPLIER_LINK_SECRET`: any long random string

Then create the tables and load the sample business. This writes to whatever `DATABASE_URL` points at, so check it first.

```
just demo-load-dev
```

## Run it

In two terminals:

```
just dev     # API on http://localhost:8000 (interactive docs at /docs)
just web     # web app on http://localhost:3000
```

The web app talks to the real API. To preview the screens with no API at all, set `NEXT_PUBLIC_USE_MOCK=true` in `web/.env.local`; the app labels this as a mock.

## Check it

| Command | What it does |
|---|---|
| `just test` | Backend tests. No outside calls |
| `just lint` | Ruff, ESLint and the translation check |
| `just test-db` | Tests against the Postgres in `TEST_DATABASE_URL`. Use a separate database |
| `just verify-audit` | Recomputes every audit chain and names the first broken link ([demo](docs/runbook.md)) |
| `just types` | Regenerates the web app's API types (API must be running) |
| `just conformance-report` | Runs the sample month on three agent runtimes and rewrites the report |

These make real outside calls, only when you run them:

| Command | What it does |
|---|---|
| `just agents-live` | One supplier draft and one reply reading with Gemini or Groq |
| `just extract-live <file>` | Reads one bill with Gemini |
| `just gstin-live` | One GSTIN lookup with the configured provider (may cost credit) |
| `just lyzr-models` | Lists what your Lyzr account can use (read-only) |
| `just lyzr-sync` | Creates or updates our agents in your Lyzr account |
| `just lyzr-live` | Runs the sample month on Lyzr (uses Lyzr credits) |

`just --list` shows the rest.

## Environment variables

Names only. Put values in `.env` locally and in the host's dashboard when deployed; never in the repository. `.env.example` has a note on each.

### API: needed

| Name | For |
|---|---|
| `DATABASE_URL` | The database |
| `SUPPLIER_LINK_SECRET` | Signs supplier reply links; without it they answer 503 |

### API: optional

| Names | For | If unset |
|---|---|---|
| `DEMO_MODE` | Date stepper and reset for sample businesses | Off |
| `CORS_ALLOWED_ORIGINS` | Web addresses allowed to call the API | `http://localhost:3000` |
| `AGENT_RUN_TOKEN` | Protects the endpoints that run agent steps | Those endpoints answer 401 |
| `MIGRATION_DATABASE_URL` | Direct connection for migrations at startup | Uses `DATABASE_URL` |
| `TEST_DATABASE_URL` | `just test-db` | |
| `GEMINI_API_KEY`, `GEMINI_MODEL_EXTRACT`, `GEMINI_MODEL_ESCALATE` | Reading bills | Uploaded bills are not read |
| `GEMINI_MODEL_TEXT` | Agent drafts with Gemini | Standard wording |
| `GROQ_API_KEY`, `GROQ_MODEL` | Second choice for drafts | |
| `OPENAI_COMPAT_BASE_URL`, `OPENAI_COMPAT_API_KEY`, `OPENAI_COMPAT_MODEL` | Any OpenAI-compatible endpoint, tried third. All three or none | |
| `AGENT_LIVE_DRAFT_LANGS` | Languages a model may write in (`en,ta,kn,hi`) | No model writes drafts |
| `AGENT_KILL_SWITCH` | `1` stops all model calls and agent actions | Off |
| `AGENT_DAILY_COST_CAP_USD`, `AGENT_PRICE_INPUT_USD_PER_MTOK`, `AGENT_PRICE_OUTPUT_USD_PER_MTOK` | Daily spending cap; needs both prices | No money cap (token limits still apply) |
| `AGENT_RUNTIME` | `local` or `lyzr` (sample businesses only) | `local` |
| `LYZR_API_KEY`, `LYZR_AGENT_ID_MATCHER`, `LYZR_AGENT_ID_CHASER`, `LYZR_AGENT_ID_EXPLAINER` | Lyzr; `just lyzr-sync` prints the IDs | Those agents use standard wording |
| `LYZR_PROVIDER_ID`, `LYZR_MODEL`, `LYZR_LLM_CREDENTIAL_ID` | Override the model Lyzr uses | Lyzr's managed credential |
| `GSTIN_PROVIDER` | `offline`, or `sandbox` to switch lookups on | `offline`: nothing is sent anywhere |
| `GSTIN_SANDBOX_API_KEY`, `GSTIN_SANDBOX_API_SECRET` | Sandbox, asked first. A `key_live` key is real, a `key_test` key test data | |
| `GSTIN_FALLBACK_PROVIDER_KEY` | gstinapi.in, asked when Sandbox does not answer | |
| `GSTIN_LIVE_DAILY_CAP` | Real lookups allowed a day | 5 |
| `GSTIN_SMOKE_GSTIN` | The GSTIN `just gstin-live` looks up | |
| `RATE_LIMIT_UPLOADS_PER_HOUR`, `RATE_LIMIT_PROCESS_PER_HOUR`, `RATE_LIMIT_SUPPLIER_PER_HOUR`, `RATE_LIMIT_RESETS_PER_HOUR`, `RATE_LIMIT_GSTIN_PER_HOUR`, `RATE_LIMIT_AUDIT_PER_HOUR` | Request limits | Built-in limits |
| `PROCESSING_TIMEOUT_SECONDS` | When a stuck bill reads as failed | 600 |
| `RULEPACKS_DIR` | Load rule packs from another folder | `rulepacks/` |

`.env.example` also lists names the code does not read yet: `STALENESS_DAYS`, `SARVAM_API_KEY`, `TELEGRAM_BOT_TOKEN`, `TELEGRAM_WEBHOOK_SECRET` and `GSP_*`.

### Web (`web/.env.local`)

| Name | For |
|---|---|
| `NEXT_PUBLIC_API_URL` | The API's address |
| `NEXT_PUBLIC_DEMO_CLIENT_ID` | Which business the bill screens show |
| `NEXT_PUBLIC_USE_MOCK` | `true` for the offline preview |

## Deploying

- **API:** Render, from `render.yaml` and `Dockerfile`. It deploys `main` after CI passes and runs pending migrations at startup. Variables not listed in `render.yaml` are added in the Render dashboard.
- **Web:** Vercel, with the project root at `web/`.

## Repository map

| Folder | What is in it |
|---|---|
| `backend/app/rules/` | GST checks and matching. All money math |
| `backend/app/passports/` | Exception cases, approvals, imports, the month's figures |
| `backend/app/agents/` | Orchestrator, verifier, prompts, budget |
| `backend/app/runtime/` | The agent runtime port, with Local and Lyzr behind it |
| `backend/app/audit/` | Hash-chained audit log |
| `backend/app/gstin_verify/` | GSTIN lookup providers |
| `rulepacks/` | Thresholds, rates and wording rules, each with version, source and status |
| `schemas/` | The Decision Card contract |
| `data/` | Synthetic sample business, and reference data from official downloads |
| `web/` | Next.js app |
| `docs/` | Plans, requirements and reports. `START_HERE.md` is the team's guide |

## Limits

- This is a prototype. It does not file returns and does not conclude whether input tax credit is available; it reports a potential reconciliation issue for a person to check.
- Several rule packs are marked **UNVERIFIED** until checked against the official source each one names. The layouts of imported government files are unverified too.

## Next steps

- **QRMP quarterly scheme support:** extend period scheduling, PMT-06 challan reminders, and IFF/quarterly GSTR-2B reconciliation for businesses below ₹5 crore turnover opting into QRMP alongside monthly filers.
- **Encrypted Document Vault & WhatsApp Cloud delivery:** move invoice/GSTN files into tenant-isolated private object storage with short-lived signed download URLs, and upgrade WhatsApp click-to-chat hand-off to approved WhatsApp Business templates with opt-in checks and delivery/read receipts.
- **Vernacular voice pipeline:** wire the existing Kaaval voice bar from simulated transcripts to live Sarvam STT/TTS endpoints while retaining mandatory confirmation read-backs before any L2 action.

## Credits

Kaaval mascot generated with Google Gemini and edited by the team.
