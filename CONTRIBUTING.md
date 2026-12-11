# Contributing

Read [AGENTS.md](AGENTS.md) first: it holds the rules that are not negotiable. Setup: [docs/howto/run-locally.md](docs/howto/run-locally.md).

## Branches

- Branch from the latest `origin/main`: `feat/…`, `fix/…` or `docs/…`, with the slice and lane where it helps (`feat/S2-hardening`).
- One PR per piece of work. Commit messages: `S2(B): tiered matcher normalised tier (NS-03)`. Name the scenario and requirement IDs.
- Anything non-trivial gets a plan in `docs/plans/` before code ([template](docs/plans/_TEMPLATE.md)).
- Never force-push.

## Worktrees

Use one worktree per task so sessions don't disturb each other, each with its own `.env` and its own Neon test branch ([how](docs/howto/run-locally.md#worktrees)). The Git stash is shared between worktrees: prefer a temporary commit.

## Lanes

| Lane | Folders |
|---|---|
| A | `backend/app/agents/`, `backend/app/runtime/`, `backend/app/channels/` |
| B | `backend/app/rules/`, `backend/app/passports/`, `backend/app/audit/`, `rulepacks/`, `data/`, `eval/`, `schemas/` |
| C | `web/`, `.github/`, deploy config |

Stay in your lane unless the issue says otherwise.

## The contract-drift rule

The backend and frontend must never disagree about the API.

- `backend/tests/test_s2_contract.py` compares `web/src/lib/story/types.ts` with the Pydantic models in `backend/app/api/models/story.py`, field by field. That is why CI runs the backend tests for web-only changes too.
- A change to `schemas/` or the API models goes in **its own PR**, reviewed by the other two lanes, with `types.ts` updated in the same PR.
- `web/src/lib/api-types.ts` is generated: `just types` with the API running.
- Re-export `docs/backend/openapi.json` ([command](docs/backend/api.md)).
- Add a row to [docs/permissions.md](docs/permissions.md) for a new route, or a test fails.
- Prefer adding optional fields to changing existing ones.

## Released files are never edited

Rule packs, prompts and the agent registry get a new version. After a new pack: `just pack-manifest`.

## CI

Three checks on every PR (`.github/workflows/ci.yml`):

| Check | Runs |
|---|---|
| `backend` | ruff, pytest (with a Postgres 18 service) |
| `docker` | builds the image, checks `/health`, runs migrations and loads the sample |
| `web` | `npm ci`, lint (with the translation check), build |

Before pushing: `just test` and `just lint`.

## Merge order

1. Contract and schema PRs first; the others rebase on them.
2. Then backend, then the web work that uses it.
3. Merge only when CI is green, with squash merge. AI tools ask before merging.

Render deploys `main` after CI passes.

## Migration numbering

Files in `backend/alembic/versions/` are numbered in order: `0001_…`, `0002_…`. Each has `revision = "000N"` and `down_revision` set to the one before. There is one line, never two heads.

- `just migrate "<message>"` autogenerates a file with a random id **and applies it** to `DATABASE_URL`. Point that at a throwaway database, then rename the file and its `revision` to the next number.
- If another PR took your number: rebase, rename to the next free one, fix `down_revision`, run `just test` and `just test-db` ([prompt](docs/prompts/rebase-migration.md)).
- Migrations only add, so an older image still runs on a newer database.
- A new append-only table needs the ORM listener in `db/models.py` and, where it protects original data, a Postgres trigger in the migration.

## Definition of done

- Tests for anything in `rules/` or `passports/`, with one passing and one failing case.
- No regulatory value in code.
- No invented number in UI copy or docs: give a source or write ASSUMED.
- Synthetic data only. Never commit `.env`.
