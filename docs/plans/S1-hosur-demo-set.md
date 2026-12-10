# S1-hosur-demo-set plan

Lane: B · Issue: none (user brief, 9 Dec 2026) · Author: kaniska-praba007 · Date: 2026-12-09

## Goal
A second synthetic set, `data/synthetic/d1-hosur/`, that tells the demo story. The buyer is Ramesh's business (Sri Murugan Stores & Hardwares, Hosur, Tamil Nadu, state 33, regular monthly filer). Most suppliers are in Karnataka (state 29, IGST); one or two are local Tamil Nadu suppliers (CGST + SGST). It includes bill **0457** from a Bengaluru supplier: ₹50,000 of paint at 18% IGST = **₹9,000 IGST**, total ₹59,000, dated 03-11-2026 (research `00-summary.md` and `01a-call-script.md`). `d1/` stays byte-identical.

## Scenarios and requirements covered
The same seeded error types as D1: NS-09, NS-10, NS-13, NS-21, NS-26, wrong tax type, missing field, credit note, bill of supply. Plus one clean storyline bill (`hosur_storyline_0457`).

## Contracts touched
None. Same manifest shape. It adds `profile` and `buyer` keys at the top level of the new set's manifest only.

## Design
- `gen_bills.py` gets a `Profile`: `d1` (the default, unchanged behaviour and RNG use) and `hosur`. Recipes receive the profile and ask it for parties, dates and whether the supply is inter-state.
- **hosur:**
  - The buyer is a fixed party with a synthetic GSTIN starting with 33 that passes the pack checksum, seeded from `seed`.
  - Suppliers are Karnataka (29) by default. Only `clean_intra` (and the duplicate and credit note that copy it) and `bill_of_supply` are local Tamil Nadu suppliers. A composition supplier cannot make inter-state supplies (s.10(2)(c) CGST Act), so the bill of supply stays local.
  - The recipes that were intra-state in D1 (`wrong_rate`, `line_arithmetic_off`, `missing_field`) become IGST. Their seeded error is the same.
  - "After the change" dates fall in November 2026, the demo tax period. "Before the change" dates stay before 22 Sep 2025, as NS-26 needs.
  - IDs are `hosur-NNN`. `just gen-bills-hosur` writes the set.
- Tests run the existing rule-agreement checks on the hosur set too. They also check the buyer, the state mix, the 0457 bill and that D1 output is unchanged.

## Out of scope
- GSTR-2B / IMS sample files for the storyline. That is the next step if the demo needs them.
- D2 (it is authored separately).

## Risks / open questions
- State codes 29/33 are as given in the `gst.state_codes` pack. TN = 33 is still UNVERIFIED in research R6 until the e-invoice master is checked.

## Demo upload
`just demo-upload-hosur <url>` uploads hosur-001 (local Tamil Nadu), hosur-004 (Karnataka IGST, cement at the old rate) and hosur-013 (bill 0457) to the deployed API. `--set hosur` is on `app.scripts.demo_upload`.
