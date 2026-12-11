# Prompt library for AI coding tools

For Claude Code or Antigravity. In Antigravity, add `AGENTS.md` to the workspace rules first. Replace the `<angle brackets>`. Never paste keys, connection strings or real people's data into a prompt.

(These are prompts for building the product. The product's own prompts are in `backend/app/agents/prompts/`.)

| Prompt | Use it to |
|---|---|
| [plan-kickoff.md](plan-kickoff.md) | Plan before any code |
| [build.md](build.md) | Build an approved plan |
| [review.md](review.md) | Review a branch |
| [fix-ci.md](fix-ci.md) | Fix a failing check |
| [rebase-migration.md](rebase-migration.md) | Rebase and renumber a migration |
| [contract-change.md](contract-change.md) | Change the API contract with `types.ts` |

[day-1.md](day-1.md) is the original kickoff, kept for history.
