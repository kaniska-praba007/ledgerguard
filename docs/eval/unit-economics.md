# Unit economics: model tokens and cost

What one shop might cost in model calls per month. Each figure is marked **measured**, **list price**, **calculated** or **ASSUMED**. All measurements used synthetic data.

**Short answer:** about **US$0.15 to 0.18 per shop per month** at the sample's volume at 2026 prices, about double from January 2027. Most of it is bill reading, which rests on assumed token counts, so treat the total as a rough estimate.

## Prices (list price)

`gemini-3.8-flash`, paid tier, per million tokens, read 11 December 2026 from [Google's pricing page](https://ai.google.dev/gemini-api/docs/pricing):

| | Input | Output (thinking included) |
|---|---|---|
| Through 31 Dec 2026 | $0.75 | $3.75 |
| From 1 Jan 2027 | $1.50 | $7.50 |

## Drafting steps (measured)

From `just draft-live` on 11 December 2026 ([draft-live.md](draft-live.md)): **55 steps, 28,934 tokens, 0 fell back.** The report gives one total, not input and output apart, nor per prompt.

| Per step | Tokens | Cost 2026 | Cost 2027 |
|---|---|---|---|
| Average | 526 (measured) | $0.0004 to 0.0020 (calculated) | $0.0008 to 0.0039 |

The range runs from "all input" to "all output". The model name is not in the report; `gemini-3.8-flash` is ASSUMED from the project's runs that day.

Thinking level matters: a 50-step run used 59,115 tokens before drafts were set to low thinking and 26,312 after (measured; PRs #72 and #73).

## Bill reading (ASSUMED)

No committed measurement exists. ASSUMED: 2 calls per bill (classify, extract), each 3,000 input and 1,000 output tokens. A second pass, when the reader is unsure, would add to this.

| Per bill | Tokens | Cost 2026 | Cost 2027 |
|---|---|---|---|
| ASSUMED | 6,000 in, 2,000 out | $0.012 | $0.024 |

## Per shop per month

Volume is the synthetic sample month: **12 bills** (`data/synthetic/sms-2026-11/manifest.json`) and **19 steps that ask a model for wording** ([conformance.md](conformance.md)).

| Part | Basis | Cost 2026 | Cost 2027 |
|---|---|---|---|
| 19 drafting steps (about 10,000 tokens) | measured tokens × list price | $0.007 to 0.037 | $0.015 to 0.075 |
| Reading 12 bills | ASSUMED tokens × list price | $0.14 | $0.29 |
| **Total** | estimate | **$0.15 to 0.18** | **$0.30 to 0.36** |

Not included: retries after a rejected answer, "Why?" and Ask Kaaval questions beyond those steps (each roughly one more step, ASSUMED), GSTIN lookups, hosting and database.

Through Lyzr instead, the published $0.06 a run would put 28 calls at about $1.68 (ASSUMED, not a bill; [conformance.md](conformance.md)).

## Replacing the assumptions with measurements

Every model call is stored in `model_calls` with its tokens. This page has **not** yet used that table. Run this on the database that has real traffic, in Neon's SQL editor, and replace the tables above:

```sql
select run_kind, prompt_id, model, outcome,
       count(*)                as calls,
       round(avg(tokens_in))   as avg_in,
       round(avg(tokens_out))  as avg_out,
       sum(cost_usd)           as cost_usd
from model_calls
group by 1, 2, 3, 4
order by 1, 2, 3, 4;
```

`run_kind = 'DOCUMENT'` is bill reading. `cost_usd` is filled only when both `AGENT_PRICE_*` variables are set.
