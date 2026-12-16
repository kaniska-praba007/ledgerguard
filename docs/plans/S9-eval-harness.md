# S9-eval-harness plan

Lane: B (eval) · Issue: none yet · Author: Claude test session, for the team · Date: 16 Dec 2026

## Goal
Produce honest, reproducible numbers for the submission deck. Round 1 promised "extraction accuracy, precision and recall of discrepancy detection, the share of seeded issues taken to a reviewable resolution, and time against a manual baseline… measured results only". Each number cites an `eval/runs/<run_id>/`.

## What exists today
- `just eval` points at `backend/eval/run.py`, which does not exist yet; `eval/` holds only `.gitkeep`.
- Ground truth by construction: `data/synthetic/d1` (12 bills) and `d1-hosur` (13) manifests list each bill's fields, line items and `expected_rules`. Both say **"development only; not for evaluation"**, and they use the **same 12 scenario recipes**, so together they are one dev set, not two.
- `tests/test_s1_recorded_d1.py` already does the end-to-end path for 3 bills with recorded model answers: DocumentAgent → run_rules → compare with the manifest.
- No D2 (hold-out) and no D3 (adversarial) exist.

## Scenarios and requirements covered
docs/12 §6 metrics: extraction field accuracy, detection precision/recall by type, closure, time. The eval-harness skill: counts with n + 95% Wilson interval, a run folder per run.

## Contracts touched
None. New code only under `backend/eval/` and `eval/runs/`.

## Steps (today, before 3 PM)
1. **`backend/eval/run.py`** (`just eval --set D1 --mode gt|recorded|live`)
   - `gt`: rules on **ground-truth fields** from the manifest (the upper bound, no model). Duplicate check against earlier bills in the list (manifest `duplicate_basis`).
   - `recorded`: replays model answers saved under `eval/runs/<id>/answers/`, so it's deterministic.
   - `live`: real DocumentAgent with the configured model (keys from `.env`, inside the cost cap), saving each answer so the run can be replayed.
   - Metrics: field exact-match per field (normalised: amounts as Decimal, dates ISO, GSTIN upper); classification accuracy (invoice / credit note / bill of supply / not-a-bill); per-rule-check agreement; **detection** = expected FAIL/WARN outcomes found (recall) and FAILs raised that the manifest doesn't expect (precision), by rule type; Wilson 95% intervals.
   - Writes `eval/runs/<run_id>/run.json` (input file hashes, model + prompt IDs, pack versions, eval day) and `results.md` (deck-ready table).
   - Test: `tests/test_s9_eval_gt.py`: `gt` mode on D1 matches every manifest outcome.
2. **D2-AGENT hold-out (built 16 Dec)**: 15 bills in `data/synthetic/d2-agent/`, written by a separate AI agent that was **not given the rules code, rule packs or the D1 recipes**. It used its own GST knowledge: 5 clean bills, 9 with one seeded problem (8 types), and 1 prompt-injection bill. The PDFs are rendered from the HTML. **Deck label: "independent hold-out written by a separate AI agent without access to our rules; not human-authored".** The planned human-written D2 is still to do.
3. **Run on Windows** (needs keys): `just eval D2-AGENT live`, then `just eval D1 live`. Commit the run folders (synthetic data only).
4. **Time trial** (team, about 40 min): 2 people each reconcile 12 bills + the 2B file by hand (sheet + calculator) and with the tool, timed. Report raw minutes per person, not a percentage.
5. **Deck slide**: one table per set. Field accuracy n/N; detection recall and precision n/N [Wilson 95%]; the misses listed by name; the time trial raw minutes; footnote "synthetic, generator-seeded; D2 hold-out not built".

## Out of scope today
D2 authored from scratch, D3 adversarial set (prompt injection etc.), handwritten bills, the LLM-only baseline, closure-rate scoring of drafts. Put them on the roadmap slide as "next".

## Risks / open questions
- The model may answer differently on each call. Report live runs as one run with its ID; replay determinism comes from `recorded`.
- gen-bills PDFs need headless Edge (Windows). The HTML also works as model input if the PDF step fails.
- Small n (12–25 bills, ~10 seeded issues each): intervals will be wide. Show them anyway.
- The 0457 GSTR-2B gap and the IMS tiles record are matching scenarios, not bill rules. Evaluate them separately (2B matcher on the sample month) or leave them out of detection numbers.

## First results (gt mode, 16 Dec)
- D1 and D1-HOSUR: every check matches the manifest. This is expected, because the generator and the rules come from the same lane, so it is a regression check, not evidence.
- D2-AGENT: 8/9 seeded issues caught, 0 wrong FAILs. The miss is d2a-008, cement at 28%: TAX_RATE came back "not confirmed" instead of FAIL.
- Cause: `gst.tax_rates_demo` v3 lists 10 HSN keys (mostly 4-digit), and `tax_rate.py` looks a code up by **exact match**. So 0 of the 52 lines (6/8-digit codes) match, and every bill gets "rate not confirmed". With heading-prefix matching, 15/52 would. That is a rules change (lane B), so it waits for approval before any edit.
