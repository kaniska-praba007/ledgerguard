# LedgerGuard AI: start here

Tech4Bharat 2026 · Problem 3.1 · prototype round.
**3 days to build, 4 days with users.** The plan is `docs/BUILD_PLAN.md`; this file is how to start.

## Where things live

| You want | Open |
| --- | --- |
| What we build, slice by slice, day by day | `docs/BUILD_PLAN.md` |
| Why: gaps, ideas, eval design, demo script, field questions | `docs/12-planning-review.md` |
| Scenarios (NS-) and requirements (RQ-, K-) with acceptance criteria | `docs/13-scenarios-and-requirements-addendum.md` |
| Rule packs, Decision Cards, autonomy levels | `docs/14-regulatory-agility-and-decision-contract.md` |
| Rules every AI tool follows | `AGENTS.md` (Claude Code reads it via `CLAUDE.md`; add it to Antigravity's rules) |
| First prompts for each lane | `docs/prompts/day-1.md` |
| A feature plan before coding | `docs/plans/_TEMPLATE.md` → save as `docs/plans/<slice>-<topic>.md` |

## Lanes

| Lane | Owns | Tool | Folders |
| --- | --- | --- | --- |
| A: agents and runtime | Runtime port, Decision Cards, extraction, resolution agent, voice, Lyzr adapter, Telegram | Claude Code | `backend/app/agents/`, `backend/app/runtime/`, `backend/app/channels/` |
| B: rules, data, eval | Rule packs, rules engine, matching, passport state machine, autonomy layer, audit chain, synthetic data, eval | Claude Code | `backend/app/rules/`, `backend/app/passports/`, `rulepacks/`, `data/`, `eval/` |
| C: frontend and deploy | Owner PWA, accountant console, "Why?" panel, i18n, deploys, demo video | Antigravity | `web/`, `.github/`, deploy config |

Write your names here: A = ______ · B = ______ · C = ______

## Day 0 (today): about 2 hours, in this order

**Everyone**
- [ ] Claude Code installed and signed in to Pro (`claude --version`; no `ANTHROPIC_API_KEY` set). C also sets up Antigravity.
- [ ] Read `docs/BUILD_PLAN.md` (10 min) and your lane's rows.

**One person (repo owner)**
- [ ] `gh repo create ledgerguard --private --clone` into `C:\dev`, copy this kit in, commit, push.
- [ ] Add the other two as collaborators. Protect `main`: PR + 1 approval + CI green, squash merge only.
- [ ] `pwsh scripts/create-issues.ps1` creates labels and the S0–S9 issues on GitHub.
- [ ] Create a GitHub Project board (Todo / Doing / Review / Done) and add the issues.

**Accounts and keys** (split them up; names go in `.env.example`, values only in your own `.env`)
- [ ] Gemini API key in AI Studio, with a budget alert on the credits
- [ ] Neon (or Supabase) Postgres: one dev DB, one demo DB
- [ ] Sarvam (translation, TTS, STT)
- [ ] Lyzr API key (check the real cost per agent run in the dashboard)
- [ ] Telegram bot via @BotFather (Day 4, but create it now)
- [ ] Vercel for `web/`; Render / Railway / HF Spaces for `backend/`
- [ ] Groq key (backup only)

**Outside the code**
- [ ] Confirm the submission deadline and required deliverables on the hackathon platform; fix dates in `docs/BUILD_PLAN.md`.
- [ ] Book Day 4 sessions: 3–5 owners, 1–2 accountants, 1–2 suppliers. Ask one accountant to review rule packs on Day 4.
- [ ] Decide who writes the D2 hold-out set (A or C, not B). It is frozen Day 2 at 6pm.

## Daily loop

1. **10:00 standup** (10 min): what merged, what's blocked, any contract change.
2. **Plan with Opus.** In Claude Code: `/model opusplan`, Shift+Tab to plan mode, give the slice issue. Save the plan as `docs/plans/<slice>-<topic>.md` and commit it.
3. **Build with Sonnet.** `/clear`, then "Implement `docs/plans/<file>` step by step; run `just test` after each step."
4. **PR per issue**, merged the same day. B's contract and schema PRs merge first each morning; A and C rebase.
5. **21:00 standup**: update the board, confirm tomorrow's exit check from `BUILD_PLAN.md`.

**Claude limits:** `/clear` between tasks · plans live in files, not chat · let the `rules-tester` subagent (Haiku) run tests · stagger 5-hour windows across the team · use Antigravity for UI work.

## Definition of done for every PR
- Tests for anything in `backend/app/rules/` or `backend/app/passports/`, including one failing and one passing case.
- No regulatory value in code; it belongs in `rulepacks/`.
- Scenario IDs (NS-xx) named in the PR description; CI green.
