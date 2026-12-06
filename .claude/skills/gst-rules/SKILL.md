---
name: gst-rules
description: Use when writing or changing GST validation rules, GSTIN checks, tax arithmetic, 2B/IMS matching or timing logic in backend/app/rules.
---
# GST rules

- Every rule is a pure function: `(inputs, packs) -> RuleResult(rule_id, status, expected, actual, evidence_refs, pack_refs)`.
- `status` is one of PASS, FAIL, UNCERTAIN. Pack refs record pack ID + version used.
- Values come from `rulepacks/` only. If a value isn't in a pack, add it to a pack; don't hard-code it.
- GSTIN: 15 chars = 2-digit state code + PAN (10) + entity char + 'Z' default + check char. Check-digit algorithm is UNVERIFIED; test against real public GSTINs before marking the pack VERIFIED.
- Tax type: same state codes for supplier and buyer → CGST + SGST; different → IGST. Mismatch = FAIL "wrong tax type", routed to accountant.
- Arithmetic: per line and total, `Decimal`, tolerance from `gst.tolerances` pack (DESIGN_CHOICE).
- Matching tiers: EXACT (GSTIN + invoice no. + date) → NORMALISED (strip prefixes, separators, leading zeros; date window from pack) → CANDIDATE (needs human). Never match on amount alone (NS-02).
- IMS: each 2B record carries `ims_action` (none/accept/reject/pending). No action = deemed accepted; surface it (NS-04).
- Timing: supplier filing frequency (monthly / QRMP / unknown) sets an expected period; before it passes, the category is TIMING, not a mismatch (NS-06, NS-07).
- Never output ITC-eligibility conclusions. Wording: "potential reconciliation issue".
- Tests: one PASS and one FAIL per rule, named with the scenario ID.
