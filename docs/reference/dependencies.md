# Dependencies

Versions are in `backend/pyproject.toml` / `uv.lock` and `web/package.json` / `package-lock.json`. Before adding one, say why in the PR.

## Python (runtime)

| Package | Why |
|---|---|
| `fastapi[standard]` | The API; the `standard` extra brings the server and CLI used by `just dev` and the container |
| `sqlmodel` | Table models that are also Pydantic models |
| `sqlalchemy` (`>=2.0,<2.1`) | Database engine. Pinned below 2.1 because Windows Application Control blocked its compiled modules |
| `alembic` | Migrations |
| `psycopg[binary]` | Postgres driver |
| `python-multipart` | File uploads (FastAPI needs it for form data) |
| `jsonschema` | Validates rule packs, prompts, the agent registry and model output |
| `pyyaml` | Reads rule packs, prompts and the registry |
| `google-genai` | Gemini: bill reading and drafts |
| `openpyxl` | Reads GSTR-2B Excel files and builds reference data |
| `httpx` | Calls to Groq, OpenAI-compatible endpoints, Lyzr, Telegram and GSTIN providers |

## Python (development)

| Package | Why |
|---|---|
| `pytest` | Tests |
| `ruff` | Lint and format |

## npm (runtime)

| Package | Why |
|---|---|
| `next` | The web framework |
| `react`, `react-dom` | UI |
| `next-intl` | Translations and locale routes |
| `@base-ui/react` | Unstyled accessible components under our UI kit |
| `shadcn` | Component kit; `globals.css` imports its styles |
| `class-variance-authority` | Component style variants |
| `cn` | Class name joiner, re-exported from `src/lib/utils.ts` |
| `lucide-react` | Icons |
| `tw-animate-css` | Animation classes, imported in `globals.css` |
| `@tailwindcss/postcss` | Runs Tailwind through PostCSS (`postcss.config.mjs`) |
| `postcss` | The CSS processor that plugin runs in |
| `clsx`, `tailwind-merge` | Class name helpers. No direct import found in `src/`: candidates for removal |

## npm (development)

| Package | Why |
|---|---|
| `typescript` | Type checking (strict) |
| `tailwindcss` | Styles |
| `@tailwindcss/turbopack` | Tailwind for Turbopack. The scripts use `--webpack` and no import was found: candidate for removal |
| `eslint`, `eslint-config-next` | Lint |
| `@types/node`, `@types/react`, `@types/react-dom` | Type definitions |

`openapi-typescript` is not in `package.json`: `just types` fetches it with `npx`.
