# 3. Autonomy levels L0 to L3

Status: accepted.

**Decision.** Every action has a level, fixed in code (`agents/policy.py`).

| Level | What | Who decides |
|---|---|---|
| L0 | Inform | The agent |
| L1 | Internal and reversible: open a case, ask a person, remind | The agent |
| L2 | Leaves the app or changes the books: the agent only drafts | A person, with name and time recorded |
| L3 | Filing, ITC-eligibility conclusions, changing an original amount | Nobody: there is no action, tool or level for it |

**Consequences.** L3 is impossible by design, not by instruction. The kill switch holds everything at L0. LedgerGuard never sends a supplier message itself.
