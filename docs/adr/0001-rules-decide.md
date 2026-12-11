# 1. Rules decide pass or fail

Status: accepted.

**Context.** A wrong tax check costs a small business money, and a model's answer can differ between runs and cannot be audited.

**Decision.** Pass or fail comes only from code in `backend/app/rules/`, using `Decimal`, with thresholds from versioned rule packs. Models read bills and word messages. The verifier re-runs the rules itself before storing a Decision Card.

**Consequences.** The same input and pack versions give the same result, and every result names its pack version. A new check needs code or a pack, not a prompt. We never state ITC eligibility; we say "potential reconciliation issue".
