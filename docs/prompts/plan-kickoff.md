# Plan first

In Claude Code, switch to plan mode before pasting.

```
Read AGENTS.md and <issue or docs section>. Load the project skill for the area if there is one.
Goal: <one sentence>.
Lane: <A | B | C>. Scenarios: <NS-xx>. Requirements: <RQ-xx / K#>.

Plan only; no code yet. Read the code you would change and name the files.
Save the plan to docs/plans/<slice>-<topic>.md using docs/plans/_TEMPLATE.md:
steps with the test that proves each, contracts touched (those go in their own PR),
what is out of scope, and open questions for me.
Check it against the AGENTS.md non-negotiables. Wait for my approval.
```
