# Neon Postgres setup (LedgerGuard AI)

Last updated: 2026-12-07. This file contains no secrets: no URLs, passwords, hostnames or endpoint IDs.
Never paste a connection string into chat, issues, commits or screenshots.

## 1. What exists

| Item | Value |
|---|---|
| Neon organization | LedgerGuard-AI (created automatically at sign-up, Free plan) |
| Neon project | LedgerGuardAI |
| Region | AWS Asia Pacific 1 (Singapore). Neon has no India region; Singapore is the closest. |
| Postgres version | 18 (Neon's default). Neon cannot upgrade or change a project's major version in place, so this is fixed for the project. CI must use `postgres:18`. |
| Services enabled | Postgres only (no Object storage, Functions, AI gateway, Realtime or Better Auth) |
| Default database / role | `neondb` / `neondb_owner` |

### Branches

| Branch | Parent | Purpose | Rules |
|---|---|---|---|
| `demo` | (root, renamed from `production`) | Stable, seeded data for judges | Never used for development. Stays empty until the demo-prep step. |
| `dev` | `demo` | Daily work | Safe to change; recreate or reset if needed. |
| `test` | `demo` | Local trigger and migration tests | Safe to wipe. Only the test suite writes here. |

Why branches and not three databases in one branch: each branch has its own compute and connection string, so a wrong URL or a test wipe cannot touch the demo, and load on one does not slow another. All three share the project's single 1 GB storage allowance.

Settings that matter:
- Auto-deletion (expiry) was set to **Never** on `dev` and `test`. The Console default is 1 day, so any new branch must be created with expiry off.
- A new child branch **inherits the parent's roles and passwords**. A leaked `dev` or `test` URL therefore also opens `demo` unless roles are changed. Keep the demo URL out of everyday files (see section 2).
- Branch protection needs a paid plan, so `demo` has no lock from Neon. The safeguards are the habits in this file.

## 2. Which connection string is used for what

Neon gives each branch two strings. The pooled one has `-pooler` in the hostname (PgBouncer, transaction mode). The direct one does not. In the Console, open **Connect**, pick the branch, database and role, and use the **Connection pooling** toggle to switch.

| Use | Branch | Where it lives | Pooled or direct |
|---|---|---|---|
| Local app and Alembic migrations (daily work) | `dev` | `.env`, key `DATABASE_URL` | Direct |
| Local tests (trigger and migration tests) | `test` | `.env`, key `TEST_DATABASE_URL` | Direct |
| Migrating and seeding the demo (later) | `demo` | `.env.demo`, key `DATABASE_URL`, used only as `just -E .env.demo <recipe>` | Direct |
| Deployed backend on judging day (later) | `demo` | Host dashboard environment variable `DATABASE_URL`, never a file in the repo | Pooled |

Rules:
- Migrations run by hand, tests and `pg_dump` always use a **direct** string. (Startup migrations also work on the pooled one: their lock lasts only for the transaction.) The pooler does not support `SET`, session-level advisory locks or temp tables.
- The deployed app uses the **pooled** string.
- Change only the scheme when pasting from the Console: `postgresql://` becomes `postgresql+psycopg://`. Keep `?sslmode=require&channel_binding=require` as given. No quotes.
- Real values live only in untracked files. `.gitignore` ignores `.env` and `.env.*` and keeps `.env.example`. Check with `git check-ignore -v .env` and `git status --short` before every commit.
- After copying a string from the Console, clear the clipboard history (Win+V, Clear all).

## 3. `.env` key names (no values)

`just` loads `.env` from the repo root (`set dotenv-load := true`). Nothing in Python loads it, so run database commands through `just`, not bare `python -m ...`.

Database keys:
- `DATABASE_URL` (dev, direct)
- `TEST_DATABASE_URL` (test, direct)
- `.env.demo` (separate file, demo prep only): `DATABASE_URL` (demo, direct)

Other keys are listed in `.env.example` (Gemini, Groq, Sarvam, Lyzr, Telegram, `DEMO_MODE` and so on).

Gotchas:
- By default `just` does not override variables already set in the shell. A stale `DATABASE_URL` in the shell silently beats `.env`. Check with `Get-ChildItem Env: | Where-Object Name -match 'DATABASE_URL|^PG'` (it should print nothing).
- `just -E .env.demo ...` loads only that file, not `.env`.

## 4. Commands

Every recipe takes an optional env var **name**, default `DATABASE_URL`.

| Command | What it does |
|---|---|
| `just db-check` / `just db-check TEST_DATABASE_URL` | Connects and prints driver, pooled or direct, database, psycopg and libpq versions, server version, connect time and query latency. Never prints the URL. |
| `just db-upgrade` / `just db-upgrade TEST_DATABASE_URL` | Runs `alembic upgrade head` on that branch. |
| `just db-schema` / `just db-schema TEST_DATABASE_URL` | Read-only: alembic revision, public tables, and the triggers on `documents`. |
| `just test-db` | Runs the full test suite with `DATABASE_URL` forced to the test branch, so dev is never touched. |

Do **not** use `just migrate "<msg>"` to apply existing migrations. It runs `--autogenerate` and creates a new revision.

Expected state after `just db-upgrade`: revision `0001`, the 13 public tables, and the trigger `documents_immutable -> lg_reject_mutation()` as a row-level BEFORE trigger on UPDATE and DELETE, enabled. `just test-db` was last run with 21 passed and none skipped, including the Postgres trigger and migration tests.

## 5. psycopg 3 and the Neon pooler

Settings for the SQLAlchemy engine when talking to a **pooled** string:
- `connect_args={"prepare_threshold": None}`: turns off automatic prepared statements. psycopg prepares a query after repeated use, which can fail through a transaction-mode pooler. Neon's PgBouncer (1.22 or newer) supports protocol-level prepared statements and the local libpq is new enough, but off is the safe default and costs a few milliseconds per query.
- `pool_pre_ping=True`: idle computes suspend after 5 minutes, so connections go stale.
- A small pool (for example `pool_size=5`, `max_overflow=5`) and `connect_args` `connect_timeout` of about 30 seconds so the first request after a suspend does not fail.
- `sslmode=require` and `channel_binding=require` come from the Console string. Both work with psycopg 3 (libpq 13 or newer). If a tool rejects `channel_binding`, remove it. `verify-full` is stronger and needs root certificates; optional hardening.
- Do not run `SET`, `LISTEN/NOTIFY`, session advisory locks or temp tables over a pooled connection. Use a direct connection for those.

**Current state:** `backend/app/db/session.py` applies these settings to `postgresql` URLs only, so SQLite unit tests are unaffected.

## 6. Windows Application Control (CodeIntegrity) notes

- The machine blocks some compiled code. Known effects: `.exe` launchers inside `.venv` are blocked, so every recipe uses `python -m <tool>`; and some compiled Python modules (`.pyd`) are blocked, which is why SQLAlchemy is pinned `>=2.0,<2.1`.
- During the first `just db-check` run on 2026-12-06 a "part of program blocked" notification appeared even though the command completed and printed `OK`. The blocked file and rule are **not yet identified**.
- To inspect (read-only, may need an elevated shell): `Get-WinEvent -LogName 'Microsoft-Windows-CodeIntegrity/Operational' -MaxEvents 10 | Format-List TimeCreated, Message`
- TODO: record here the blocked file path and whether it affects any recipe. Do not disable Application Control or add exclusions without checking the machine's policy.

## 7. Known facts from Neon docs (retrieved 2026-12-06; re-verify on deploy day)

- Free plan: 10 branches per project, 1 GB Postgres storage per project, 100 CU-hours per project per month, autoscaling up to 2 CU, computes suspend after 5 minutes of inactivity and this cannot be disabled on Free. Source: https://neon.com/docs/introduction/plans
- Regions: https://neon.com/docs/introduction/regions
- Postgres versions: https://neon.com/docs/postgresql/postgres-version-policy
- No in-place major version upgrade: https://neon.com/docs/postgresql/postgres-upgrade
- Branches (auto-deletion default, inherited roles, protection needs a paid plan): https://neon.com/docs/manage/branches
- Pooling and direct connections: https://neon.com/docs/connect/connection-pooling and https://neon.com/docs/connect/choose-connection
- Secure connections (`sslmode`, `channel_binding`): https://neon.com/docs/connect/connect-securely
- Connect modal and the Connection pooling toggle: https://neon.com/docs/connect/connect-from-any-app

## 8. To do on deploy day

### Step 8: free-tier facts that affect the live demo (not yet done)
- [ ] Scale-to-zero cold start: measure it (`just db-check` after 5+ idle minutes) and cite the Neon page.
- [ ] Compute limits (100 CU-hours per month, 2 CU) and what happens when they are used up.
- [ ] Storage limit (1 GB per project), how branches count towards it, what happens at the limit. Keep synthetic documents small (`bytea` originals are capped at 5 MB each).
- [ ] Whether inactive branches or projects are archived or deleted on Free, and after how long.
- [ ] How to keep the demo database responsive during judging (for example a keep-warm request just before the session) and the cost in CU-hours.
- [ ] Write the findings, each with its Neon docs link, into this file.

### Step 9: teammate access and the demo URL (not yet done)
- [ ] Invite the two teammates to the Neon organization. Choose the role by what they need to see (Editor sees all org projects; Collaborator sees only projects explicitly shared; Viewer cannot see connection strings). Roles: https://neon.com/docs/manage/organizations
- [ ] Decide whether teammates use their own role per branch instead of the shared `neondb_owner`, because child branches inherit the parent's passwords.
- [x] Backend host chosen: Render free web service, Singapore (2026-12-07). Config: `Dockerfile`, `render.yaml`; health check `/health`. Pending migrations run when the container starts, before the API serves requests (`app/scripts/migrate.py`; look for `migrations:` in the Render log). A failed migration changes nothing and the previous version keeps serving. It uses `MIGRATION_DATABASE_URL` (direct) if set, otherwise `DATABASE_URL`.
- [x] Apply the engine settings from section 5 to `backend/app/db/session.py`.
- [ ] Create `.env.demo` in the repo root with one key, `DATABASE_URL` (demo branch, **direct** string). Check that the shell has no `DATABASE_URL` set (section 3), then run `just -E .env.demo db-upgrade`, `just -E .env.demo seed` (synthetic data; note the client id it prints) and `just -E .env.demo db-schema`.
- [ ] Verify the pooled demo string once, from a shell variable and not from a file: `$env:DEMO_POOLED_URL = (Get-Clipboard) -replace '^postgresql://','postgresql+psycopg://'`, then `uv run --directory backend python -m app.scripts.db_check DEMO_POOLED_URL`, then `Remove-Item Env:DEMO_POOLED_URL`.
- [ ] In Render: **New > Blueprint**, pick this repo, and type the values it asks for. Confirm the service shows region Singapore (Render's docs list it and do not exclude free services, but do not promise it either).
  - `DATABASE_URL`: demo branch, **pooled** string, scheme `postgresql+psycopg://`
  - `GEMINI_API_KEY`, `GEMINI_MODEL_EXTRACT`, `GEMINI_MODEL_ESCALATE`
  - `CORS_ALLOWED_ORIGINS`: the Vercel URL (`http://localhost:3000` until it exists)
  - Optional: `RATE_LIMIT_UPLOADS_PER_HOUR`, `RATE_LIMIT_PROCESS_PER_HOUR` (default 30), `PROCESSING_TIMEOUT_SECONDS` (default 600). Render sets `PORT` and `RENDER` itself.
- [ ] Upload the three demo bills: `just demo-upload https://<service>.onrender.com <client id> --process`.
- [ ] Add the GitHub repository variable `RENDER_URL`, then run the `keep-warm` workflow once by hand. Turn its schedule on for judging days only. It does not wake Neon, so also open `/documents?client_id=<id>` just before a session.
- [ ] The pooled demo string stays only in Render's environment variables. The frontend on Vercel never holds a database URL.
- [ ] Rotate the role password (or create a separate role) if any string was ever exposed.

## 9. Other open items
- [x] CI: switch the Postgres service image to `postgres:18` (Neon runs 18.x).
- [x] Add the key name `TEST_DATABASE_URL=` to `.env.example` (name only, no value).
- [ ] Optional cosmetic fix: `db_check` should report TLS from the client side (`ssl_in_use`), not `pg_stat_ssl`.
- [ ] Fill in the CodeIntegrity details in section 6.
