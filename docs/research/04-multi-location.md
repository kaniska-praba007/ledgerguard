# R4 — Multi-location: GSTINs, branches, stock transfers and the views an owner wants

LedgerGuard AI · research workstream R4 · Wed 9 Dec 2026 · persona: **P2 Sunil** (2 outlets in Bengaluru, KA + 1 outlet in Hosur, TN)

Labels: **FACT** · **ASSUMED** · **PROPOSAL** · **UNVERIFIED**. Kept brief by design: the hero is single-location, so this file mainly sets **requirements that must not be designed out**.

---

## 1. The legal unit is the GSTIN, and a GSTIN is per state

| Point | Detail | Source |
|---|---|---|
| One registration per state | A business registers **in each state** from which it makes taxable supplies. Within one state, additional shops/godowns are **"additional places of business" on the same GSTIN** | FACT (principle): CGST Act s.22, s.25(1); places of business are amended in registration ([PIB backgrounder 9 Oct 2026](https://static.pib.gov.in/WriteReadData/specificdocs/documents/2026/oct/doc_10142_20261009_21430401.pdf) refers to "amendments to registration particulars" incl. Principal Place of Business). Section text not re-read this session: **UNVERIFIED citation detail** |
| Optional multiple registrations within a state | The law allows separate registrations for places of business within a state (rule 11 conditions) | **UNVERIFIED** this session. Rare for micro; treat as roadmap |
| Branches in different states are **distinct persons** | "branches in different States are considered as distinct persons" | FACT: [CBIC Circular 163/19/2021](https://cbic-gst.gov.in/pdf/Circular-No-163-18-2021-GST.pdf) (citing s.25(4)) |
| Each GSTIN files its own returns and holds its own ledgers | GSTR-1, 3B, 2B, cash and credit ledgers are per GSTIN | FACT by construction of the returns (each return is filed under one GSTIN: [3B guide](https://tutorial.gst.gov.in/userguide/returns/Create_and_Submit_GSTR3B.htm)) |
| **Credit doesn't move across GSTINs by itself** | Karnataka credit can't pay Tamil Nadu tax. It moves only via a taxable supply between the distinct persons (stock-transfer invoice) or via an Input Service Distributor (ISD) for common services | ASSUMED framing from s.49 per-GSTIN ledgers + ISD rules. ISD rules were re-aligned by Notification 05/2026-CT from 1 Nov 2026 (FACT: [CBIC rule 36 footnote](https://taxinformation.cbic.gov.in/content/html/tax_repository/gst/rules/cgst_rules/active/chapter5/rule36_v1.00.html)). Whether ISD registration is now mandatory: **UNVERIFIED** |

## 2. Stock transfers

| Movement | GST treatment | Documents | Source |
|---|---|---|---|
| **Bengaluru outlet → Hosur outlet** (KA GSTIN → TN GSTIN) | A **supply**, even without consideration (Schedule I). Taxable under **IGST**. Value per **Rule 28**: open market value → like kind and quality → rules 30/31. A proviso deems the invoice value to be open market value **where the recipient is eligible for full credit** (CBIC text shows a services-only variant; check) | Tax invoice from the KA GSTIN; **e-way bill** if value > ₹50,000 | FACT: [Circular 163/19/2021](https://cbic-gst.gov.in/pdf/Circular-No-163-18-2021-GST.pdf); [Rule 28](https://taxinformation.cbic.gov.in/content/html/tax_repository/gst/rules/cgst_rules/active/chapter4/rule28_v1.00.html). E-way threshold: R3 E-42 |
| Hosur outlet receives it | Takes IGST credit **on the same conditions as any purchase**, so the KA GSTIN must report it in GSTR-1 for it to reach the TN 2B | Same as any bill | FACT: s.16(2)(aa), r.36(4) (R2 §3) |
| **Bengaluru outlet 1 → Bengaluru outlet 2** (same GSTIN) | Not a supply between distinct persons (same registration) | Movement document (delivery challan). E-way bill can still be required for movement "for reasons other than supply" above threshold | Delivery challan / e-way bill for non-supply movement: **UNVERIFIED** this session (rule 55 / rule 138 text not opened) |

**Sunil's bad Tuesday (R1)** is exactly row 1 done wrong: no invoice, no e-way bill, goods held at the border.

## 3. The views an owner wants (ASSUMED needs → PROPOSAL views)

| View | Legal meaning | What Sunil wants to see | Proposal |
|---|---|---|---|
| **Outlet** (place of business) | None by itself (a tag inside a GSTIN) | Bills captured today per shop; who's not sending bills; stock-transfer sent/received | Each bill and case tagged with an **outlet** |
| **District** | None | Mostly irrelevant for micro; useful for a CA or munim with clients across districts | **OUT** for owners; maybe a CA filter later |
| **State = GSTIN** | **The real unit**: returns, 2B, cash to pay, deadlines | The four numbers (tax collected · credit confirmed · credit stuck · cash to pay) **per GSTIN**, each with its own due date | **Primary view** for multi-state owners |
| **National (PAN)** | Not a GST return unit. Matters for **turnover thresholds** (e-invoice ₹5 cr and QRMP ₹5 cr are aggregate/PAN-level: FACT, [QRMP FAQ](https://tutorial.gst.gov.in/downloads/news/faq_on_qrmp_iff.pdf), [e-invoice overview](https://tutorial.gst.gov.in/downloads/news/e_invoice_overview.pdf)) | "How much am I paying in total? How much is stuck?" plus threshold warnings | A **management sum** clearly labelled "total across GSTINs; each state pays separately". Never net one state's credit against another's tax |

**Reconciling stock transfers between own GSTINs** is a high-value, low-risk check (PROPOSAL): every transfer out of KA must appear as an inward record in TN's 2B. The "supplier" is Sunil himself, so the chase is internal ("Imran, the 3 Dec transfer isn't in Hosur's 2B").

## 4. How returns and credits roll up (FACT-based summary)

```
PAN (Sunil Agarwal)  ── thresholds only (₹5 cr e-invoice, ₹5 cr QRMP): aggregate turnover
 ├─ GSTIN 29… (Karnataka)  → own GSTR-1, 2B, 3B, cash & credit ledgers, due dates
 │    ├─ outlet: Jayanagar        (tag)
 │    └─ outlet: Electronic City  (tag)
 └─ GSTIN 33… (Tamil Nadu) → own GSTR-1, 2B, 3B, cash & credit ledgers, due dates
      └─ outlet: Hosur            (tag)
 Inter-GSTIN: stock-transfer invoices (IGST) and ISD distribution only
```

## 5. Decision for the prototype (PROPOSAL)

- **Requirement (IN, invisible):** every record carries **GSTIN + outlet tag** from day one, and totals are **never** mixed across GSTINs. This costs nothing now and avoids a redesign.
- **Mock (ROADMAP card):** one "Your businesses" screen showing 2 GSTINs side by side with the four numbers each, and a stock-transfer check ("3 Dec transfer ₹1.4 lakh: e-way bill? in Hosur's 2B?"). Shown as roadmap; not clickable deeper.
- **OUT:** district view, ISD, multiple registrations in one state, consolidated management accounts.

### Sources
[CBIC Circular 163/19/2021](https://cbic-gst.gov.in/pdf/Circular-No-163-18-2021-GST.pdf) · [Rule 28](https://taxinformation.cbic.gov.in/content/html/tax_repository/gst/rules/cgst_rules/active/chapter4/rule28_v1.00.html) · [Rule 36 (ISD footnote, Notification 05/2026)](https://taxinformation.cbic.gov.in/content/html/tax_repository/gst/rules/cgst_rules/active/chapter5/rule36_v1.00.html) · [QRMP FAQ](https://tutorial.gst.gov.in/downloads/news/faq_on_qrmp_iff.pdf) · [E-invoice overview](https://tutorial.gst.gov.in/downloads/news/e_invoice_overview.pdf) · [3B guide](https://tutorial.gst.gov.in/userguide/returns/Create_and_Submit_GSTR3B.htm) · [PIB backgrounder 9 Oct 2026](https://static.pib.gov.in/WriteReadData/specificdocs/documents/2026/oct/doc_10142_20261009_21430401.pdf)
