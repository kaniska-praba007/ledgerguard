# CLAUDE.md

@AGENTS.md

## Claude Code specifics
- Plan in plan mode with `/model opusplan`; save plans to `docs/plans/` before implementing.
- Run `just test` after every implementation step; use the `rules-tester` subagent for long test runs.
- Skills in `.claude/skills/` cover GST rules, rule packs, Decision Cards, passport lifecycle and eval. Load the relevant one before touching those areas.
- Keep this file short. Put detail in skills or docs.

## Commands
`just setup` · `just dev` · `just test` · `just lint` · `just fmt` · `just eval` · `just seed` · `just verify-audit` · `just types`
