# S1-synthetic-generator plan

Lane: B · Issue: #3 · Author: kaniska-praba007 · Date: 2026-12-07

## Goal
Generate the D1 (development) bill set from a seed, with ground truth, so the extraction agent and the six rules can be exercised on real files (`just extract-live`) and measured later (S5).

## D1 only, not for evaluation
This generator builds **D1, the development set**. The **D2 hold-out set must be authored separately by someone other than lane B**, with their own bills and their own ground truth, so evaluation is not circular (the people who write the rules must not also write the test bills they are scored on). D2 files never come from this script, and nothing tuned on D1 counts as a result.

## Scenarios and requirements covered
NS-10 (GSTIN check character), NS-13 (arithmetic part only: quantity x price; not the handwritten 1/7 OCR case), NS-21 (the generator emits the menu only; classification as NOT_INVOICE is lane A's extraction test), NS-26 (bills either side of the rate change; the test checks the pack version each result used, not the as-of replay), NS-09 (key-based DUPLICATE rule only; no re-cropped second image, so no perceptual-hash case), RQ-06, K1.
NS-24 is **not** claimed: issue #34 tracks it.

Paths: the issue/user brief names `backend/app/scripts/`, `backend/tests/` and the `justfile` for this task; those sit outside the lane B folders and are authorised by that brief.

## Contracts touched
None. No pack, schema or API change. Manifest field names follow the existing extraction contract (`supplier_gstin`, `invoice_number`, `line_items`, `cgst_amount`, ...).

## Design
- `backend/app/scripts/gen_bills.py`; `just gen-bills [count] [seed]` (default 12, seed 1). Output `data/synthetic/d1/`: `<id>.html`, `<id>.pdf`, `manifest.json`. Same seed, same HTML and manifest. The manifest records the SHA-256 of each HTML file only; PDFs are derived renders and are not hashed (their bytes can differ between runs). Each bill uses its own seeded generator, so a bigger count never changes earlier bills.
- **Dates and the seeded wrong rate come from the packs:** the change date is `gst.tax_rates_demo` v3 `effective_from`; "before" and "after" dates are offsets from it; the wrong cement rate is the v2 (previous) pack rate used after the change. The arithmetic error is at least 100x the `gst.tolerances` line limit. Invoice numbers keep the formats `INV/<FY>/0045`, `45`, `A-045`, with the FY taken from the bill's date (a Nov 2025 bill says 25-26).
- **Rates, state codes, GSTIN algorithm are read from the packs** (`gst.tax_rates_demo` resolved by the bill's date, `gst.state_codes`, `gst.gstin_format`). Nothing regulatory is typed into the generator. A valid GSTIN gets its check character from the pack's algorithm; NS-10 bills get a different character on purpose. "Valid" therefore means "passes the pack's UNVERIFIED checksum", not "is a real GSTIN". PANs are invented; a chance match with a real one cannot be ruled out, which is why every bill says SYNTHETIC.
- **Ground truth is by construction, not by running the rules.** Each scenario recipe declares what it seeded (e.g. "cement at 14%+14% after 22 Sep") and therefore which rule outcomes are expected. The test then runs the real rules on the manifest values and compares. If the generator computed expectations by calling the rules, the test would prove nothing.
- Manifest per bill: `doc_type`, every header field, every line (`hsn_code, description, quantity, unit_price, taxable_value, cgst_amount, sgst_amount, igst_amount`), flat totals, scenario IDs, the seeded error (or none), and `expected_rules`: one entry per rule id (`GSTIN_FORMAT`, `GSTIN_CHECKSUM`, `ARITHMETIC_TOTAL`, `ARITHMETIC_LINE` per line, `TAX_TYPE`, `TAX_RATE`, `DUPLICATE`, `MISSING_FIELD`) with PASS / FAIL / UNCERTAIN or `NOT_APPLICABLE`. DUPLICATE is evaluated in file order against EARLIER bills only (the first of a pair PASSES, the copy FAILS), as the rule service does on upload.
- HTML: self-contained, local fonts only, no network. Footer on every bill: "SYNTHETIC — for testing".
- PDF: `msedge --headless --print-to-pdf` per bill. **Needs your OK before I rely on it**; if Edge is blocked I fall back to HTML only and say so.
- No new dependency (string templates with `html.escape`).

## Scenario catalogue (priority order; `count` takes the first N, then repeats with fresh seeded values)
1. Clean, intra-state, Nov 2025, 3 lines mixing 3305 / 3401 / 3306, number `INV/24-25/0045` (all PASS)
2. Duplicate: same supplier and number as 1, date +1 day (DUPLICATE FAIL on both)
3. Clean, inter-state, 15 Sep 2025 (before the change), multi-line incl. cement at the v2 rate, IGST, number `45` (all PASS; NS-26 before)
4. Wrong rate: cement at 14%+14% on a Nov 2025 bill, number `A-045` (TAX_RATE FAIL; NS-26 after)
5. Wrong tax type: inter-state parties but CGST+SGST charged (TAX_TYPE FAIL)
6. Arithmetic off: one line's quantity x price does not equal its amount (ARITHMETIC_LINE FAIL on that line)
7. Wrong GSTIN check character on the supplier (GSTIN_CHECKSUM FAIL; format PASS; NS-10)
8. Non-invoice: a restaurant menu (NS-21; no tax rules apply)
9. Missing field: supplier address blank (MISSING_FIELD FAIL)
10. Credit note, linked to an earlier bill's number and date
11. Bill of supply from a composition supplier (no tax lines printed; TAX_TYPE, TAX_RATE and ARITHMETIC_TOTAL expected UNCERTAIN because no tax amount exists; see #34)
12. Total off: line amounts fine, invoice total wrong (ARITHMETIC_TOTAL FAIL). Chosen because no other recipe isolates ARITHMETIC_TOTAL.

All 10 demo HSN codes are covered at the 40-bill size (tested in step 6).

## Steps
1. Plan approved by you; plan-checker run. Test: none.
2. Generator core: recipes, packs-driven rates, GSTIN builder, manifest writer. Test: `test_s1_gen_bills.py`: same seed twice gives identical manifest; seeds differ.
3. HTML templates + footer. Test: every HTML has the footer; menu has no GSTIN.
4. PDF step (after your OK on Edge) with HTML-only fallback. Test: fallback path with Edge mocked as missing.
5. `just gen-bills`. Test: none beyond running it.
6. **Manifest vs rules test**: build `RuleContext` from each manifest bill, run `run_rules`, compare every expected outcome. Also: GSTINs pass or fail checksum exactly as declared; the TAX_RATE result's pack version is v2 before the change date and v3 after; 40 bills run clean and cover all 10 HSN codes.
7. Generate the 12 bills (default count; approved 2026-12-07, order as in the catalogue); name the PDF for the first `just extract-live --record`.

## Out of scope
D2; matching/2B/timing (S2); extraction scoring; scanned or photographed bill looks (D1 bills are clean renders); Hindi/Kannada bills.

## Risks / open questions
- Decided: default count is 12, the catalogue order above.
- MISSING_FIELD (Rule 46) always requires `tax_rate` and `reverse_charge`; a multi-rate bill has no single `tax_rate`. Assumption: bills print "Reverse charge: No" and, on mixed bills, the flat `tax_rate` reads "per line". **Note for lane A:** confirm that is how extraction should fill it (approved for D1).
- Bill of supply and credit note outcomes depend on how the rules treat zero tax and credit notes; manifest expects TAX_TYPE and TAX_RATE UNCERTAIN for now (decided). Follow-up issue (S10, lane:B, contract): NS-24, composition bill of supply should give NOT_APPLICABLE (or skip tax rules) with 'no input credit expected'; needs a RuleStatus value or doc_type guard, decide before S2 matching. Credit-note expectations are my reading, checked against the rules once.
- Generated GSTIN check characters use the same pack algorithm the rule checks, so this set cannot detect an error in that algorithm. `just check-gstin-algo` against real GSTINs remains the check for that.
- GSTIN algorithm and all packs are UNVERIFIED, so every expected outcome is "per the current packs", not per the law.
