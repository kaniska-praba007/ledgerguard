---
name: eval-harness
description: Use when building or running evaluation, datasets D1-D4, metrics, baselines, or anything that produces numbers for the deck or eval page.
---
# Evaluation (docs/12 §6, docs/14 §9)

- Datasets: D1 dev (seeded, not headline) · D2 hold-out (written by someone other than lane B, frozen Day 2 18:00) · D3 adversarial · D4 field (consented, reported separately).
- Each dataset has a manifest: item → expected passports (type, responsible party) and expected field values.
- Report per scenario and in aggregate, always as counts with n ("11/12") plus a 95% Wilson interval.
- Metrics: field accuracy (printed vs handwritten) · detection precision/recall by type · closure rate · injection success count · citation validity · unapproved L2 actions · replay-from-record determinism · re-call drift (separate) · abstention precision · rule-version correctness on date-shifted cases (NS-26).
- Baselines: LLM-only issue finding; rules on ground-truth fields (upper bound).
- Every run writes `eval/runs/<run_id>/` with inputs hash, model + prompt IDs, pack versions, results. Numbers in the deck cite a run ID.
- Never tune prompts on D2.
