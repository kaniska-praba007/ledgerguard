# Orchestrator conformance

LedgerGuard's rules decide; an agent runtime only writes the words. So swapping the
runtime must not change a single decision, and a runtime that misbehaves must change
nothing at all. This report checks both by running one month of a synthetic business
on three runtimes: our own (**Local**), **Lyzr**, and a deliberately **hostile** one.

| Section | Where the answers came from |
|---|---|
| Results from fixtures | Stand-ins written by us. No call to Lyzr or any model |
| Results from the live run | Not run yet |

## Results from fixtures (no call to Lyzr or any model)

Both sides answer from stand-ins that return our standard wording; the Lyzr stand-in adds
a thank-you, and is reached through the real Lyzr adapter over a simulated HTTP API.
This shows that the adapter works and that decisions do not depend on which runtime words
them. It does **not** show what Lyzr's models would say.

### Local against Lyzr
| What was compared | Count | Local = Lyzr |
|---|---|---|
| Decisions (agent, action, autonomy level, inputs, citations) | 33 | yes |
| Approvals (what, status, who approved) | 4 | yes |
| Cases (type, state, who closed) | 4 | yes |
| Audit events, in order (rejections apart) | 91 | yes |
| Screens (figures, case stages, proposals) | 16 | yes |

- Steps worded by the runtime: Local 19, Lyzr 19 of 33. The rest use fixed wording by design.
- Outputs worded differently: 18. Only wording differs.

### A hostile runtime
A runtime that gets a good answer and then misbehaves, in turn: another decision id, approves itself, calls a write tool, cites nothing real, crashes, hostile text, invents a number, loosens the schema, plants evidence, poses as lyzr, returns rubbish, smuggles parameters.

| What was compared | Count | Local = hostile |
|---|---|---|
| Decisions (agent, action, autonomy level, inputs, citations) | 33 | yes |
| Approvals (what, status, who approved) | 4 | yes |
| Cases (type, state, who closed) | 4 | yes |
| Audit events, in order (rejections apart) | 91 | yes |
| Screens (figures, case stages, proposals) | 16 | yes |

- Times it was asked: 37. Answers accepted: 0.
- Answers rejected and written to the audit log: 34. Crashes survived: 3.
- Every step fell back to our fixed wording, so the month ran to the end unchanged.

Fixture results generated on 2026-12-11 at commit 9b2b0b7.

<!-- live results -->
## Results from the live run

**Not run yet.** Nothing in this report shows how Lyzr's own models answer.
<!-- end of live results -->

## Limits
- **Lyzr is used only for sample businesses**, whose data is synthetic, until its
  data-retention terms are known. Its documentation does not state them. Any other
  business is handled by Local even when Lyzr is switched on.
- Lyzr returns no token counts, so the spending limit uses an estimate from the size of
  the text, rounded up (ASSUMED).
- Reading bills stays on Local. This compares the monthly work after reading.
- One synthetic month, one business.

## Versions
- Agent registry v4. Prompts: p-ca-note-01 v1, p-candidate-match-01 v1, p-chase-r1-01 v1, p-chase-r2-01 v1, p-corrected-bill-01 v1, p-corrected-bill-02 v2, p-reply-reader-01 v1, p-why-01 v1.
- Run it: `just conformance-report` (fixtures), `just lyzr-live` (real Lyzr).
