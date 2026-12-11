# 5. Practice uploads in demo mode

Status: accepted.

**Context.** Visitors should be able to upload their own file to the demo, but one upload must not change the sample month's figures for everyone.

**Decision.** In `DEMO_MODE`, a file uploaded to a sample business is read and checked like any other, duplicate check included, but no figure, case or snapshot counts it (`passports/practice.py`). The sample's own bills carry a data badge; uploads have none. A real business's uploads count.

**Consequences.** The demo's numbers stay stable. An upload cannot be used to demonstrate a change to the month.
