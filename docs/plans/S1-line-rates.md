# S1-line-rates plan

Lane: A and B · Issue: #3 · Author: kaniska-praba007 · Date: 2026-12-07

## Goal
Clean D1 bills pass all rules on live extraction, and the seeded rate error says what is wrong (decided by the owner after the first live run).

## Scenarios and requirements covered
RQ-04, RQ-05, RQ-06, NS-21, NS-26.

## Contracts touched
Line items gain `cgst_rate`, `sgst_rate`, `igst_rate` (PR #37, merged first).

## Steps
1. MISSING_FIELD: with line items, `hsn_code`, `description` and a rate are required on every line; lines are named. A flat `tax_rate` covers the lines only when no line prints its own. Test: `test_s1_rule_missing_field.py`.
2. TAX_RATE: per line and head, printed rate vs pack rate, and amount vs taxable value x printed rate, each with its own message. With no printed rate, amount vs pack rate as before. TAX_TYPE: nothing charged (all 0.00) is UNCERTAIN, as for no amounts (#34 decides bill of supply). Test: rule tests.
3. Extraction: `p-extract-02` and `p-extract-escalate-02` (uncharged tax head = "0.00", high confidence); `reverse_charge` normalised to Y/N. Test: document agent tests, including no second pass for confidently absent heads.
4. Generator and manifest to the new contract; same seed; HTML unchanged.
5. Re-record d1-001, d1-004, d1-008; a replay test holds their rule outcomes to the manifest.

## Out of scope
Adding rates to the second-pass fields (docs/14 §8 owner decision: money, GSTIN, HSN). Issue #34.

## Risks / open questions
- A real bill that prints rates in a form the prompt does not cover (for example one combined GST % column) is untested.
