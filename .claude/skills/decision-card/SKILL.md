---
name: decision-card
description: Use when building or changing any agent, the AgentRuntime port, the verifier, autonomy levels, prompts, or the "Why?" explanation of an agent step.
---
# Decision Cards and autonomy (docs/14 §6–7)

- `AgentRuntime` has three methods: `run_document`, `run_exception`, `run_resolution`. Each returns a Decision Card matching `schemas/decision_card.schema.json`. Nothing else.
- The local runtime is the default and the one tests run against. The Lyzr adapter must produce cards with the same actions on the D1 sample (RQ-17).
- Verifier, in order: schema valid → action in allowed set for the passport state → every cited evidence/rule ID exists → every number in claims recomputes from rule results → linter passes (banned phrases from the `gst.banned_phrases` pack). Any failure: reject, no state change, log (NS-32).
- Autonomy: L0 read/analyse and L1 internal reversible writes run directly. L2 (supplier message, override, sign-off, simulated filing) is enforced in the tool layer: without an approval record the tool raises. L3 does not exist as a tool.
- Explanations shown to users are generated from the card, never from free-text model reasoning.
- Hypothesis scores are shown as a ranking, not as percentages, until calibrated.
- Pin model name and prompt ID on every card. Store raw model output for replay-from-record.
