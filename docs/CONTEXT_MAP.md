# LedgerGuard context map

Read this first (5 minutes). It points to the docs; it does not replace them. Written 12 Dec 2026, from `origin/main` at `c487c2a`. Prototype submission: **15 Dec 2026** (check the exact time); the demo must be live on the real API by **Mon 14 Dec, 12:00** (`docs/plans/S3-frontend-app.md`). Anything not confirmed in code or tests is marked **UNVERIFIED**.

Not present in the repo: `CHANGELOG.md`, `vercel.json`, any Vercel config file (Vercel settings live in its dashboard). Facts from the owner (Vercel, Telegram, Render variables) are marked "reported by the owner".

## 1. Problem & Solution in Plain English

**Who and what.** A micro-enterprise owner (the hero is Ramesh, a hardware shop in Hosur) can claim GST credit only if his suppliers file on time; one late supplier locks up money he has already paid in tax. His bookkeeper and his CA find out days later, by hand (`docs/research/00-summary.md`).

**What it does, end to end** (`docs/demo/storyboard.md`):
1. The owner sends a bill photo on Telegram. Kaaval reads it with AI; rules check it (GSTIN, arithmetic, tax type, rate, duplicates, missing fields).
2. Kaaval finds the bill whose credit is stuck and drafts a message in the supplier's language. The owner approves it, and it opens in his own WhatsApp.
3. The supplier answers on a link page, with no account. That is recorded as evidence only; the case closes when the government record shows the fix.
4. On the 14th the government list is imported. Kaaval matches what it can and asks the owner two questions.
5. The CA decides the open question, with the evidence, and signs off. The owner's four numbers update.

**Pitch:** "Your GST credit, chased and closed, in your language." (`docs/research/08-product-definition.md`). It prepares and flags; it never files.

## 2. Current System Architecture & Live Wiring

```
Web (Vercel, web/)  ──┐
Telegram bot ─────────┼─► API (Render, Docker, backend/ FastAPI) ─► Postgres (Neon; demo / dev / test branches)
WhatsApp: wa.me link  │        │
(opened by the owner) │        └─► Gemini (reads bills, words drafts) · Groq / OpenAI-compatible (fallbacks)
                      │            Lyzr (optional runtime, sample data only) · GSTIN: offline default,
                      │            Sandbox / gstinapi.in only if keyed · Sarvam: NOT in code
```

- **Rules and money math:** `backend/app/rules/`, thresholds as data in `rulepacks/` (`docs/howto/add-rule-pack.md`).
- **Agents:** orchestrator, verifier, budget and kill switch in `backend/app/agents/`; registry (`GET /api/agents`); prompt library in `backend/app/agents/prompts/` (`docs/prompts/README.md`); the runtime port with Local and Lyzr in `backend/app/runtime/`. Every guardrail sits outside the runtime (`docs/adr/0002-runtime-port.md`).
- **Audit chain:** `backend/app/audit/`, checked by `just verify-audit` and `GET /api/audit/verify`.
- **Route groups** (`backend/app/main.py`): documents and passport stubs (`api/routes.py`), story and agents (`api/story_routes.py`), `ask_routes.py`, `channel_routes.py`, `gstin_routes.py`, `audit_routes.py`, `health_routes.py`. Full list: `docs/backend/api.md`.
- **Migrations:** `0001_initial_schema` · `0002_reconcile` · `0003_figures_sample` · `0004_agent_layer` · `0005_learned_rules` · `0006_gstin_lookups` · `0007_channels` (`backend/alembic/versions/`).
- **Deploy:** `render.yaml` (Docker, free plan, Singapore, `branch: main`, `autoDeployTrigger: checksPass`; migrations run at container start, `Dockerfile`). CI: `.github/workflows/ci.yml` (backend, docker, web). `keep-warm.yml` is manual only; its cron is commented out.

| Endpoint | URL / path | Status |
|---|---|---|
| API base (Render) | `https://ledgerguard-api-q81c.onrender.com` (from `docs/handoff/frontend-team.md`) | `/health` answered 200 on 12 Dec |
| Interactive docs | `/docs`, `/openapi.json` | `/docs` answered 200 (Swagger UI) on 12 Dec |
| Health | `/health`, `/health/deep` (database, schema, settings) | `/health/deep` answered 200 on 12 Dec: database true, migrations 0007 at head, kill switch off, demo mode on, runtime `local` |
| Telegram webhook | `POST /api/channels/telegram/webhook` (`backend/app/api/channel_routes.py`, `docs/howto/telegram-webhook.md`) | Registered (`getWebhookInfo` returned this path); the bot answered `/numbers /needs /why /ask /day` and uploads on a real phone on 11 Dec (reported by the owner) |
| Web (Vercel) | `https://ledgerguard-ai-mu.vercel.app`; Root Directory `web`, deploys `main`; production still has `NEXT_PUBLIC_USE_MOCK=true` (reported by the owner) |

**Environment variable names** (never values; `docs/reference/env.md`, `render.yaml`):

| Where | Required | Optional |
|---|---|---|
| Render | `DATABASE_URL`, `SUPPLIER_LINK_SECRET`, `CORS_ALLOWED_ORIGINS` (must hold the Vercel origin) | `MIGRATION_DATABASE_URL`, `DEMO_MODE`, `GEMINI_API_KEY` + `GEMINI_MODEL_EXTRACT` + `GEMINI_MODEL_ESCALATE` (without them bills are not read), `GEMINI_MODEL_TEXT`, `GROQ_API_KEY`, `GROQ_MODEL`, `AGENT_LIVE_DRAFT_LANGS`, `AGENT_KILL_SWITCH`, `AGENT_DAILY_COST_CAP_USD`, `AGENT_RUN_TOKEN`, `AGENT_RUNTIME`, `LYZR_*`, `GSTIN_*`, `RATE_LIMIT_*`. Telegram needs all three or is off: `TELEGRAM_BOT_TOKEN`, `TELEGRAM_WEBHOOK_SECRET`, `TELEGRAM_BOT_USERNAME` (all three are set on Render, reported by the owner) |
| Vercel | `NEXT_PUBLIC_API_URL` | `NEXT_PUBLIC_USE_MOCK`, `NEXT_PUBLIC_DEMO_PERSON_ID`, `NEXT_PUBLIC_DEMO_CLIENT_ID` |
| GitHub Actions | none for CI | repository variable `RENDER_URL` (keep-warm) |

## 3. Feature Status Audit

"Tested" means a test file exists and CI was green on `main` (`c487c2a`). I did not run the tests. "On Render" is inferred from `render.yaml` deploying `main`; only `/health` was checked live.

| LIVE & TESTED | PARTIAL / STUBBED | BACKLOG / NOT BUILT |
|---|---|---|
| Bill upload, reading, six rule checks, Decision Cards: `test_s0_documents.py`, `test_s1_pipeline.py`, `test_s1_rule_*.py` | Web owner, CA and bookkeeper screens: mock fixtures only (below) | Ask Kaaval screen in web (F-05) |
| Hash-chained audit and verify: `test_s0_audit_chain.py`, `test_s2_audit_verify.py` | Gemini reading: needs `GEMINI_*` set on Render (UNVERIFIED, owner to confirm) | Web uploads on the live API (F-07) |
| Imports, reconcile, the four numbers and trace: `test_s2_imports.py`, `test_s2_reconcile.py`, `test_s2_figures.py` | Tamil, Kannada, Hindi model drafts: fixed templates until native review (B-02) | Bookkeeper desk on API (F-09) |
| Snapshot (matches the mock on six dates): `test_s2_snapshot_matches_mock.py`, `test_s2_read_api.py` | `GET /passports*`: answer 501 (`api/routes.py`) | Onboarding, settings, agents, audit screens (F-11 to F-16) |
| Actions (approve, skip, sign off): `test_s2_actions.py` | GSTIN lookup: offline by default; no real-key call made (B-16) | Voice, Sarvam (B-04, F-19, F-20): not in code |
| Five agents, monthly loop, kill switch, cost cap: `test_s2_loop.py`, `test_s2_agent_platform.py` | Lyzr runtime: sample data only, optional (`test_s3_lyzr.py`) | WhatsApp Cloud API send and replies (B-05, F-21) |
| Learning: rule proposed, applied, Undo: `test_s2_learning.py`, `test_s2_demo_learning.py` | Date stepper and reset: API done (`DEMO_MODE`), web not wired (F-17) | Real sign-in (B-19); today a header names the person |
| Supplier link and reply API: `test_s2_actions.py` | Supplier page `/s/[token]`: no web route yet (F-08) | Scheduled daily agent tick (B-12) |
| Ask Kaaval API and refusal: `test_s3_ask.py` | Connect Telegram card: API done, web card missing (F-13) | GSP / real GSTR-2B data (B-18) |
| Telegram bot: `/numbers /needs /bills /why /ask /lang /day /stop`, uploads, approval buttons: `test_s3_telegram.py` | | |
| Practice uploads in demo mode: `test_s3_practice_uploads.py` | | |

**The production web app still runs in mock mode** until the Prototype issues (#80 to #89) land. Mock-only screens today: the whole owner area (`/khata`, `/activity`, `/capture`, `/case/[caseId]`, `/send`, `/why`, `/closed`), the CA area (`/ca`, `/ca/passport/[id]`) and `/desk`. Their layouts wrap everything in `MockGate` (`web/src/components/story/{OwnerShell,DeskShell}.tsx`). Without `NEXT_PUBLIC_USE_MOCK=true` they show a "mock only" notice. Not gated, and calling the API: `/bills`, `/bills/[id]`, `/upload` (`web/src/lib/api/documents.ts`).

## 4. Branch & Build Reality Check

- **`origin/main`:** `c487c2a` docs: full app plan (S3) and issues backlog (#79) · `5400713` docs: backend guide, how-tos, reference, ADRs (#78) · `75c4ea9` S3(A): practice uploads in demo mode (#77). CI is green on all three.
- **Deploys:** Render builds `main` after CI (`render.yaml`), but a `buildFilter` skips web and docs-only changes. Vercel deploys `main` with Root Directory `web` (reported by the owner; no config file in the repo).
- **Open PRs:** none (`gh pr list`). **Worktrees:** `ledgerguard` (main), `ledgerguard-docs` (this PR), `ledgerguard-s2` (`docs/app-plan-and-backlog`, at `6b7e28c`; its content merged as #79, so safe to ignore), `ledgerguard-s9` (`fix/S3-practice-uploads`, merged as #77, safe to ignore), `ledgerguard-web` (`feat/mock-v3-p3` at `a3fabc0`; the handoff says P1 to P3 are live, so safe to ignore). The other ~60 local and remote `feat/*` and `fix/*` branches are not checked (**UNVERIFIED**; housekeeping will check them).
- **Must merge before 15 Dec:** the ten Prototype issues, #80 to #89 (F-01 swap, F-02, F-03, F-04, F-06, F-08, F-10, F-13, F-17, F-18). Everything else is safe to defer. F-24 (Talk to Kaaval) is planned only: no issue exists yet, so don't rely on it.

| | Mock mode (`NEXT_PUBLIC_USE_MOCK=true`) | Live mode (default) |
|---|---|---|
| Works | All owner, CA and bookkeeper screens, from fixtures | `/bills`, `/upload` only |
| Swap | `web/src/lib/story/repo.ts` reads fixtures from `lib/mock/`; `MockGate` lets screens through | The same hooks should call `GET …/snapshot` and `POST …/actions` (F-01); `MockGate` is removed last (F-18) |

`web/src/lib/env.ts` treats anything other than `"true"` as live. **Demo-ready today: mock mode for web screens**, since live mode shows the notice on every story screen. It must be labelled "mock" on screen. For anything real, use Telegram.

## 5. Safe 90-Second Demo & Minimal Frontend Tasks

**Happy path** (only LIVE & TESTED features; follows `docs/demo/storyboard.md`; reset the sample, wake Render and link Telegram first; the bot answered on a real phone on 11 Dec, but this exact path is UNVERIFIED until rehearsed):

| Sec | Channel | Step |
|---|---|---|
| 0–15 | Telegram | Send `/numbers`: the four numbers (₹90,600 / ₹59,000 / ₹9,000 / ₹31,600 on 14 Dec, per the storyboard checklist). Say the sample is synthetic |
| 15–30 | Telegram | `/day 9 Dec`, then `/needs`: the chase for bill 0457, drafted in Kannada with a plain-language line |
| 30–45 | Telegram | Tap approve: the bot replies with a `wa.me` link and a "sent" button (`backend/app/channels/bot.py`). Show the recorded name and time |
| 45–60 | Telegram | Send a bill photo: it is read, six checks run. Send it again: "already uploaded" |
| 60–75 | Telegram | `/why 0457`: the deciding rule in plain words |
| 75–90 | Telegram | `/ask how much do I pay this month?` (answer with facts underneath), then `/ask can I claim this credit?` (politely refused, ask your CA) |

Web screens are mock-only today, so they are not part of this path. A web step, only if labelled mock, is the khata page.

**WhatsApp scope.** Exists: a `wa.me` click-to-chat link built from the approved draft, opened by the owner from his own WhatsApp (`bot.py`, `docs/reference/services.md`). Does not exist: Cloud API sending, replies, consent (B-05, F-21). Keep it out of the live path; show the link, never claim delivery.

**Minimal frontend checklist** (no new backend logic):
1. **#80 F-01** swap foundation; everything else waits on it.
2. **#82 F-02** khata with its "Why?"; storyboard scenes 1 and 6.
3. **#85 F-03 and #86 F-04** "What needs me" and approvals that write to the API.
4. **#81 F-08** supplier page `/s/[token]`; independent of F-01, so start now.
5. **#84 F-13** Connect Telegram card, so judges can link the bot. Then #89 F-18 to go live.

## 6. Rules Every Contributor Must Follow (`AGENTS.md`)

- Rules decide pass or fail, never an LLM. Money is `Decimal` in `backend/app/rules/`.
- A person approves (recorded user and time) before anything external or books-affecting. Filing, eligibility conclusions and changing an original amount are impossible by design.
- Originals are immutable, stored with SHA-256. Corrections are new evidence.
- Synthetic data only; mocks and simulations are labelled. No invented numbers: give a source or write ASSUMED.
- **Never say "blocked" or state ITC eligibility.** Say "potential reconciliation issue" and "held for the CA's decision".
- Thresholds, rates and banned phrases live in `rulepacks/`, never in code. Uncertain rules are marked UNVERIFIED with the source that would settle them.
- **Contract drift:** `backend/tests/test_s2_contract.py` compares `web/src/lib/story/types.ts` with `backend/app/api/models/story.py`. Contract changes go in their own PR with both updated (`CONTRIBUTING.md`). A new route needs a row in `docs/permissions.md`.
- Every agent step outputs a Decision Card that the verifier checks. Never read or print `.env`; use `uv`, never global `pip`.
- Branch from `origin/main`, never force-push, squash merge after green CI. Commits look like `S2(B): …`.

## 7. Where to Start

| Role | First issue | Read | Run |
|---|---|---|---|
| Person 1 | #80 F-01, merged by Sat 14:00; then F-02, F-03, F-04, F-18 | `docs/issues-backlog.md` (Person 1), `docs/plans/S3-frontend-app.md` §4, `docs/handoff/frontend-team.md` | `just setup`, `just dev`, `just web`, `just test`, `just lint` |
| Person 2 | #81 F-08 (no dependency), then F-17, F-13, F-10, F-06 | `docs/issues-backlog.md` (Person 2), `docs/demo/storyboard.md` | the same; `just demo-load-dev` for sample data |
| Repo owner | Fix contract gaps the swap exposes, the same day; own `render.yaml` settings and env | `CONTRIBUTING.md`, `docs/runbook.md`, `docs/howto/deploy.md` | `just verify-audit`, `just smoke-live <api>` |

Get a PR merged (`CONTRIBUTING.md`): branch from the latest `origin/main`, with a plan in `docs/plans/` for non-trivial work; run `just test` and `just lint`; check the Vercel preview on a phone; open the PR naming the issue. CI needs `backend`, `docker` and `web` green. Squash merge only, and AI tools ask before merging. Local setup: `docs/howto/run-locally.md`.

## 8. Glossary

| Term | Plain English |
|---|---|
| GSTR-1 | The supplier's monthly sales return. Their bills reach you through it |
| GSTR-2B | The government's fixed monthly list of purchase credit available to you. A bill not in it can't be claimed that month |
| IMS | The Invoice Management System: you accept or reject supplier bills. Silence counts as accepted on the 14th (`docs/research/00-summary.md`) |
| ITC | Input tax credit: GST you paid on purchases that you may set against what you owe. We never say whether it is allowed |
| GSTIN | A business's 15-character GST number. The last character is a checksum |
| HSN | The goods or service code that decides the tax rate |
| QRMP | A scheme where small filers file quarterly and pay monthly. A roadmap persona only |
| Decision Card | The record of one agent step: input, rule, result, who approved. Checked by the verifier (`schemas/decision_card.schema.json`) |
| Passport | The Compliance Exception Passport: one case tracked to human sign-off. The owner never sees the word; it is the CA's evidence view |
| L0–L3 | Autonomy levels. L2 needs a recorded human OK before anything leaves. L3 (filing, ITC conclusions) can't happen (`docs/adr/0003-autonomy-levels.md`) |
| Khata | The ledger. Here, the owner's home page of four numbers |
| Kaaval | The assistant (Kanakku Kaaval, "accounts guard") |
| Sample data | The synthetic business Sri Murugan Stores & Hardwares. Everything is labelled sample |
