# 2. A runtime port, with guardrails outside it

Status: accepted.

**Context.** We want to swap orchestrators (our own, Lyzr) without trusting any of them.

**Decision.** Agents run behind `AgentRuntime`. A runtime gets copies of one task and read-only tools: no database, no write tool. The kill switch, budget, verifier, autonomy policy, fallback wording and audit log live in `agents/orchestrator.py`. The stored card is built from our task, not taken from the runtime.

**Consequences.** A broken or hostile runtime changes wording at most; [the conformance report](../eval/conformance.md) tests this. A runtime cannot plan new actions on its own, which we accept.
