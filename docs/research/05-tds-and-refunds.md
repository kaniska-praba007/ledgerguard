# R5 — TDS/TCS (income tax and GST) and GST refunds: who is affected, and what the prototype does

LedgerGuard AI · research workstream R5 · Wed 9 Dec 2026

Labels: **FACT** · **ASSUMED** · **PROPOSAL** · **UNVERIFIED**. "How many micro-enterprises" estimates are **ASSUMED** (no official breakdown found). 3.1 names "TDS" among the owner's paperwork hours (FACT: problem statement), so we must at least say what we do about it.

---

## 1. A big change first: the Income-tax Act, 2025 is in force

- **FACT:** the Income-tax Act, 2025 came into force on **1 April 2026**. Amounts paid or credited **on or before 31 March 2026** stay under the 1961 Act. TDS provisions (old ss.192–194T) are consolidated into **s.392 and s.393**, with s.393 holding three tables (residents, non-residents, any person). Deductors quote the **table item of s.393** (s.394 for TCS) instead of old section numbers. CBDT's FAQ says rates and thresholds were **retained**, subject to Budget 2026 changes effective 1 Apr 2026 (FACT: [CBDT FAQs on Interplay and Transition](https://www.incometaxindia.gov.in/documents/81799/11848482/FAQs-on-Interplay-and-Transition.pdf/05f80c1a-073c-a5d7-fb6f-55509242be53?t=1774082865717); [Gazette, Income-tax Act 2025](https://egazette.gov.in/WriteReadData/2025/265620.pdf); [Budget 2026 FAQs](https://www.incometaxindia.gov.in/documents/20117/15766092/FAQs-Budget-2026+Updated.pdf/daf54d14-aca9-c4ea-b786-598fd2f8d4c4)). The FAQs **conflict** on at least one Budget 2026 rate (Table 6(i)), so specific rates are **UNVERIFIED** until checked against the enacted Finance Act.
- **Product consequence:** any TDS feature built on old section names (194C, 194J, 194Q…) is already out of date. **This is another real "rules keep changing" example**, and a reason **not** to build TDS in 2 days.

## 2. Income-tax TDS/TCS relevant to small traders

| Provision (old name → now s.393 table item) | What it is | Micro-trader relevance (ASSUMED) | How many micro-enterprises (ASSUMED) | Prototype |
|---|---|---|---|---|
| **Purchase of goods (old 194Q)** | Buyer with turnover > ₹10 crore deducts 0.1% on purchases from a seller above ₹50 lakh/yr | **Ramesh as buyer: no** (turnover ~₹1 cr). **As seller to a big buyer:** his receipts arrive short by 0.1%, and the credit shows in his tax statement | Few. Mostly suppliers to large distributors/retail chains | **OUT**; possibly a roadmap "payment came short by 0.1%: TDS" explainer |
| **Contractor payments (old 194C)** | Payer deducts on payments to contractors above thresholds | Ramesh's B2B customers are **contractors** (buying goods, not contracts), so usually not. Relevant to **service providers** and transporters | Moderate among service/transport micro-firms | **ROADMAP** (service-provider profile) |
| **Professional/technical fees (old 194J)** | 10% above ₹50,000/yr (secondary; one source says ₹30,000) | Paying the CA: usually below threshold or payer not covered | Low | **OUT** |
| **Rent (old 194-I / 194-IB)** | 10% on land/building above ₹50,000/month; 2% for individuals/HUF above ₹50,000/month (secondary) | Ramesh's rent ₹25,000/month → below threshold | Low for micro shops | **OUT** |
| **E-commerce (old 194-O)** | E-commerce operator deducts on sellers' payouts (rate reduced to 0.1% per secondary sources: **UNVERIFIED**) | Online sellers only | Growing; see GST TCS below | **ROADMAP** (e-commerce profile) |
| **TCS on sale of goods (old 206C(1H))** | Reported omitted from 1 Apr 2025 (**UNVERIFIED** this session) | — | — | **OUT** |

Secondary sources for the s.393 mapping: [easevalue](https://easevalue.com/income-tax-act-2025/section-393-tax-deducted-at-source), [taxgarden](https://taxgarden.in/blog/income-tax-act-2025-section-393-tds-new-numbers-old-194c-194j-194q), [ganak](https://ganak.net/blog/tds-rates-fy-2026-27-complete-section-by-section-chart/). Treat all rates and thresholds as **UNVERIFIED** until checked against the CBDT [TDS rate chart](https://wm.incometaxindia.gov.in/web/guest/w/tds-rates).

**Takeaway (PROPOSAL):** for a regular-scheme **trader** like Ramesh, income-tax TDS is mostly **something done to him** (by large buyers), not something he must do. It is low frequency and was just renumbered. **Leave it out of the prototype; show one roadmap card.**

## 3. GST TDS and GST TCS (not the same thing as income-tax TDS)

| | GST TDS (CGST Act s.51) | GST TCS (CGST Act s.52) |
|---|---|---|
| Who deducts/collects | Government departments, local authorities, notified bodies, paying suppliers under a contract > **₹2.5 lakh** | **E-commerce operators** (marketplaces) on sellers' net taxable supplies |
| Rate | **1%** under CGST (the CBIC FAQ states "1% of the total payment"); with the matching SGST share, 2% total is the commonly stated figure (**UNVERIFIED** total) | Up to **1%** per the Act, as notified (FACT, [CBIC TCS FAQ](https://cbic-gst.gov.in/pdf/FAQs-TCS-30-11-2018.pdf)). The current rate (reported cut to 0.5% total from 10 Jul 2024): **UNVERIFIED** |
| How the supplier gets it back | Deductor files **GSTR-7**; amount credited to the supplier's **electronic cash ledger**; certificate in **GSTR-7A** | Operator files **GSTR-8**; credited to the seller's **cash ledger**. Excess can be refunded (s.54) | 
| Source | [CBIC FAQ on GST](https://cbic-gst.gov.in/aces/Documents/faq-on-gst.pdf); [Rule 67](https://taxinformation.cbic.gov.in/content/html/tax_repository/gst/rules/cgst_rules/active/chapter8/rule67_v1.00.html) | [CBIC TCS FAQ](https://cbic-gst.gov.in/pdf/FAQs-TCS-30-11-2018.pdf); [GSTR-8 FAQ](https://tutorial.gst.gov.in/userguide/returns/FAQs_GSTR-8.htm) |
| Micro relevance (ASSUMED) | Hardware suppliers to municipal or panchayat works; small contractors. Niche | Every small seller on Amazon/Flipkart/Meesho/ONDC-type platforms. **Growing.** The 57th Council recommended a **simplified PAN-based registration** for small e-commerce sellers passing ITC ≤ ₹2.5 lakh/month in states other than their home state (FACT: [PIB backgrounder](https://static.pib.gov.in/WriteReadData/specificdocs/documents/2026/oct/doc_10142_20261009_21430401.pdf); status UNVERIFIED) |
| Prototype | **OUT** (roadmap note) | **ROADMAP**: e-commerce seller profile; "TCS credited ₹X to your cash ledger; use it or claim refund" |

## 4. GST refunds: types and who qualifies

General rule: refunds are claimed under s.54, mostly in **FORM GST RFD-01**. A CA/CMA certificate is needed above **₹2 lakh**, and refunds **below ₹1,000** are not paid. The 57th Council recommended applying the ₹1,000 floor to the **total** across CGST, SGST and IGST (FACT: [CBIC rules/circulars via search](https://taxinformation.cbic.gov.in/content/html/tax_repository/gst/rules/cgst_rules/active/chapter10/rule89_v1.00.html); [PIB backgrounder](https://static.pib.gov.in/WriteReadData/specificdocs/documents/2026/oct/doc_10142_20261009_21430401.pdf)).

| Refund type | Who qualifies | Source | Micro-enterprises affected (ASSUMED) | Prototype |
|---|---|---|---|---|
| **Excess balance in electronic cash ledger** | Anyone with surplus cash (overpaid challan, TDS/TCS credits); also via the return. **57th Council: to become automatic** | FACT: r.89 ([rule 89](https://taxinformation.cbic.gov.in/content/html/tax_repository/gst/rules/cgst_rules/active/chapter10/rule89_v1.00.html)); PIB backgrounder ("Refunds of excess cash ledger balances would become automatic"), status UNVERIFIED | Common but small amounts (wrong challan heads) | **ROADMAP** nudge: "₹2,300 sitting in your cash ledger" |
| **Inverted duty structure** (tax on inputs higher than on outputs) | Unutilised credit from goods inputs. **Input services added from 1 Nov 2026**, capital goods from 1 Apr 2027 (spread over 60 months), per the 57th Council (FACT: PIB backgrounder Table 1). Notified status for 1 Nov 2026: **UNVERIFIED** (secondary sources say Notification 03/2026-CT brought Finance Act 2026 provisions into force on 1 Nov 2026) | [Rule 89](https://taxinformation.cbic.gov.in/content/html/tax_repository/gst/rules/cgst_rules/active/chapter10/rule89_v1.00.html); [PIB](https://static.pib.gov.in/WriteReadData/specificdocs/documents/2026/oct/doc_10142_20261009_21430401.pdf) | **Small manufacturers** selling 5% goods using 18% inputs. Example: **Shabana (P5)**, namkeen at 5% (FACT, Sch I) with packaging film and gas at higher rates (ASSUMED). Not Ramesh (5%→5%, 18%→18%) | **ROADMAP**: "credit piling up month after month" detector |
| **Exports without payment of IGST (under LUT)** → refund of unutilised credit | Exporters with LUT in RFD-11 | FACT: IGST Act s.16(3); [GSTN refund guide](https://tutorial.gst.gov.in/userguide/refund/Refund_of_ITC_paid_on_Exports_of_Goods_and_Services.htm) | Few micro (craft/textile exporters) | **OUT** (exporter profile roadmap) |
| **Exports with payment of IGST** → refund of IGST | Exporters of goods: **shipping bill is deemed the refund application** once the export manifest and return are filed; services: RFD-01 | FACT: [Circular 125/44/2019](https://cbic-gst.gov.in/pdf/circular-cgst-125.pdf); [IGST s.16](https://taxinformation.cbic.gov.in/content/html/tax_repository/gst/acts/2017_IGST_Act/active/chaptervii/section16_v1.00.html) | Few micro | **OUT** |
| **Supplies to SEZ / deemed exports** | SEZ suppliers; deemed-export recipients/suppliers | CBIC refund categories (via search: [CBIC refund rules page](https://cbic-gst.gov.in/gst-refund-rules.html)) | Very few | **OUT** |
| **Wrong tax head** (paid CGST+SGST where IGST was due, or vice versa) | Taxpayer who paid under the wrong head | CBIC refund categories (s.77: **UNVERIFIED** text) | Occasional; links to R3 E-06 | **OUT** (R3 flags the error upstream) |
| **Excess payment of tax / tax on cancelled advances / unregistered persons** | Various | CBIC refund categories | Rare | **OUT** |

**System-based refunds:** the 57th Council recommended system-based processing (and, for zero-rated supplies, automated sanction "without officer intervention") from the **April 2027 return period** (FACT: [PIB PRID 2320934](https://www.pib.gov.in/PressReleasePage.aspx?PRID=2320934&lang=1&reg=3) via search; backgrounder). Status: UNVERIFIED.

## 5. Decisions (PROPOSAL)

| Item | In prototype | Roadmap card | Out | Why |
|---|---|---|---|---|
| Income-tax TDS (s.393) | | ✓ ("money arrived short? here's why") | | Low frequency for traders; just renumbered; rates conflict |
| GST TDS (s.51) | | | ✓ | Niche (government suppliers) |
| GST TCS (s.52) | | ✓ e-commerce seller profile | | Growing segment; matches the R8 coverage map |
| Excess cash ledger refund | | ✓ nudge | | Cheap, real money, becoming automatic |
| Inverted duty refund | | ✓ small-manufacturer profile | | Real for P5-type manufacturers; needs monthly credit history |
| Export / SEZ refunds | | | ✓ (exporter profile later) | Few micro exporters; heavy process |

**Net:** nothing in R5 enters the 2-day build. **One roadmap card each** for "TDS explainer", "e-commerce TCS" and "refund detector". The pitch line: *"TDS and refunds are where the rules changed most this year (new Income-tax Act from 1 Apr 2026; refund reforms from Nov 2026 to Apr 2027). We built the rule-pack mechanism first, so these slot in as profiles, not rewrites."*

### Sources
- [CBDT FAQs on Interplay and Transition](https://www.incometaxindia.gov.in/documents/81799/11848482/FAQs-on-Interplay-and-Transition.pdf/05f80c1a-073c-a5d7-fb6f-55509242be53?t=1774082865717) · [Budget 2026 FAQs](https://www.incometaxindia.gov.in/documents/20117/15766092/FAQs-Budget-2026+Updated.pdf/daf54d14-aca9-c4ea-b786-598fd2f8d4c4) · [Income-tax Act 2025 gazette](https://egazette.gov.in/WriteReadData/2025/265620.pdf) · [CBDT TDS rate chart](https://wm.incometaxindia.gov.in/web/guest/w/tds-rates)
- [CBIC FAQ on GST](https://cbic-gst.gov.in/aces/Documents/faq-on-gst.pdf) · [CBIC TCS FAQ](https://cbic-gst.gov.in/pdf/FAQs-TCS-30-11-2018.pdf) · [GSTR-8 FAQ](https://tutorial.gst.gov.in/userguide/returns/FAQs_GSTR-8.htm) · [Rule 67](https://taxinformation.cbic.gov.in/content/html/tax_repository/gst/rules/cgst_rules/active/chapter8/rule67_v1.00.html) · [Rule 89](https://taxinformation.cbic.gov.in/content/html/tax_repository/gst/rules/cgst_rules/active/chapter10/rule89_v1.00.html) · [CBIC refund rules](https://cbic-gst.gov.in/gst-refund-rules.html) · [Circular 125/44/2019](https://cbic-gst.gov.in/pdf/circular-cgst-125.pdf) · [IGST s.16](https://taxinformation.cbic.gov.in/content/html/tax_repository/gst/acts/2017_IGST_Act/active/chaptervii/section16_v1.00.html) · [GSTN export refund guide](https://tutorial.gst.gov.in/userguide/refund/Refund_of_ITC_paid_on_Exports_of_Goods_and_Services.htm)
- [PIB 57th Council, PRID 2320934](https://www.pib.gov.in/PressReleasePage.aspx?PRID=2320934&lang=1&reg=3) · [PIB backgrounder 9 Oct 2026](https://static.pib.gov.in/WriteReadData/specificdocs/documents/2026/oct/doc_10142_20261009_21430401.pdf)
- Secondary (s.393 mapping): [easevalue](https://easevalue.com/income-tax-act-2025/section-393-tax-deducted-at-source) · [taxgarden](https://taxgarden.in/blog/income-tax-act-2025-section-393-tds-new-numbers-old-194c-194j-194q) · [ganak](https://ganak.net/blog/tds-rates-fy-2026-27-complete-section-by-section-chart/)
