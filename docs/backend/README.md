# Backend guide

FastAPI + SQLModel + Alembic on Postgres. The one idea: **rules decide, agents only write the words, and every guardrail sits outside the agent runtime.** The big picture is in [architecture.md](../architecture.md).

| Page | What is in it |
|---|---|
| [flows.md](flows.md) | Sequence diagrams: upload, monthly loop, L2 approval, Telegram, Ask Kaaval |
| [data-model.md](data-model.md) | ER diagram of the tables |
| [api.md](api.md) | The endpoints, how to call them, and [openapi.json](openapi.json) |

## Module map (`backend/app/`)

| Path | What it does |
|---|---|
| `main.py` | Builds the app. Startup fails on a bad rule pack, prompt, registry or numeric setting |
| `api/` | Routes (`routes.py`, `story_routes.py`, `ask_routes.py`, `channel_routes.py`, `gstin_routes.py`, `audit_routes.py`, `health_routes.py`), who may call them (`access.py`), API models (`models/`) |
| `rules/` | GST checks, matching, timing and all money math (`Decimal`). `packs.py` loads rule packs |
| `passports/` | Exception cases, person actions (`actions.py`), file imports, the snapshot the screens read, "Why?", Ask Kaaval |
| `agents/` | Orchestrator, verifier, autonomy policy, budget, prompts, agent registry, the monthly loop, the bill reader |
| `runtime/` | The `AgentRuntime` port, `LocalRuntime`, `LyzrRuntime`, runtime selection, demo catch-up |
| `channels/` | The channel port, Telegram adapter and bot |
| `audit/` | Hash-chained audit log and its verifier |
| `db/` | Tables (`models.py`), enums, session |
| `gstin_verify/` | GSTIN lookup providers (offline, Sandbox, gstinapi.in) |
| `pipeline.py`, `processing.py` | One document from stored original to verified Decision Card, and its background state |
| `uploads.py`, `storage.py` | Storing an original with its SHA-256 |
| `ratelimit.py`, `logsafe.py` | In-memory hourly limits; logging that keeps content out |
| `reference.py`, `dates.py` | HSN/SAC and pincode lookups; one date style |
| `scripts/`, `tools/` | Command-line tools, run through `just` recipes |

Outside `app/`: `rulepacks/` (regulation as data), `schemas/` (contracts), `data/` (synthetic sample and reference data), `backend/alembic/` (migrations), `backend/tests/`.
