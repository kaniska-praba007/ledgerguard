# 6. Lyzr is limited to sample data

Status: accepted, until Lyzr's data terms are known.

**Context.** The Lyzr documentation we read on 11 December 2026 says nothing about how long inputs are kept or whether they are used for training.

**Decision.** `LyzrRuntime` is marked `sample_only`. For any other business `runtime_for` swaps in the local runtime. Bill reading stays local even for sample businesses.

**Consequences.** No real business's data reaches Lyzr, whatever `AGENT_RUNTIME` says. Revisit when the terms are written down.
