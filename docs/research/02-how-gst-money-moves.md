# R2 — How GST money moves (seller → government → buyer's credit), the monthly cycle, and one worked example

LedgerGuard AI · research workstream R2 · Wed 9 Dec 2026 · **Model §1–§8 signed off by you (9 Dec). §9 rebuilt on the demo rate pack. Independent review: see Review log at the end.**

Labels: **FACT** (sourced) · **ASSUMED** · **PROPOSAL** · **UNVERIFIED**. Nothing here concludes that any credit is or is not eligible for a specific business. Where the example "includes" or "holds back" a credit, it is **illustrating mechanics with an assumed accountant decision**, not giving advice.

---

## 1. The model in five sentences

1. Every registered seller **adds GST to the bill**, collects it from the buyer, and **owes it to the government**. This is "output tax".
2. A registered buyer may **subtract the GST it paid on business purchases** ("input tax credit", ITC) from the GST it owes on its own sales, **but only if a chain of conditions holds**. The most operationally fragile one is that **the seller has reported that bill to GSTN, and it has reached the buyer's GSTR-2B** (FACT: CGST Act s.16(2)(aa); CGST Rules r.36(4)).
3. So **the buyer's credit depends on the seller's filing**. This is the structural reason micro-businesses "lose input credit when suppliers file badly" (3.1).
4. Each month the business pays **only the difference** (tax on sales minus usable credit) **in cash**, and the government ends up collecting tax on the value added at each step.
5. Some purchases are **"blocked"** (no credit even with a perfect bill), and some purchases make the **buyer** pay the tax instead of the seller (**reverse charge**).

---

## 2. Actors, documents and ledgers

| Thing | What it is | Source |
|---|---|---|
| **Tax invoice** | Seller's bill showing GSTIN, value and tax. The buyer must possess it to claim credit | FACT: [s.16(2)(a)](https://taxinformation.cbic.gov.in/content/html/tax_repository/gst/acts/2017_CGST_act/active/chapter5/section16_v1.00.html) |
| **CGST + SGST** vs **IGST** | Sale within one state: CGST + SGST (half each). Sale across states: IGST (full rate). Hosur (TN) → Hosur buyer: CGST + SGST. Bengaluru (KA) seller → Hosur buyer: IGST | FACT: rate split visible in [Notification 9/2025-CT(Rate)](./notification-9-2025-ct-rate.pdf) (CGST "levied on intra-State supplies"). IGST rate notification of the same date not in our folder: **UNVERIFIED citation** |
| **GSTR-1** | Seller's statement of sales. Invoice-wise for B2B, summary for B2C. **This is what puts the bill into the buyer's 2B** | FACT: [GSTR-1 FAQ](https://tutorial.gst.gov.in/userguide/returns/GSTR_1.htm) |
| **GSTR-1A** | Lets a taxpayer **amend or add** sales records after filing GSTR-1 and **before filing GSTR-3B** (monthly filers for the month; QRMP filers for the quarter). **The buyer sees the correction only in the next month's 2B** (IMS advisory para 4; GSTR-1 FAQ) | FACT: [GSTR-1 FAQ](https://tutorial.gst.gov.in/userguide/returns/GSTR_1.htm); [GSTR-1A FAQ](https://tutorial.gst.gov.in/downloads/news/creative_faqs_on_gstr1a_fo_cr25785.pdf) |
| **IMS** (Invoice Management System) | The buyer's inbox of suppliers' records: **Accept / Reject / Pending / No action**. "No action" is **deemed accepted** when draft 2B is generated on the 14th. **Credit notes can be kept pending for one tax period only** (from Oct 2025), and the reversal amount is editable on acceptance | FACT: [IMS advisory](https://tutorial.gst.gov.in/downloads/news/revised_advisory_on_ims.pdf), [IMS FAQ](https://tutorial.gst.gov.in/downloads/news/final_faqs_on_ims_22_09_2024.pdf); credit-note change: GSTN advisory "Introduction of 'Pending' Option for Credit Notes…", 17 Oct 2025 ([state portal copy](https://www.mahagst.gov.in/public/uploads/gstnadvisory/1768890634_378%20Introduction%20of%20Pending%20Option%20for%20Credit%20Notes%20and%20declaration%20of%20Reversal%20amount%20in.pdf)) |
| **GSTR-2B** | Auto-drafted statement of credit available to the buyer, built from suppliers' filings **up to the cut-off (11th for monthly suppliers)** plus the buyer's IMS actions. Generated on the **14th**. A supplier filing after the cut-off reaches the **next** month's 2B. Since IMS, 2B is generated only if the previous period's 3B is filed | FACT: IMS advisory; [2B FAQ](https://tutorial.gst.gov.in/userguide/returns/FAQ_gstr2b.htm) |
| **GSTR-3B** | The buyer's monthly summary return: declares output tax, credit claimed and reversals, and **pays** | FACT: [3B user guide](https://tutorial.gst.gov.in/userguide/returns/Create_and_Submit_GSTR3B.htm) |
| **Electronic cash ledger** | Money deposited by challan. Can pay anything: tax, interest, fee | FACT: [s.49](https://taxinformation.cbic.gov.in/content/html/tax_repository/gst/acts/2017_CGST_act/active/chapter10/section49_v1.00.html) |
| **Electronic credit ledger** | Credit self-assessed in 3B. Pays **output tax** only | FACT: s.49 |
| **Reverse-charge tax** | Paid in cash (not from the credit ledger) | FACT: s.49(4): the credit ledger pays "output tax" only ([s.49](https://taxinformation.cbic.gov.in/content/html/tax_repository/gst/acts/2017_CGST_act/active/chapter10/section49_v1.00.html)); "output tax" excludes reverse-charge tax under s.2(82) (definition not re-read this session: **UNVERIFIED wording**) |

### The flow, drawn

```
 SUPPLIER (Bengaluru, KA)                     GSTN                         RAMESH (Hosur, TN)                         GOVERNMENT
 ─────────────────────────                     ────                         ──────────────────                         ──────────
 1. Sells ₹2,00,000 paint+tiles  ──bill+IGST ₹36,000──────────────────────▶  receives goods, pays bill (incl. tax)
 2. Files GSTR-1 by 11th ───────▶ invoice record ──▶ 3. appears in Ramesh's IMS
                                                     (accept / reject / pending; no action = deemed accepted on 14th)
                                                  ──▶ 4. GSTR-2B on 14th: "ITC available ₹36,000" (only if filed by the 11th;
                                                        in §9 one invoice misses it, so 2B shows ₹27,000)
 5. Supplier files its own 3B and pays its net tax ────────────────────────────────────────────────────────────────▶  ₹ (supplier's net)
                                                                                6. Ramesh's GSTR-3B by 20th:
                                                                                   tax on his sales − credit from 2B
                                                                                   = cash payable ───────────────────────▶  ₹ (Ramesh's net)
 If step 2 is after the 11th, wrong or missing → this month's step 4 lacks it → Ramesh pays more cash now; a late filing reaches NEXT month's 2B (§5.4).
```

### The value-added chain (why the government ends up with tax on the final price)

Cement, one lot, all within Tamil Nadu, 18% (FACT: 2523 in Sch II of Notification 9/2025, 9% CGST + 9% SGST). Figures are illustrative.

| Step | Sells for (taxable) | GST charged | Credit taken on its purchase | Pays government in cash |
|---|---|---|---|---|
| Manufacturer → Krishnagiri dealer | ₹1,00,000 | ₹18,000 | (its own inputs ignored here) | ₹18,000 |
| Dealer → **Ramesh** | ₹1,20,000 | ₹21,600 | ₹18,000 | ₹3,600 |
| **Ramesh** → contractor | ₹1,40,000 | ₹25,200 | ₹21,600 | ₹3,600 |
| **Total to government** | | | | **₹25,200** = 18% of the final ₹1,40,000 |

If the dealer **doesn't report** Ramesh's bill, Ramesh can't use the ₹21,600 this month. He pays ₹25,200 in cash instead of ₹3,600, until the record appears. **That gap is the product's core money story.** (Whether the contractor can take credit depends on what they use the cement for: s.17(5)(c)/(d) covers construction of immovable property. That is a question for the contractor's accountant, not something we conclude.)

**IGST between states (one line).** When Ramesh uses IGST credit from a Karnataka supplier against his Tamil Nadu tax, the Centre and the states settle it among themselves. The business doesn't see this (ASSUMED framing; IGST Act settlement provisions not read this session: **UNVERIFIED**).

---

## 3. When credit is allowed: the conditions, mapped to what the product can check

FACT source for the left column: [CGST Act s.16](https://taxinformation.cbic.gov.in/content/html/tax_repository/gst/acts/2017_CGST_act/active/chapter5/section16_v1.00.html) and [Rule 36(4)](https://taxinformation.cbic.gov.in/content/html/tax_repository/gst/rules/cgst_rules/active/chapter5/rule36_v1.00.html). The right column is PROPOSAL.

| Condition (FACT) | Exact anchor | What LedgerGuard can check (evidence) | What stays human |
|---|---|---|---|
| Used "in the course or furtherance of his business" | s.16(1) | Nothing reliably; flag categories that look personal | **Accountant decides** |
| Possesses tax invoice / debit note from a registered supplier | s.16(2)(a) | We hold the bill image + extracted fields; GSTIN format/checksum | Whether a document qualifies |
| Supplier furnished the invoice in GSTR-1/IFF, communicated to the buyer | s.16(2)(aa); r.36(4)(a)–(b): "communicated … in FORM GSTR-2B" | **Match bill ↔ 2B record** (the core reconciliation) | — |
| Goods/services received (incl. delivery to another person on the buyer's direction) | s.16(2)(b) + Explanation | Ask owner one tap: "Goods received?" (GRN/delivery photo optional) | — |
| Credit communicated under s.38 not restricted | s.16(2)(ba) | Read the 2B "ITC available / not available" flag | — |
| Tax actually paid to government by the supplier | s.16(2)(c), operationalised by [**Rule 37A**](https://taxinformation.cbic.gov.in/content/html/tax_repository/gst/rules/cgst_rules/active/chapter5/rule37a_v1.00.html): if the supplier hasn't filed GSTR-3B for that period by **30 Sep** after FY end, the buyer reverses that credit by **30 Nov** (else with interest) and re-avails when the supplier files | **Checkable via supplier return-filing status** (if available, R6) and the r.37A table in 2B. Per-bill dates: for FY 2026-27 bills, supplier 3B by 30 Sep 2027, reversal by 30 Nov 2027 | Risk judgment on suppliers |
| Buyer has filed its own return | s.16(2)(d) | Deadline tracking | — |
| Buyer pays the supplier within **180 days** of invoice, or reverses the credit with interest and re-claims on payment | s.16(2) provisos; [Rule 37](https://taxinformation.cbic.gov.in/content/html/tax_repository/gst/rules/cgst_rules/active/chapter5/rule37_v1.00.html) | **Payment due-date tracker per bill** (needs payment evidence: UPI/bank/cash note) | Whether to reverse |
| Claimed by **30 Nov** after the end of the FY, or the annual return date, whichever is earlier | s.16(4) | **"Last date to claim" per bill** | — |
| Not in a blocked category | s.17(5) (§6) | Flag likely categories ("food", "car", "construction") with the rule text | **Accountant decides** |

**Design consequence (PROPOSAL):** of ten conditions, **seven are mechanically checkable** from bills, 2B, payment records and (where available) supplier filing status. One can only be proxied (goods received), and **two are judgment** (business use; blocked categories). That is the honest line for the "decide" and "explain" moments in R8.

---

## 4. The monthly cycle

### 4.1 Monthly filer (the demo): tax period November 2026

| Date | Event | Who | FACT source | What goes wrong for micro-businesses (ASSUMED) |
|---|---|---|---|---|
| 1–30 Nov | Buy and sell; bills issued and received | Everyone | — | Bills lost, unreadable, duplicated |
| **by 11 Dec (Fri)** | **GSTR-1** for Nov: Ramesh reports his sales; **his suppliers report theirs** (this feeds his 2B) | Ramesh (via munim/CA), suppliers | [gst.gov.in](https://www.gst.gov.in/) lists GSTR-1 for Nov 2026 due 11 Dec 2026; [GSTR-1 FAQ](https://tutorial.gst.gov.in/userguide/returns/GSTR_1.htm) | Supplier files late or wrong; Ramesh's own B2B typo (₹64,000 vs ₹46,000) lands in a hotel's 2B |
| 12 Nov 00:00 – 11 Dec 23:59 | **2B cut-off window** for **monthly** suppliers' GSTR-1 (QRMP suppliers' IFF/GSTR-1 window is the 14th–13th) | System | [2B FAQ](https://tutorial.gst.gov.in/userguide/returns/FAQ_gstr2b.htm) | A monthly supplier filing on the 12th lands in **next** month's 2B. **So the supplier chase must finish by the 11th, not the 20th** |
| any time before the 14th | **IMS**: accept / reject / keep pending each record | Ramesh (in practice munim/CA) | [IMS advisory](https://tutorial.gst.gov.in/downloads/news/revised_advisory_on_ims.pdf) | Nobody looks: unknown or wrong records… |
| **14 Dec (Mon)** | **Draft GSTR-2B** generated; **"No action" = deemed accepted** | System | IMS advisory | …are silently accepted into credit |
| 14–20 Dec | Changes to IMS still allowed until 3B is filed (recompute 2B re-applies **Ramesh's own** IMS actions; it does **not** pick up suppliers' late filings). Own sales errors fixable via **GSTR-1A** before 3B | Munim/CA | IMS advisory; GSTR-1 FAQ | Crunch week; 15 clients per munim |
| **by 20 Dec (Sun)** | **GSTR-3B** filed and **net tax paid** (challan → cash ledger → offset) | Owner/CA | [gst.gov.in](https://www.gst.gov.in/) (Nov 2026 3B due 20 Dec 2026) | Bills left out "for next month" and forgotten |
| from 21 Dec | **Interest** on late cash tax; **late fee** per day | — | §5.2–5.3 | Paid without knowing why |
| up to **30 Nov 2027** | Last date to claim credit on FY 2026-27 bills (or annual return date, if earlier) | — | s.16(4) | Deferred credit silently expires |

### 4.2 Quarterly filer (QRMP): note only, not the demo

FACT unless marked: [QRMP FAQ](https://tutorial.gst.gov.in/downloads/news/faq_on_qrmp_iff.pdf), [QRMP advisory](https://tutorial.gst.gov.in/offlineutilities/returns/QRMP_Advisory.pdf), [CBIC Circular 143/13/2020](https://cbic-gst.gov.in/pdf/Circular_Refund_143_11_2020.pdf).

| | Monthly filer | QRMP filer (turnover ≤ ₹5 cr; opted per GSTIN) |
|---|---|---|
| Sales statement | GSTR-1 by the 11th | **IFF** for B2B invoices in months 1–2 (optional), by the **13th**; **GSTR-1 quarterly** by the 13th after the quarter (GSTR-1 FAQ) |
| Tax payment | With 3B by the 20th | **Monthly by challan (PMT-06)** in months 1–2; quarterly 3B pays the rest. Interest runs on late PMT-06 amounts (Circular 143/13/2020). "The due date for making payment by challan is **25th** of the next month" (FACT: QRMP FAQ) |
| Summary return | 3B monthly | **3B quarterly**, due **22nd or 24th** by state (Oct–Dec 2026 quarter: 22/24 Jan 2027 per gst.gov.in). Tamil Nadu is in the **22nd** group per secondary sources ([ClearTax](https://cleartax.in/s/file-gstr-3b-quarterly-small-taxpayers)); confirm against the notification |
| As a **buyer**, your credit timing | Monthly 2B | "GSTR-2B will not be generated for Month M-1 and M-2 for QRMP taxpayer… Quarterly basis only" (FACT: IMS advisory; older 2B FAQ wording conflicts) |
| As a **supplier**, your **buyers'** credit | Every month | Only when you file IFF or quarterly GSTR-1. **Skipping IFF delays your buyers' credit by up to two tax periods** (an October bill reaches the buyer's December 2B instead of October's; this is Shabana, P5) |

**Product consequence (PROPOSAL):** a supplier's **filing frequency** is a required attribute. A missing bill from a QRMP supplier in month 1 is a **TIMING** case ("not late yet; expected by 13 Jan"), not a mismatch. This matches NS-06/RQ-10 in the addendum.

---

## 5. Paying: how credit is used, and what's left in cash

### 5.1 Order of using credit (FACT: [Rule 88A](https://taxinformation.cbic.gov.in/content/html/tax_repository/gst/rules/cgst_rules/active/chapter9/rule88a_v1.00.html); [s.49](https://taxinformation.cbic.gov.in/content/html/tax_repository/gst/acts/2017_CGST_act/active/chapter10/section49_v1.00.html); [GSTN utilisation FAQ](https://tutorial.gst.gov.in/userguide/returns/Utilization_Principles.htm))
1. **IGST credit first** pays IGST liability; any remainder may pay CGST and SGST **in any order** (Rule 88A). The Act says "in that order" (s.49(5)(a)); the Rule's "any order" is what the portal follows.
2. CGST/SGST credit is used only after IGST credit is exhausted (Rule 88A proviso).
3. **CGST credit may also pay IGST** (s.49(5)(b)); **SGST credit may pay IGST only when no CGST credit is left** (s.49(5)(c) proviso).
4. **CGST credit can never pay SGST, and vice versa** (s.49(5)(e),(f)).
5. Cash covers the rest, plus all reverse-charge tax, interest and late fees.
6. **Restrictions** (s.49(4) "and restrictions", from 1 Oct 2022): **Rule 86B** requires a minimum cash payment (commonly stated as 1% of output tax) once taxable supplies exceed ₹50 lakh in a month, with exceptions (not re-read: **UNVERIFIED** detail; doesn't apply to Ramesh at ₹5.9 lakh/month). **Rule 86A** lets officers block credit in the ledger (the 57th Council recommended a hearing before blocking: PIB backgrounder). The product must model both as profile rules.

### 5.2 Interest (FACT: [s.50](https://taxinformation.cbic.gov.in/content/html/tax_repository/gst/acts/2017_CGST_act/active/chapter10/section50_v1.00.html))
- Late tax: rate "not exceeding eighteen per cent." as notified. For tax declared in the return for that period but filed late, interest is only "on that portion of the tax that is paid by debiting the electronic cash ledger" (the net cash).
- Wrongly availed **and utilised** credit: rate "not exceeding twenty-four per cent." as notified.
- **Notified rates:** 18% for s.50(1) per Notification 13/2017-Central Tax (title confirmed on the CBIC index; operative text not read: **UNVERIFIED**). Current notified rate for s.50(3): **UNVERIFIED** (statute caps at 24%; secondary sources conflict between 24% and 18%).
- **Conditions on the net-cash relief:** the s.50(1) proviso does **not** apply where the return is filed after proceedings under s.73/74/74A have started (FACT: s.50).
- **Cash deposited on time stops interest:** under [Rule 88B(1)](https://taxinformation.cbic.gov.in/content/html/tax_repository/gst/rules/cgst_rules/active/chapter9/rule88b_v1.00.html) proviso (Notification 12/2024-CT, 10 Jul 2024), cash credited to the electronic cash ledger **on or before the due date** and kept there until debited at filing is excluded from interest. **Owner nudge (PROPOSAL):** "Deposit the challan by the 20th even if the return slips: interest ₹0."
- **Interest on wrongly availed and utilised credit** (s.50(3)) runs from the **date of utilisation** to the date of reversal (Rule 88B(3)).

### 5.3 Late fee
- Charged per day under s.47, separately under CGST and SGST: **₹25/day per head** (₹10 for nil returns) ([3B guide](https://tutorial.gst.gov.in/userguide/returns/Create_and_Submit_GSTR3B.htm); the per-day waiver traces to Notification 76/2018-CT, not opened). **Caps** for GSTR-3B from the June 2021 period ([Notification 19/2021-CT](https://cbic-gst.gov.in/pdf/central-tax/notfctn-19-central-tax-english-2021.pdf), read by the reviewer), **per head**: ₹250 for nil returns; **₹1,000** where aggregate turnover in the **preceding FY** was up to ₹1.5 cr; ₹2,500 for ₹1.5–5 cr. With SGST, totals are **₹500 / ₹2,000 / ₹5,000**. For Ramesh (~₹1 cr): ₹25 + ₹25 per day, capped at ₹1,000 + ₹1,000.
- **Coming, not yet law:** the 57th Council recommended **waiving late fees for taxpayers up to ₹5 crore if the return is filed by the end of the month it was due** ([PIB backgrounder, 9 Oct 2026](https://static.pib.gov.in/WriteReadData/specificdocs/documents/2026/oct/doc_10142_20261009_21430401.pdf)). Notification status: **UNVERIFIED**.

### 5.4 "We'll take it next month": is that allowed? (answers Ramesh's question in R1)
FACT: credit can be availed when the conditions are met (§3), including the bill appearing in 2B (r.36(4)). It can be taken no later than **30 Nov following the FY** or the annual return date, whichever is earlier (s.16(4)). So **a bill that appears in a later month's 2B can be claimed then, within that limit.** A bill that **never** appears can't be claimed under r.36(4) unless the supplier reports it. **This is why "closure" (chasing the supplier) is worth money, and why every deferred bill needs a last-date tracker.** (Mechanics only; eligibility per bill stays with the accountant.)

---

## 6. Credit on business expenses, and blocked credit

**FACT: [CGST Act s.17(5)](https://taxinformation.cbic.gov.in/content/html/tax_repository/gst/acts/2017_CGST_act/active/chapter5/section17_v1.00.html)** blocks credit (with exceptions in the text) on, among others:

| Clause | Blocked category (paraphrase; exceptions exist) | Micro-trader example (ASSUMED) | Product behaviour (PROPOSAL) |
|---|---|---|---|
| (a), (ab) | Motor vehicles for persons (≤13 seats) and their insurance/repair | Owner's car; car service bill | Flag "likely blocked category: s.17(5)(a)"; accountant decides |
| (b) | Food & beverages, outdoor catering, beauty, health, life/health insurance, club membership, employee travel benefits (with provisos) | Sweets for staff at Deepavali; staff health insurance | Flag; accountant decides |
| (c), (d) | Works contract / goods and services for **construction of immovable property** on own account (other than plant & machinery). The Explanation: "construction" includes re-construction, renovation, additions, alterations or repairs **"to the extent of capitalisation"** | Shop renovation, new shutter, tiling own shop floor | Flag; **the deciding question is "capitalised in the books?"** If expensed as a repair, (d) may not apply. **Ironic for Ramesh:** the tiles he *sells* are normal stock, but tiles he *fixes in his own shop* may fall here |
| (e) | Goods/services on which tax was paid under composition (s.10) | — | Composition supplier bill shows no tax anyway |
| (g) | Personal consumption | Household groceries taken from the shop | Ask: "shop or home?" |
| (h) | "goods lost, stolen, destroyed, written off or disposed of by way of gift or free samples" | Broken tiles, expired soap, stolen cement bags, free samples | Credit already taken may need reversing. Goes to R3 |
| (fa), (f), (i), (aa) | CSR; non-resident; s.74 tax up to FY 2023-24; vessels/aircraft | Rare for micro | Out |

**Coming, not yet law:** the 57th Council recommended removing restrictions on outdoor catering, health and life insurance, free samples, and "goods destroyed or written off after their shelf life expires (as required by law)", among others ([PIB backgrounder](https://static.pib.gov.in/WriteReadData/specificdocs/documents/2026/oct/doc_10142_20261009_21430401.pdf)). **Directly relevant to expired toiletries and food at Ramesh's counter.** Status: **UNVERIFIED** until notified. → A perfect rule-pack demo: same bill, "today: likely blocked → after the amendment: not blocked", shown with "recommended, not yet law".

**Ordinary business expenses usually carrying GST (ASSUMED list; credit subject to §3 and §6):** phone and internet, CA/munim fees (if the CA is registered), shop rent (see reverse charge below), courier, packaging, repairs to shop equipment, weighing scales, the billing-software subscription. **Electricity** generally carries no GST (ASSUMED; source in R3 if needed).

---

## 7. Reverse charge: when the buyer pays the seller's tax

FACT: [s.9(3)](https://taxinformation.cbic.gov.in/content/html/tax_repository/gst/acts/2017_CGST_act/active/chapter3/section9_v1.00.html) lets the government notify supplies where "the tax … shall be paid on reverse charge basis by the recipient". s.9(4) does the same for notified supplies **from unregistered suppliers** to notified classes of registered persons. Base list: [Notification 13/2017-CT(Rate)](https://cbic-gst.gov.in/hindi/pdf/central-tax-rate/Notification13-CGST.pdf).

Cases a micro trader actually meets:

| Case | Source | Relevance to Ramesh |
|---|---|---|
| **Goods transport agency (GTA)** freight | Notification 13/2017-CT(Rate) Sl. 1; [CBIC sectoral FAQ](https://cbic-gst.gov.in/sectoral-faq.html) | Freight on cement or tiles via a transport company that issues a consignment note. **No RCM if the GTA has opted for forward charge.** Current recipient categories and rate: **UNVERIFIED** (amended many times) |
| **Advocate's services** to a business | Notification 13/2017-CT(Rate) Sl. 2; [CBIC press release 15 Jul 2017](https://cbic-gst.gov.in/pdf/press-release/legal-services-15072017.pdf) | Rare (a legal notice) |
| **Renting commercial property from an unregistered landlord** to a registered person | Notification 09/2024-CT(Rate), entry 5AB, effective **10 Oct 2024**; 54th Council ([CBIC press release](https://cbic-gst.gov.in/pdf/Press-Release-54-GSTC-090924.pdf)). The 55th Council recommended **excluding composition taxpayers** ([PIB](https://www.pib.gov.in/PressReleasePage.aspx?PRID=2086873&reg=48&lang=2)), notified by **Notification 07/2025-CT(Rate), 16 Jan 2025**, with the gap period regularised by Circular 245/02/2025-GST (secondary: [GST Council node/5522](https://gstcouncil.gov.in/node/5522), [taxscan](https://www.taxscan.in/?p=480235); primary text not opened) | **Very likely for micro shops in rented premises** (regular-scheme tenants like Ramesh). ASSUMED to be a common blind spot |
| Imported services | (R3/R5, per your instruction) | — |

Mechanics:
- The buyer **pays the tax in cash** (§2 table).
- The buyer **issues its own document** for purchases from unregistered suppliers (self-invoice: CGST Act s.31(3)(f), confirmed by reviewer), **within 30 days of receipt** (Rule 47A, inserted 2024: **UNVERIFIED**, reviewer's recollection). Credit on such RCM supplies is tied to the self-invoice (Circular 211/5/2024: **UNVERIFIED**, recollection).
- The buyer may then **claim the same amount as credit**, subject to §3/§6, **in the same 3B if the self-invoice is issued in time**. Net cash effect within the month is roughly zero, **but the cash is needed up front, and it is easy to forget entirely**.
- **Already exists:** an **RCM Liability/ITC Statement** runs on the portal (live since the Aug 2024 advisory, per secondary sources: [taxscan](https://www.taxscan.in/top-stories/gstn-releases-advisory-and-faqs-on-e-credit-reversal-and-re-claimed-statement-rcm-liabilityitc-1441026)). The 57th Council item ("Electronic Statement of tax paid on Reverse charge basis…") is about formalising or enhancing it ([PIB backgrounder](https://static.pib.gov.in/WriteReadData/specificdocs/documents/2026/oct/doc_10142_20261009_21430401.pdf)).

**Imported goods (one line, detail in R3):** IGST paid at customs on a Bill of Entry reaches IMS/2B as an import record, and **Bills of Entry cannot be rejected in IMS** (FACT: [GSTN advisory on BoE in IMS, 30 Oct 2025](https://tutorial.gst.gov.in/downloads/news/creative_advisory_on_boe_in_ims_final_30th_october_2025.pdf)).

---

## 8. Correction mechanisms: what exists today and what is coming in 2027 (affect product design)

**Exists today (secondary sources; GSTN primaries not opened):** the **Electronic Credit Reversal and Re-claimed Statement** (live since the Aug 2023 return period: [EY alert](https://www.ey.com/en_in/alerts-hub/2023/09/gstn-introduces-new-electronic-credit-and-re-claimed-statement)) and the **RCM Liability/ITC Statement** (§7). A Dec 2025 GSTN advisory/FAQ added validations that **block 3B filing**, e.g. when a reclaim in Table 4D(1) exceeds the reclaim-ledger balance ([taxscan](https://www.taxscan.in/top-stories/gstn-releases-advisory-and-faqs-on-e-credit-reversal-and-re-claimed-statement-rcm-liabilityitc-1441026)). This matters for what-if D and P5 in §9.

**Coming** (57th Council recommendations in the [PIB backgrounder](https://static.pib.gov.in/WriteReadData/specificdocs/documents/2026/oct/doc_10142_20261009_21430401.pdf); status **UNVERIFIED** until notified):
- A mechanism to correct **liability** in GSTR-3B so it aligns with GSTR-1/1A/IFF, and to correct **credit** in 3B so it aligns with 2B. "The alternate mechanism … is proposed to apply from the **April 2027** return period."
- Formalising or enhancing the reversal/reclaim and RCM statements above.
- Auto-populated liability from GSTR-1/1A is reported to be non-editable in 3B from the July 2025 period (June 2025 GSTN advisory: **UNVERIFIED**, reviewer's recollection). If so, GSTR-1A is already the only route to correct one's own sales.

**PROPOSAL:** design the owner's "money map" around **2B-aligned credit** from day one. The direction of travel is that 3B will be **held to 2B**, so a 2B-centred product is future-proof.

---

## 9. Worked example: Ramesh, Sri Murugan Stores & Hardwares, Hosur (TN), November 2026

**Status: synthetic figures.** Uses **only the demo rate pack** (below). Groceries stay in Ramesh's story but are **left out of this example and of the demo bills**. Business facts are ASSUMED. The one "decision" (tiles for his own shop held back) is an **assumed accountant decision**, chosen only to show the mechanics.

### 9.0 Demo rate pack (FACT: Notification 9/2025-CT(Rate), in force 22 Sep 2025; local PDF)

| HSN | Item | GST (CGST+SGST, or IGST) | Schedule entry | **Scope note: what is NOT at this rate** |
|---|---|---|---|---|
| 2523 | Cement | 18% | Sch II (9% CGST): "Portland cement, aluminous cement, slag cement…" | — |
| 7318 | Fasteners (screws, bolts, nuts…) | 18% | Sch II (9% CGST), entry at 7318 | — |
| 8205 | Hand tools | 18% | Sch II (9% CGST): "Hand tools … not elsewhere specified or included…" | Different HSN, same rate: tool **sets** for retail are 8206, also Sch II (18%); not in pack |
| 3209 | Paint (water-based) | 18% | Sch II (9% CGST): "Paints and varnishes…" | — |
| 3917 | Plastic pipes | 18% | Sch II (9% CGST) | — |
| 6907 | Ceramic tiles | 18% | Sch II (9% CGST): "Ceramic flags and paving, hearth or wall tiles…" | — |
| 3305 | Hair oil, shampoo | **5%** | Sch I (2.5% CGST): "Hair oil, shampoo" | **Other hair preparations are 18%** (Sch II: "Preparations for use on the hair [other than mehendi paste in cones, hair oil, shampoo]") |
| 3306 | Toothpaste | **5%** | Sch I: "Toothpaste" | **Other oral/dental hygiene preparations are 18%** (Sch II: "… [other than tooth powder, tooth paste and … dental floss]"), e.g. mouthwash, denture fixative |
| 3306 10 10 | Tooth powder | **5%** | Sch I: "Tooth powder" | as above |
| 3401 | Toilet soap bars | **5%** | Sch I: "Toilet Soap (other than industrial soap) in the form of bars, cakes, moulded pieces or shapes" | **Industrial soap and liquid/cream skin washes put up for retail are 18%** (Sch II: "Soap … [other than toilet soap in the form of bars, cakes…]; organic surface active products … for washing the skin, in the form of liquid or cream…") |

*Caveat:* the notification PDF's columns extract misaligned, so code-to-entry pairing was read by description. A CA should confirm. **Product consequence (PROPOSAL):** 3305, 3306 and 3401 are **split headings**. The same 4-digit code can be 5% or 18%, so a rate check must read the **item description**, not just the HSN.

### 9.1 Sales (output tax)

| # | Sale | Place | Taxable value | Rate | CGST | SGST | IGST |
|---|---|---|---|---|---|---|---|
| S1 | Counter retail: hair oil, shampoo, toothpaste, tooth powder, soap bars (B2C) | TN | ₹1,20,000 | 5% | 3,000 | 3,000 | — |
| S2 | Hardware B2B to Hosur workshops, contractors, hotels: cement, fasteners, hand tools, paint, pipes, tiles | TN | ₹4,20,000 | 18% | 37,800 | 37,800 | — |
| S3 | Tiles + pipes to a Bengaluru contractor (goods move to Karnataka; consignment value ₹59,000 incl. tax > ₹50,000, so an **e-way bill** is needed: R3 E-42) | KA (inter-state) | ₹50,000 | 18% | — | — | 9,000 |
| | **Total output tax = ₹90,600** | | ₹5,90,000 | | **40,800** | **40,800** | **9,000** |

### 9.2 Purchases (input tax), and what 2B shows on 14 Dec

Assumption: Ramesh's October 3B is filed (since IMS, the November 2B is generated only then: IMS advisory). He is **eligible for QRMP** (~₹1 cr) but has **chosen monthly** filing (ASSUMED, R1).

| # | Purchase | Supplier | Taxable | Rate | CGST | SGST | IGST | In 2B? | Used this month? |
|---|---|---|---|---|---|---|---|---|---|
| P1 | Toiletries stock (3305/3306/3401 at 5%) | FMCG distributor, Hosur (TN) | ₹1,00,000 | 5% | 2,500 | 2,500 | — | Yes | Yes |
| P2 | Cement (2523), invoice dated 5 Nov | Dealer, Krishnagiri (TN) | ₹1,20,000 | 18% | 10,800 | 10,800 | — | Yes | Yes |
| P3a | Paint, tiles, pipes (3209/6907/3917), 3 invoices | Distributor, Bengaluru (KA) | ₹1,50,000 | 18% | — | — | 27,000 | Yes | Yes |
| **P3b** | **Paint (3209), invoice no. 0457** | **Same Bengaluru distributor** | **₹50,000** | 18% | — | — | **9,000** | **No (supplier hasn't reported it)** | **No, can't yet (s.16(2)(aa); r.36(4))** |
| P4 | Fasteners + hand tools (7318/8205) | Wholesaler, Hosur (TN) | ₹30,000 | 18% | 2,700 | 2,700 | — | Yes | Yes |
| P5 | **Tiles (6907) laid in Ramesh's own shop floor** | Tile dealer, Hosur (TN) | ₹20,000 | 18% | 1,800 | 1,800 | — | Yes | **Auto-populated in 3B Table 4A(5) (accepted in IMS), then reversed**: in **4B(1)** if the accountant decides it is blocked under s.17(5)(d) (capitalised), or in **4B(2)** as a temporary reversal pending review, reclaimable later via 4D(1) and the reclaim ledger (CBIC [Circular 170/02/2022](https://cbic-gst.gov.in/pdf/Circular-170-02-2022-GST.pdf) practice). Net cash effect is the same as not claiming it |

Credit used this month: **IGST ₹27,000 · CGST ₹16,000 · SGST ₹16,000** (= ₹59,000)
CGST = 2,500 (P1) + 10,800 (P2) + 2,700 (P4); SGST the same. P5's ₹3,600 is availed and reversed (net zero) pending review, and P3b's ₹9,000 is stuck.

### 9.3 Setting off (Rule 88A order) and cash to pay

| Step | IGST | CGST | SGST |
|---|---|---|---|
| Liability | 9,000 | 40,800 | 40,800 |
| ① IGST credit 27,000 → IGST liability first | −9,000 → **0** | | |
| ② Remaining IGST credit 18,000 → CGST and SGST, any order (we split evenly) | | −9,000 | −9,000 |
| ③ CGST credit 16,000 → CGST only; SGST credit 16,000 → SGST only | | −16,000 | −16,000 |
| **Cash payable** | **0** | **15,800** | **15,800** |
| **Total cash on 20 Dec** | | | **₹31,600** |

**Cross-check (value-added view):** output tax 90,600 − credit used 59,000 = **₹31,600** ✓.
*Note on step ②:* the split of leftover IGST credit doesn't change the total here because both CGST and SGST still need cash afterwards. It would matter if one head were fully covered.

### 9.4 The four "what-ifs" that are the product

| What-if | Working | Result | Owner-facing sentence (PROPOSAL) |
|---|---|---|---|
| **A. Supplier includes invoice 0457 in its November GSTR-1 filed by Fri 11 Dec** (the 2B cut-off for monthly suppliers). Filing after the 11th, or via GSTR-1A, reaches only the **December** 2B; recomputing 2B doesn't pick it up (2B FAQ; IMS advisory paras 4–5) | IGST credit 36,000 − IGST liability 9,000 = 27,000 spare → 13,500 to each of CGST/SGST → CGST cash 40,800 − 13,500 − 16,000 = 11,300; SGST the same | Cash **₹22,600** (saves ₹9,000 this month) | Sent by **9 Dec**: "Bill 0457 from the Bengaluru paint distributor isn't in their return yet. Ask them to include it by Friday 11 Dec and you pay ₹22,600 instead of ₹31,600. After Friday you pay ₹31,600 now and get ₹9,000 back in January's return." |
| **B. It is filed after the 11th** (the most likely case once the bad Tuesday arrives on 15 Dec) | Pay ₹31,600 now. If the supplier files by 11 Jan, it is in the December 2B (14 Jan) and claimed in the December 3B (20 Jan). Last date per s.16(4) for an FY 2026-27 invoice = **30 Nov 2027**, or the date the annual return is filed, if earlier | ₹9,000 delayed, not lost, if it appears in time | "Not lost, delayed. If they file by 11 Jan, you get it back in January's return. I'll keep watching until 30 Nov 2027." |
| **C. Ramesh files and deposits cash 5 days late (25 Dec)** | Interest: 18% × 31,600 × 5/365 = **₹77.92 ≈ ₹78** on net cash only (s.50(1) proviso; 21–25 Dec inclusive = 5 days). **If he deposits the challan by 20 Dec and only files late, interest is ₹0** (Rule 88B(1) proviso). Late fee: 5 × (₹25 CGST + ₹25 SGST) = **₹250**, well under the ₹1,000 + ₹1,000 cap (Notification 19/2021-CT) | ≈ **₹328**, or **₹250** if cash is deposited on time | "Filing late costs about ₹328. Deposit the money by Sunday and it's ₹250; file by Sunday and it's ₹0." (If the 57th Council's recommended same-month late-fee waiver is notified, the fee would be ₹0; not law today.) |
| **D. Ramesh hasn't paid the Krishnagiri cement dealer 180 days after the 5 Nov invoice** | Counting from the day after the invoice date, day 180 = **4 May 2027** (3 May if the invoice date is day 1; **CA to confirm the convention**). Credit availed = 10,800 + 10,800 = **₹21,600**, to be paid/reversed (proportionately, if partly paid) "along with interest" in the 3B "for the tax period immediately following" the 180 days. The usual reading is the **May 2027 GSTR-3B, due 20 Jun 2027** (CA to confirm). Interest under s.50(3) runs from the **date of utilisation** (20 Dec 2026, when the November 3B was filed) to reversal (Rule 88B(3)): 182 days → 21,600 × 18% × 182/365 ≈ **₹1,939** (≈ ₹2,585 at 24%; notified rate **UNVERIFIED**). **Re-claimable on payment** via 3B Table 4D(1) and the reclaim ledger (Rule 37; §8) | ₹21,600 reversed + ≈ ₹1,939 interest | "Your cement bill from Krishnagiri turns 180 days old on 4 May. Pay it, or ₹21,600 of credit comes back as tax, plus about ₹1,900 interest." |

Also visible in the example (mechanics, not advice):
- **Wrong sale invoice (R1 bad Tuesday):** Karthik typed ₹64,000 for ₹46,000 of tiles, and it went into the hotel's 2B via Ramesh's GSTR-1. Ramesh can correct **his own liability** in **GSTR-1A after filing GSTR-1 and before filing 3B** (FACT: GSTR-1 FAQ). The **hotel's** 2B shows the correction only in the **next** month (IMS advisory para 4), and the hotel must act on the original record in IMS first. Otherwise a later amendment or credit note is needed (R3).
- **IMS before the 14th:** a record for goods Ramesh never bought would be deemed accepted on the 14th. He can still **reject** it until he files 3B (FACT: IMS advisory).

### 9.5 Outside the demo rate pack (illustration only; not in demo bills, not in §9.1–9.4 totals)

| Case | Figures | Point |
|---|---|---|
| Shop rent ₹25,000 to an unregistered landlord, **reverse charge** (Notification 09/2024-CT(Rate) entry 5AB; current text UNVERIFIED) | 18% → ₹2,250 CGST + ₹2,250 SGST, **paid in cash**; credit claimable in the same 3B subject to §3/§6 | Cash-neutral within the month if the credit is available, but the cash is needed up front and the item is easy to miss |
| Staff Deepavali sweets ₹5,000 at 5% | ₹125 + ₹125 | A s.17(5)(b) category: flag, accountant decides |

### 9.6 Reviewer checklist (for an accountant; done criterion 6 now reads "independently reviewed and fixed; CA review pending")

Please tick or correct:
1. ☐ Rates and scope notes in §9.0, especially the split headings 3305/3306/3401.
2. ☐ S3 (Hosur → Bengaluru contractor, goods moving to Karnataka) and P3 (Bengaluru → Hosur) are IGST; S3 needs an e-way bill.
3. ☐ Utilisation: IGST credit first against IGST, remainder to CGST/SGST in any order; CGST/SGST credit only after IGST credit is exhausted; CGST may pay IGST; SGST pays IGST only when CGST credit is nil; no CGST↔SGST cross-use; Rule 86B not applicable to Ramesh.
4. ☐ P3b: only a supplier filing by the 11th makes it into this month's 2B; otherwise claimable from a later 2B up to 30 Nov 2027 (or the annual return filing date, if earlier).
5. ☐ Interest only on the net cash portion when filed late, at 18%; Rule 88B(1): cash deposited by the due date stops interest.
6. ☐ Late fee ₹25 + ₹25 per day, capped at ₹1,000 + ₹1,000 for preceding-FY turnover up to ₹1.5 cr.
7. ☐ 180-day rule: day-count convention; reversal in the May 2027 3B (due 20 Jun 2027); interest from 20 Dec 2026 under s.50(3)/r.88B(3), and the notified rate; re-claim via 4D(1).
8. ☐ P5: was the shop-floor tiling **capitalised**? Reported as 4A(5) availed, then 4B(1) or 4B(2)?
9. ☐ Rule 37A dates for FY 2026-27 bills (supplier 3B by 30 Sep 2027; reversal by 30 Nov 2027).
10. ☐ Ramesh's profile: QRMP-eligible but monthly by choice; October 3B filed.
11. ☐ Anything a real Hosur trader would do differently.
Reviewer name / date: __________

---

## 10. What this means for the product (PROPOSAL; carried into R3/R8)

1. **The owner's month is four numbers, not a return:** *tax collected* (₹90,600) · *credit confirmed* (₹59,000) · *credit stuck* (₹9,000, with whom, on which bill, until when) · *cash to pay* (₹31,600, by when). That is the khata page. **(Accepted by you 9 Dec as a candidate anchor for the owner's home screen in R8.)**
2. **The dates that drive every nudge (revised after review):** **by the 9th, supplier chase**: "these bills aren't in your suppliers' returns yet; ask them to file by the 11th" (the only window in which a supplier fix changes **this** month's cash). **Before the 14th**, IMS: "anything you don't recognise?" **14th**, 2B arrives: stuck list, re-framed as "back next month if they file by the 11th". **20th**, pay; deposit cash on time even if filing slips. Plus per-bill dates: 180-day payment; 30 Sep / 30 Nov (r.37A, s.16(4)). QRMP profiles swap in the 13th / 25th / 22nd–24th calendar. **Product consequence:** the chase runs **during the month**, against whatever suppliers have filed so far (IMS/2A view, R6), not after the 14th.
3. **Three of the four what-ifs are mechanical and safe to automate** (stuck credit, deadline cost, 180-day clock). **Blocked categories and reverse charge are "flag + accountant decides"**, never auto-concluded.
4. **Every number on the owner screen must open to its evidence:** bill image → extracted line → 2B record → rule (s.16/r.36/r.88A) → arithmetic. That is "invisible but never opaque".
5. **Rule-change moment:** the 57th Council's expired-goods and late-fee recommendations give a real "recommended, not yet law" demo with a before/after on the same bill.

---

### Sources
- CGST Act: [s.9](https://taxinformation.cbic.gov.in/content/html/tax_repository/gst/acts/2017_CGST_act/active/chapter3/section9_v1.00.html) · [s.16](https://taxinformation.cbic.gov.in/content/html/tax_repository/gst/acts/2017_CGST_act/active/chapter5/section16_v1.00.html) · [s.17](https://taxinformation.cbic.gov.in/content/html/tax_repository/gst/acts/2017_CGST_act/active/chapter5/section17_v1.00.html) · [s.49](https://taxinformation.cbic.gov.in/content/html/tax_repository/gst/acts/2017_CGST_act/active/chapter10/section49_v1.00.html) · [s.50](https://taxinformation.cbic.gov.in/content/html/tax_repository/gst/acts/2017_CGST_act/active/chapter10/section50_v1.00.html) (CBIC tax information portal)
- CGST Rules: [r.36](https://taxinformation.cbic.gov.in/content/html/tax_repository/gst/rules/cgst_rules/active/chapter5/rule36_v1.00.html) · [r.37](https://taxinformation.cbic.gov.in/content/html/tax_repository/gst/rules/cgst_rules/active/chapter5/rule37_v1.00.html) · [r.88A](https://taxinformation.cbic.gov.in/content/html/tax_repository/gst/rules/cgst_rules/active/chapter9/rule88a_v1.00.html) · [CGST Rules PDF](https://cbic-gst.gov.in/pdf/cgst-rules-30122017.pdf)
- Rates: Notification 9/2025-Central Tax (Rate), 17 Sep 2025, in force 22 Sep 2025 (local PDFs)
- GSTN: [GSTR-1 FAQ](https://tutorial.gst.gov.in/userguide/returns/GSTR_1.htm) · [GSTR-1A FAQ](https://tutorial.gst.gov.in/downloads/news/creative_faqs_on_gstr1a_fo_cr25785.pdf) · [2B FAQ](https://tutorial.gst.gov.in/userguide/returns/FAQ_gstr2b.htm) · [IMS advisory](https://tutorial.gst.gov.in/downloads/news/revised_advisory_on_ims.pdf) · [IMS FAQ](https://tutorial.gst.gov.in/downloads/news/final_faqs_on_ims_22_09_2024.pdf) · [BoE in IMS advisory](https://tutorial.gst.gov.in/downloads/news/creative_advisory_on_boe_in_ims_final_30th_october_2025.pdf) · [3B guide](https://tutorial.gst.gov.in/userguide/returns/Create_and_Submit_GSTR3B.htm) · [Utilisation FAQ](https://tutorial.gst.gov.in/userguide/returns/Utilization_Principles.htm) · [QRMP FAQ](https://tutorial.gst.gov.in/downloads/news/faq_on_qrmp_iff.pdf) · [QRMP advisory](https://tutorial.gst.gov.in/offlineutilities/returns/QRMP_Advisory.pdf) · [gst.gov.in due dates](https://www.gst.gov.in/)
- CBIC: [Notification 19/2021-CT (late fee)](https://cbic-gst.gov.in/pdf/central-tax/notfctn-19-central-tax-english-2021.pdf) · [Notification 13/2017-CT(Rate) (RCM)](https://cbic-gst.gov.in/hindi/pdf/central-tax-rate/Notification13-CGST.pdf) · [Circular 143/13/2020](https://cbic-gst.gov.in/pdf/Circular_Refund_143_11_2020.pdf) · [Sectoral FAQ](https://cbic-gst.gov.in/sectoral-faq.html) · [Legal services press release](https://cbic-gst.gov.in/pdf/press-release/legal-services-15072017.pdf) · [54th Council press release](https://cbic-gst.gov.in/pdf/Press-Release-54-GSTC-090924.pdf)
- PIB: [55th Council recommendations](https://www.pib.gov.in/PressReleasePage.aspx?PRID=2086873&reg=48&lang=2) · [57th Council recommendations, PRID 2320934](https://www.pib.gov.in/PressReleasePage.aspx?PRID=2320934&lang=1&reg=3) · [Next-Gen GST Process Reforms backgrounder, 9 Oct 2026](https://static.pib.gov.in/WriteReadData/specificdocs/documents/2026/oct/doc_10142_20261009_21430401.pdf)

## Review log

| Date | Reviewer | Findings | What changed |
|---|---|---|---|
| 9 Dec 2026 | Independent AI agent (fresh context; given only this file; instructed to act as a sceptical GST practitioner, recompute every figure, and open every cited source) | **All arithmetic in §2 and §9 recomputed and correct** (₹90,600 / ₹59,000 / ₹31,600; ₹22,600; ₹77.92; ₹250; 4 May 2027; weekdays). Rate pack verified against the notification. **1 critical:** what-if A was impossible as written (a supplier filing after the 11th can't reach this month's 2B; recompute doesn't pick it up). **8 major:** utilisation rules incomplete (CGST→IGST, SGST→IGST, Rule 86B/86A); Rule 37A missing; "credit notes can't be pending" outdated (Oct 2025); reversal/reclaim and RCM statements already exist (not just "coming"); late-fee caps now sourceable; interest conditions missing (s.73/74 proceedings; Rule 88B cash-ledger proviso); P5 3B reporting mechanics; 180-day reversal period and interest basis vague. **13 minor:** citations, QRMP facts (25th verified; 2B quarterly; "2 periods" not "3 months"), GSTR-1A scope and next-month effect, s.17(5) "capitalisation" test, 5AB follow-up notification, self-invoice timing, GTA forward charge, 8206 note, e-way bill on S3, flow-diagram numbers, 2B sequencing, checklist gaps | §2 table (GSTR-1A, IMS credit notes, 2B cut-off/sequencing, RCM citation); flow diagram; §3 (Rule 37A; 7 of 10 checkable); §4.1 (cut-off source; **chase by the 11th**); §4.2 (QRMP facts); §5.1 (full utilisation rules, 86A/86B); §5.2 (interest conditions, Rule 88B); §5.3 (late-fee caps); §6 (capitalisation); §7 (5AB notification, self-invoice, GTA, RCM statement exists); §8 (exists today vs coming); §9.0 (8206); §9.1 (e-way bill); §9.2 (sequencing assumption; P5 as 4A→4B); §9.4 (A reframed to the 11th cut-off; B dates; C with Rule 88B; D with day-count, return, interest ≈ ₹1,939); §9.6 checklist (11 items); §10 item 2 (nudge calendar: chase by the 9th–11th) |

**Status: R2 independently reviewed and fixed; CA review pending.** Items still **UNVERIFIED**: s.50(3) notified rate; Rule 86B detail; Rule 47A / Circular 211 (self-invoice); s.2(82) wording; TN quarterly group (22nd, secondary); 180-day day-count convention; June 2025 "3B liability non-editable" advisory; Notification 07/2025-CT(Rate) primary text.
