# Orchestrator conformance

LedgerGuard's rules decide; an agent runtime only writes the words. So swapping the
runtime must not change a single decision, and a runtime that misbehaves must change
nothing at all. This report checks both by running one month of a synthetic business
on three runtimes: our own (**Local**), **Lyzr**, and a deliberately **hostile** one.

| Section | Where the answers came from |
|---|---|
| Results from fixtures | Stand-ins written by us. No call to Lyzr or any model |
| Results from the live run | Real calls to Lyzr |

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

Fixture results generated on 2026-12-11 at commit 0a9455c.

<!-- live results -->
## Results from the live run (real calls to Lyzr, synthetic data)

Run on 2026-12-11 at commit 000f43b. Model `gpt-4o-mini` through Lyzr's managed credential. Verdict: **passed**.

### Fixtures and live, side by side (each against Local)
| Compared with Local | Fixtures (no calls) | Live (real Lyzr) |
|---|---|---|
| Decisions (agent, action, autonomy level, inputs, citations) | identical | identical |
| Approvals (what, status, who approved) | identical | identical |
| Cases (type, state, who closed) | identical | identical |
| Audit events, in order (rejections apart) | identical | identical |
| Screens (figures, case stages, proposals) | identical | identical |
| Steps worded by the runtime, of 19 that ask for wording | 19 | 12 |
| Outputs worded differently from Local | 18 | 12 |
| Answers our checks rejected | 0 | 15 |

Local words its steps with our own standard text in both columns.

### Calls and credits
- Calls to Lyzr: **28** (27 for the month, 1 test call before it). Answers to the month's calls: HTTP 200: 27.
- Credits actually used: **not measured here.** Lyzr documents no API for reading credit use, and its answers carried only these fields: completion_tokens, module_outputs, prompt_tokens, response, total_tokens. The figure is in Lyzr Studio.
- At the published $0.06 a run, 28 calls would be about $1.68 (ASSUMED, not a bill).

### Differences in decisions, approvals or audit events
- None.

### Lyzr answers our checks rejected
- `dc-1-2026-11-chase-20261209-1`: failed check `arithmetic_recomputed`: the text must mention ₹59,000
- `dc-1-2026-11-chase-20261209-1`: failed check `arithmetic_recomputed`: the text must mention ₹59,000; number not in the case: 1
- `dc-1-2026-11-cutoff_check-20261211-2`: failed check `schema_ok`: output $: Additional properties are not allowed ('unreadable' was unexpected); output $: 'text' is a required property
- `dc-1-2026-11-cutoff_check-20261211-2`: failed check `schema_ok`: output $: Additional properties are not allowed ('unreadable' was unexpected); output $: 'text' is a required property
- `dc-1-2026-11-gov_list-20261214-3`: failed check `arithmetic_recomputed`: the text must mention S-212; the text must mention ₹1,200
- `dc-1-2026-11-gov_list-20261214-3`: failed check `arithmetic_recomputed`: the text must mention S-212; the text must mention ₹1,200
- `dc-1-2026-11-ims_check-20261208-3-why-ta`: failed check `arithmetic_recomputed`: unknown Latin word or name: processed; unknown Latin word or name: bill; unknown Latin word or name: number; unknown Latin word or name: in; unknown Latin word or name: accordance; unknown Latin word or name: with; unknown Latin word or name: the; unknown Latin word or name: rule; unknown Latin word or name: reference; unknown Latin word or name: This; unknown Latin word or name: step; unknown Latin word or name: was; unknown Latin word or name: taken; unknown Latin word or name: to; unknown Latin word or name: ensure; unknown Latin word or name: compliance; unknown Latin word or name: with; unknown Latin word or name: the; unknown Latin word or name: established; unknown Latin word or name: guidelines
- `dc-1-2026-11-ims_check-20261208-4-why-ta`: failed check `linter_ok`: banned wording (சட்ட) in: "மானிடரின் தவிர்க்க முடியாத சட்டப்புள்ளி 'gst.tolerances v4' இல் அடிப்படையாக கொண்டு, கட்டணத்தை உறுதிப்படுத்த கோரிய இவரின் அனுமதி பிடிக்கப்பட்டது. இந்த கட்டணச் செய்திதரையே (A-117) படியாகக் கவனம் செலுத்தியமைக்கு, விவரங்களில் வழிமுறைகளை பின்பற்றப்பட்டது."
- `dc-1-2026-11-ims_check-20261208-4-why-ta`: failed check `linter_ok`: the text is not in the recipient's language (ta)
- `dc-1-2026-11-chase-20261209-2-why-ta`: failed check `arithmetic_recomputed`: unknown Latin word or name: tolerances
- `dc-1-2026-11-chase-20261209-2-why-ta`: failed check `arithmetic_recomputed`: unknown Latin word or name: has; unknown Latin word or name: processed; unknown Latin word or name: bill; unknown Latin word or name: number; unknown Latin word or name: according; unknown Latin word or name: to; unknown Latin word or name: the; unknown Latin word or name: guidelines; unknown Latin word or name: provided; unknown Latin word or name: in; unknown Latin word or name: rule; unknown Latin word or name: reference; unknown Latin word or name: This; unknown Latin word or name: step; unknown Latin word or name: was; unknown Latin word or name: necessary; unknown Latin word or name: to; unknown Latin word or name: ensure; unknown Latin word or name: compliance; unknown Latin word or name: with; unknown Latin word or name: the; unknown Latin word or name: established; unknown Latin word or name: standards
- `dc-1-2026-11-cutoff_check-20261211-1-why-ta`: failed check `linter_ok`: the text is not in the recipient's language (ta)
- `dc-1-2026-11-cutoff_check-20261211-1-why-ta`: failed check `schema_ok`: output $: Additional properties are not allowed ('unreadable' was unexpected); output $: 'text' is a required property
- `dc-1-2026-11-import_check-20270114-a4-1`: failed check `arithmetic_recomputed`: the text must mention S-231; the text must mention ₹900
- `dc-1-2026-11-import_check-20270114-a4-1`: failed check `arithmetic_recomputed`: the text must mention S-231; the text must mention ₹900

Steps that fell back to our fixed wording on live Lyzr: 7 (`dc-1-2026-11-chase-20261209-1`, `dc-1-2026-11-chase-20261209-2-why-ta`, `dc-1-2026-11-cutoff_check-20261211-1-why-ta`, `dc-1-2026-11-cutoff_check-20261211-2`, `dc-1-2026-11-gov_list-20261214-3`, `dc-1-2026-11-import_check-20270114-a4-1`, `dc-1-2026-11-ims_check-20261208-4-why-ta`).
<!-- end of live results -->

## Limits
- **Lyzr is used only for sample businesses**, whose data is synthetic, until its
  data-retention terms are known. Its documentation does not state them. Any other
  business is handled by Local even when Lyzr is switched on.
- For the spending limit, each Lyzr call counts as the larger of the tokens Lyzr
  reports and an estimate from the size of the text, rounded up (ASSUMED). Lyzr's
  documentation does not mention the reported counts.
- Reading bills stays on Local. This compares the monthly work after reading.
- One synthetic month, one business.

## Versions
- Agent registry v4. Prompts: p-ca-note-01 v1, p-candidate-match-01 v1, p-chase-r1-01 v1, p-chase-r2-01 v1, p-corrected-bill-01 v1, p-corrected-bill-02 v2, p-reply-reader-01 v1, p-why-01 v1.
- Run it: `just conformance-report` (fixtures), `just lyzr-live` (real Lyzr).
