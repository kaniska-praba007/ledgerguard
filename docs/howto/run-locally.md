# Run locally on Windows

You need Windows 11, PowerShell 7, Python 3.13, [uv](https://docs.astral.sh/uv/), Node, Git and [just](https://just.systems/).

## First time

```
just setup
Copy-Item .env.example .env
Copy-Item web/.env.example web/.env.local
```

In `.env` set `DATABASE_URL` (your Neon `dev` branch, or `sqlite:///ledgerguard.db`), `DEMO_MODE=1` and `SUPPLIER_LINK_SECRET` (any long random string). All variables: [env.md](../reference/env.md).

```
just demo-load-dev     # migrations + sample business, into DATABASE_URL
just dev               # API, http://localhost:8000
just web               # second terminal: http://localhost:3000
```

## Windows rules

- **`uv` only** for Python, with the project's `backend/.venv`. Never `pip install` globally.
- **`python -m <tool>`**, not the `.exe` launchers in `.venv`: Application Control can block them. For example `uv run --directory backend python -m pytest -q`.
- **`npm.cmd` and `npx.cmd`**, not `npm` and `npx`: the execution policy blocks the `.ps1` shims. The `just` recipes already do this.
- A compiled module can be blocked too. That is why `sqlalchemy` is pinned below 2.1 (see `backend/pyproject.toml`).
- A `DATABASE_URL` already set in your shell beats `.env`. Check with `Get-ChildItem Env: | Where-Object Name -match 'DATABASE_URL'`.

## Test

```
just test       # SQLite, no outside calls
just lint
just test-db    # against TEST_DATABASE_URL
```

## Worktrees

One worktree per task lets two sessions work at once.

```
git fetch origin
git worktree add ../ledgerguard-<name> -b feat/<name> origin/main
cd ../ledgerguard-<name>
just setup
```

`.env` is not in Git, so each worktree needs its own: copy it over, then give it **its own test database** (below). `.env.demo` stays in one place; point at it with `just demo-load <full path to .env.demo>`.

Remove a finished one with `git worktree remove ../ledgerguard-<name>`.

## A separate Neon test branch per worktree

The Postgres tests write to and reset the database in `TEST_DATABASE_URL`. Two worktrees sharing one will break each other's runs.

1. Neon Console → the project → Branches → create a branch from `test`, named `test-<worktree>`. Turn expiry **off**.
2. Connect → pick that branch → turn **Connection pooling** off (tests need the direct string).
3. Put it in that worktree's `.env` as `TEST_DATABASE_URL`, with the scheme changed to `postgresql+psycopg://`.
4. `just db-check TEST_DATABASE_URL`, then `just db-upgrade TEST_DATABASE_URL`.

The free plan has a limit on branches per project ([services.md](../reference/services.md)), so delete a branch when its worktree goes. More: [neon-setup.md](../reference/neon-setup.md).
