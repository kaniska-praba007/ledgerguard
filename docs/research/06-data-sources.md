# R6 · Data sources: what LedgerGuard can get, legally, and what the prototype uses

*LedgerGuard AI research, 9 Dec 2026. Labels: **FACT** (cited source), **ASSUMED** (our belief about users), **PROPOSAL** (recommendation), **UNVERIFIED**. The full sourced report, with about 158 links, is the appendix below (copied from `reports/GST data sources and access.md`). The notes behind it are in `research_notes/GST data sources and access/`.*

## 0. Bottom line

1. **No live GST data is available to us for the demo.** GSTR-2B, 2A, IMS and GSTR-1/3B can only be reached through a licensed GSP/ASP after the taxpayer's OTP consent. The portal's terms prohibit scraping (FACT, appendix §2).
2. **The prototype uses four kinds of input, each labelled on screen:**
   - **USER-UPLOADED:** the owner's own 2B JSON/Excel, the IMS Excel, Tally/Vyapar exports, and bank or UPI statements.
   - **SYNTHETIC:** supplier filing status, demo months, and IMPG rows.
   - **DERIVED RULE PACK:** the 10-HSN rate pack, state codes, the GSTIN check digit, the due-date calendar and an advisory list.
   - **LIVE:** the data.gov.in pincode file, the e-Invoice QR Verifier, and the messaging channel.
3. **The most valuable signal is not available.** There is no lawful free source for a supplier's filing status or frequency (monthly or QRMP). It stays SYNTHETIC in the demo and becomes a paid production dependency.

## 1. Every dataset: source, access route and what the prototype uses

The appendix §1 table is the authoritative per-dataset row: official source, API route, terms and scraping, public download, owner holds, and prototype label. **Every dataset there has a source and access route, or is labelled synthetic (done criterion 4).** Corrections from R2's review, which supersede the report:

| Report says UNVERIFIED | Now | Where |
|---|---|---|
| Rates for the 10 demo items | **Checked** against Notification 9/2025-CT(Rate) by us and by the independent reviewer. A CA should still confirm | R2 §9.0 |
| Effective date (17 vs 22 Sep 2025) | **22 Sep 2025** (notification dated 17 Sep). Keep the "not a statement of law" footer | R2 §9.0, R1 §3 |
| Due dates (11th / 13th / 20th / 25th) | **FACT** from gst.gov.in, the GSTR-1 FAQ and the QRMP FAQ. The 2B cut-off for monthly suppliers is the 11th | R2 §4 |
| TN state code 33 | Still **UNVERIFIED**. Check the e-invoice state master before demo data is made | R1 §4 |

## 2. New requirement from the R2 review: when the data must arrive (PROPOSAL)

R2's critical finding says a supplier who files after the 11th misses **this** month's 2B. So the money-saving chase must run **before the 11th**. It must work from whatever suppliers have already filed, not from the 2B that arrives on the 14th.

- **Data need:** a **mid-month view** of suppliers' filed records. The candidates are the IMS records or the GSTR-2A, uploaded by the munim around the **8th–9th**. Whether IMS shows records once a supplier saves or files is **UNVERIFIED**; the GSTR-2A is dynamic (FACT, appendix §1).
- **Demo:** two uploads. On the **9th**, the IMS/2A view gives the "chase now" list. On the **14th**, the 2B gives the "stuck" list.
- **Production:** the same pulls, via a GSP with OTP consent.

## 3. Data per screen in the mock (PROPOSAL, feeds R8)

| Mock moment | Data | Label shown |
|---|---|---|
| Bill captured by photo or voice | A bill photo (synthetic, or the team's own). One real QR e-invoice verified with the official app | SAMPLE / LIVE (QR) |
| "Bill 0457 isn't in the supplier's return yet" (9 Dec) | Synthetic IMS/2A upload | SYNTHETIC |
| Owner's four numbers (₹90,600 / ₹59,000 / ₹9,000 / ₹31,600) | Synthetic 2B, R2 §9 | SYNTHETIC |
| Supplier reliability ("files late 3 of the last 6 months") | Synthetic filing history | SYNTHETIC: production needs a paid API |
| 180-day clock on the cement bill | Synthetic UPI/bank statement | SAMPLE |
| Rate check on 3305/3306/3401 split headings | Rate pack | RULE PACK: "derived from Notification 9/2025-CT(Rate); not a statement of law" |
| IGST vs CGST+SGST by place | Pincode file (Hosur, Bengaluru) | LIVE (GODL attribution) |

## 4. Constraints that shape the product (FACT → PROPOSAL)

- **Supplier messages go from the owner, as drafts he approves.** Proprietor suppliers are third parties under DPDP (Rules notified 14 Nov 2025; core duties from ~May 2027). The owner sends from his own WhatsApp (appendix §5). The R7 report's "LedgerGuard business number on the owner's behalf" is **production-only and needs legal review**.
- **Stay narrowly about bills and GST.** WhatsApp has banned general-purpose AI assistants since 15 Jan 2026. Never ask for account numbers in chat. Nudges outside the 24-hour window must be paid utility templates (appendix §2).
- **IMS actions stay human.** LedgerGuard recommends; the munim or owner clicks Accept/Reject on the portal or in the IMS Excel tool.
- **The data cost of the prototype is near zero.** Unit costs (₹5/call GSP; ₹0.10–0.22 per GSTIN check; ~₹0.12 per WhatsApp utility message, UNVERIFIED) go in a "unit economics" note only.

## 5. Gaps still open (UNVERIFIED; to close before or at the build)
1. TN state code 33.
2. Whether IMS shows supplier records once saved or only once filed (this decides the 9th chase list).
3. The Excel download formats for 2B and 2A.
4. Whether IMS actions can be taken via GSP API.
5. The bill-format mix (paper vs QR e-invoice) for a Hosur trader: **ask in the 10 Dec calls** (call script Q2).
6. Telegram bot terms.

---

# Appendix: full sourced report (unchanged copy)

## Owners' own downloads beat every GST API for LedgerGuard

**Bottom line.** No GST dataset gives a student team legal, live, programmatic access within a hackathon. Every taxpayer-data API (GSTR-2B, GSTR-2A, IMS, GSTR-1/1A/IFF, GSTR-3B) is reachable only through a licensed GST Suvidha Provider (GSP) and its Application Service Provider (ASP), and only after the taxpayer gives OTP consent. Scraping the GST portal is named in its Terms as an unauthorised activity under Section 43 of the IT Act. So LedgerGuard's prototype should run on three kinds of input. The first is **files the hero trader or his accountant download themselves** (GSTR-2B JSON/Excel, the IMS offline Excel tool, Tally, Vyapar, myBillBook or Zoho exports, bank and UPI statements). The second is **synthetic data** built to the published layouts, labelled on screen as synthetic. The third is **small derived rule packs** (the 10-HSN rate pack, state codes, the GSTIN check digit, the due-date calendar), each row citing its notification. The only live sources a team can lawfully use today are open data (the data.gov.in pincode directory under GODL-India), the free, login-free **e-Invoice QR Code Verifier** for bills that carry an IRP-signed QR, and the WhatsApp Business Platform (or Telegram) as the capture channel. Live GSTN access, Account Aggregator access and supplier filing-status lookups are production routes. The demo should name them as such rather than fake them.

Labels used throughout: **FACT** = backed by the cited source. **UNVERIFIED** = from background knowledge, secondary snippets, or sources that conflict; check before relying on it. **PROPOSAL** = our recommendation for the prototype. Vendor statements are marked **[VENDOR CLAIM]**.

---

### 1. One-page summary: every dataset, its route, and what the prototype uses

| Dataset | Official live source | API & access route | Terms / scraping | Public download | Owner already holds | Prototype uses |
|---|---|---|---|---|---|---|
| **GSTR-2B** (static monthly ITC statement) | gst.gov.in, Returns Dashboard | Taxpayer API through a GSP/ASP only, with OTP consent (FACT). Third-party wrappers resell it [VENDOR CLAIM] | Portal scraping prohibited (FACT) | No. Specimen layout only via the Matching Offline Tool (FACT) | Yes: JSON/Excel download after login (FACT for JSON; Excel UNVERIFIED) | **USER-UPLOADED** (the hero's own 2B) plus **SYNTHETIC** demo months |
| **IMS records and actions** (accept / reject / pending) | gst.gov.in IMS dashboard (live since Oct 2024, secondary source) | GSP API availability UNVERIFIED. An Excel offline tool exists (secondary source) | Same portal T&C. Actions must be taken by the taxpayer | No | Yes: the IMS offline Excel tool | **USER-UPLOADED** IMS Excel plus **SYNTHETIC** action states. The app *recommends* actions; the user takes them on the portal |
| **GSTR-2A** (dynamic view) | gst.gov.in | GSP/ASP only | Scraping prohibited | No | Yes: JSON/Excel (UNVERIFIED) | **SYNTHETIC** (optional; 2B is the legal anchor) |
| **Own GSTR-1 / 1A / IFF, GSTR-3B** | gst.gov.in | GSP/ASP Returns API (FACT). Also Account Aggregator FI type "GSTR1_3B" for regulated FIUs (FACT) | Scraping prohibited | No | Yes: portal downloads (UNVERIFIED) and accounting-tool GSTR-1 JSON (FACT) | **USER-UPLOADED** (tool export) or **SYNTHETIC** |
| **GSTIN verification, supplier filing status and frequency** | gst.gov.in "Search Taxpayer" (captcha-gated) | Developer portal "Public APIs", still through GSP auth (FACT). Commercial verification APIs [VENDOR CLAIM] | Captcha bypass and bots prohibited (FACT) | No | Partly: supplier GSTINs appear in the hero's own 2B | **DERIVED RULE PACK** (format and check-digit validation only) plus **SYNTHETIC** filing status. No live lookup |
| **E-invoice IRN / QR verification** | einvoice.gst.gov.in "Search IRNs"; e-Invoice QR Code Verifier app | App needs no login and works offline (FACT). NIC sandbox is self-registered and needs a GSTIN (FACT) | App is free for anyone. Portal T&C apply | Not applicable | Yes: the QR printed on supplier e-invoices | **LIVE** (scan real QR bills with the official app, or check the signature offline) plus **SYNTHETIC** QR bills |
| **E-way bill** | ewaybillgst.gov.in | Direct API or GSP (UNVERIFIED). Credentials shared with e-invoice [VENDOR CLAIM] | Not fetched (UNVERIFIED) | No | Sometimes: the EWB number on the bill | **SYNTHETIC** field only (out of scope for the hero story) |
| **GST rate schedules** | CBIC Notification 9/2025-CT(R) and 10/2025-CT(R) (PDF/HTML) | No official rate API found (FACT) | CBIC: linking allowed, framing not, "not a statement of law" (FACT) | PDF/HTML only; no CSV found (FACT) | No | **DERIVED RULE PACK**: 10 HSN rows, each citing its schedule entry, effective 22 Sep 2025 |
| **HSN/SAC master** (with description scope) | GST portal "Search HSN Code" (pre-login) | Interactive search plus Excel download; no API (FACT) | No open licence stated (FACT) | Yes: HSN Directory Excel (codes and descriptions, including SAC) (FACT) | No | **LIVE file** (downloaded Excel, used for code validity) plus **DERIVED RULE PACK** |
| **State codes and GSTIN check digit** | E-invoice "Search Master Codes"; no official algorithm published | Lookup only (FACT) | Not stated | Third-party copies of the state master (vendor) | No | **DERIVED RULE PACK** (state table plus Luhn mod 36 from python-stdnum) |
| **Due-date calendar** | gst.gov.in "Upcoming Due Dates" widget; CBIC extension notifications | None machine-readable found (FACT) | Portal T&C | No ICS/CSV/JSON (FACT) | No | **DERIVED RULE PACK**, hand-curated with notification citations |
| **Notifications, circulars, advisories feed** | cbic-gst.gov.in "What's New"; tutorial.gst.gov.in advisory PDFs; PIB | No official RSS found (FACT). Unofficial TaxTMI RSS | CBIC: no reuse licence. PIB: reproduction allowed free of charge (FACT) | PDFs/HTML | No | **DERIVED RULE PACK** (a curated list of advisories the demo cites) |
| **Pincode / place** | data.gov.in All India Pincode Directory (Dept of Posts, monthly) | Official data.gov.in API with a key (FACT) | GODL-India: commercial use with attribution (FACT) | Yes: CSV/API, about 157k rows (FACT) | Own address only | **LIVE** (GODL download; Hosur rows) |
| **Bank statements and UPI exports** | The owner's bank and UPI apps; AA bank FI for regulated FIUs | Owner download (Paytm PDF/Excel documented) [VENDOR CLAIM] | App and bank terms; no scraping | No | **Yes** | **USER-UPLOADED** (or **SYNTHETIC** statement) |
| **Account Aggregator (GST returns as an FI type)** | GSTN as FIP (RBI, 23 Nov 2022) via an AA | Only regulated FIUs, or via a TSP such as Setu (FACT) | RBI AA consent artefact | No | Not applicable | **Not used.** Named as a production route; a TSP sandbox with mock data at most |
| **Accounting-tool exports** (Tally, Vyapar, myBillBook, Zoho) | The tools themselves | Owner export (FACT for Tally; GSTR-1 JSON FACT for the others) | Vendor terms | No | **Yes** | **USER-UPLOADED** (Tally Day Book / purchase register) or **SYNTHETIC** |
| **WhatsApp Business Platform / Telegram (channel)** | Meta Cloud API; Telegram Bot API | Cloud API (inbound free; 24-hour window; paid templates) (FACT). Telegram Bot API is free, with a 20 MB download cap | General-purpose AI assistants banned; business-specific bots allowed (FACT) | Not applicable | The owner's chats | **LIVE** channel with test numbers and consenting demo users |
| **Customs Bill of Entry to IMPG** | ICEGATE to GST system to GSTR-2A/2B import sections | No importer-side API; visible only via 2A/2B (UNVERIFIED) | Not applicable | No | In the importer's 2B | **SYNTHETIC** IMPG rows (the hero is not an importer) |

---

### 2. Dataset groups in detail

#### GSTR-2B, IMS and GSTR-2A are locked behind GSP consent, but the owner can download them

**FACT.** GSTN says GSPs and their ASPs integrate "with the core GST System using the APIs". ASPs can fetch, process and store taxpayer data only "if the concerned taxpayer provides them with OTP based consent". The taxpayer must first enable access under My Profile > "Manage API Access". The same GSTN advisory announces "View Logs" and "Revoke" controls, but says their exact dates "shall be published vide respective advisories" ([GSTN advisory, 29 Sep 2025](https://tutorial.gst.gov.in/downloads/news/taxpayer_advisory_on_transparency_of_data_access_via_gsp_api.pdf)). An earlier advisory promised email and SMS alerts to the authorised signatory whenever an ASP obtains consent ([17 Jul 2025 advisory, third-party copy](https://gstsafar.com/wp-content/uploads/2025/07/GST-Advisory-on-API-Access.pdf); [Taxmann](https://www.taxmann.com/post/blog/gstn-to-launch-otp-alerts-and-access-controls-for-asp-data-use)). Vendors say the access window runs from 6 hours to 30 days, and a GSP-ASP pair must be authorised for each GSTIN [VENDOR CLAIM] ([Sovos](https://sovos.com/in/wiki/knowledge-base/enable-api-access/); [Quicko](https://learn.quicko.com/gst-portal-manage-api-access); [Tally](https://tallysolutions.com/gst/how-to-view-and-manage-asp-access-on-the-gst-portal/)). **UNVERIFIED:** Tally reports a 30 Sep 2026 deadline for selecting a GSP-ASP pair ([Tally](https://tallysolutions.com/gst/gsp-selection-tallyprime/); [Tally](https://tallysolutions.com/gst/gst-portal-to-notify-taxpayers-about-asp-access-what-changes-for-businesses/)), while a blog says no rollout advisory had been issued by September 2026 ([agentropic.ai](https://agentropic.ai/finance/blog/gst-portal-api-access-denied-fix/)).

**Sandbox access is slow.** The GSTN developer portal lists Taxpayer, Public and IRP API groups. Its pages are JavaScript shells, and the footer reads "Site Last Updated on 25-01-2017" ([GST Developer Portal](https://developer.gst.gov.in/apiportal/); [How To Start](https://developer.gst.gov.in/apiportal/howToStart)). ClearTax says GSTN "processes the request fortnightly" for sandbox credentials [VENDOR CLAIM, about 3.5 years old] ([ClearTax GSP API](https://docs.cleartax.in/cleartax-docs/gst-gsp-api/gst-gsp-api-reference)). Sandbox.co.in requires onboarding "as an ASP with Quicko GSP" [VENDOR CLAIM] ([Sandbox](https://developer.sandbox.co.in/api-reference/gst/overview)). A 2017 GSP forum thread disagreed on whether public APIs are open to non-GSPs ([Google Group, 2017](https://groups.google.com/g/gst-suvidha-provider-gsp-discussion-group/c/sWMXIRHY12w)). Third-party wrappers sell a GSTR-2B fetch on top of GSP access [VENDOR CLAIM] ([gstinapi.in](https://www.gstinapi.in/gst-return-api/gstr-2b-api)).

**How IMS feeds GSTR-2B (FACT, secondary sources).** Accepted records go to "ITC Available" and rejected records to "ITC Rejected". Pending records are excluded. Records with no action are deemed accepted when the draft GSTR-2B is generated, normally on the **14th** for monthly filers. Recipients can change an action before filing GSTR-3B, but must then recompute 2B ([bharattax.co](https://bharattax.co/gst/guides/invoice-management-system-and-gstr-2b); [ClearTax IMS](https://cleartax.in/s/invoice-management-system-ims-under-gst)). GSTN reportedly released an MS-Excel IMS offline tool for single or bulk actions (advisory dated 21 Apr 2026, not retrieved; secondary) ([clevercoins.org](https://clevercoins.org/invoice-management-system-ims-on-gst-portal/); [regitom.com](https://www.regitom.com/gst-invoice-management-system-ims-guide-2026)). For early IMS behaviour see the GSTN advisory copies ([taxreply](https://taxreply.com/gst/GSTN_Advisory_regarding_IMS__Invoice_Management_System__during_initial_phase_of_its_implementation-1459.html); [TaxTMI](https://www.taxtmi.com/news?id=28009)).

**What the owner already holds.** Taxpayers download the GSTR-2B JSON after login (Returns Dashboard > GSTR-2B > Download JSON). The Matching Offline Tool is downloadable before login ([GST Matching tool PDF](https://tutorial.gst.gov.in/downloads/matchingtool.pdf); [TaxGuru FAQ](https://taxguru.in/?p=740059)). **UNVERIFIED:** the Excel download of 2B, the JSON/Excel downloads of 2A, and whether IMS actions are exposed via GSP APIs. **No official GSTR-2B JSON schema has been published.** A community gist says so for GSTR-1 and offers a reverse-engineered schema ([GitHub gist](https://gist.github.com/the-solipsist/d60d4ec9dea279406916b604555ac21e)).

**PROPOSAL.** The hero (or his accountant) uploads his own GSTR-2B JSON/Excel and his IMS Excel. LedgerGuard recommends accept, reject or pending for each record, and the human acts on the portal. Synthetic months reproduce the same layouts, including all three IMS states and deemed-acceptance on the 14th, so the "chase to closure" story can be shown across several cycles. GSTR-2A is optional because 2B is the static, legally relevant statement.

#### Own outward returns: GSTR-1, 1A, IFF and 3B come from the owner's tools or downloads

**FACT.** These returns sit under the developer portal's "Returns" Taxpayer API, so they are reachable only through a GSP with consent ([GST Developer Portal](https://developer.gst.gov.in/apiportal/)). The owner can produce GSTR-1 JSON from his billing tool ([Tally](https://help.tallysolutions.com/export-gstr-1-in-ms-excel-csv-formats-update-rate-wise-hsn-sac-summary/); [myBillBook](https://mybillbook.in/s/gst-goods-and-services-tax/downloading-gstr1-json-file/); [Zoho Books](https://www.zoho.com/in/books/kb/gst/export-gstr1-details.html)). **UNVERIFIED:** portal download formats for filed GSTR-1/IFF and 3B, and the start of GSTR-1A from the July 2024 period.

GSTR-1 Table 12 has hard rules that matter for the hero (**FACT**). A business with AATO up to ₹5 crore must report at least 4-digit HSN codes; above ₹5 crore, 6 digits (Notification 78/2020-CT). From the May 2025 period, HSN codes must be picked from a dropdown, the "Description as per HSN Code" is auto-filled, Table 12 is split into B2B and B2C tabs, and Table 13 is mandatory ([GSTN HSN advisory](https://tutorial.gst.gov.in/downloads/news/updated_advisory_hsn_table12_25042025.pdf); [MahaGST copy](https://www.mahagst.gov.in/public/uploads/gstnadvisory/1760596735_345%20Reporting%20of%20HSN%20codes%20in%20Table%2012%20and%20list%20of%20documents%20in%20table%2013%20of%20GSTR%201%201A.pdf)). **PROPOSAL:** use the owner's export or synthetic data. LedgerGuard is a purchase-side product, so outward data is context only.

#### Supplier identity and filing status are the hardest gap: there is no lawful free live lookup

**FACT.** The public "Search Taxpayer" requires a captcha ([Razorpay description](https://razorpay.com/gst-number-search/)). The developer portal's "Public APIs" still go through GSP authentication ([Public APIs](https://developer.gst.gov.in/apiportal/common/others)). Commercial verification APIs return legal name, status, taxpayer type and sometimes filing history [VENDOR CLAIM] ([ClearTax](https://docs.cleartax.in/cleartax-docs/gst-api/gst-api-reference/taxpayer-information); [Cashfree](https://www.cashfree.com/docs/secure-id/know-your-business/verify-gstin); [Attestr](https://attestr.developerhub.io/attestr-docs/gstin-verification-api)). **No official public source for QRMP or filing frequency was found.** It is UNVERIFIED that the post-captcha screen shows a filing table and frequency. Captcha-solving scrapers are sold ([Apify](https://apify.com/codingfrontend/gstin-scraper)), but they breach the portal terms (see below).

**FACT (structure).** A GSTIN is a 2-digit state code, the 10-character PAN, an entity number, "Z" and a check character ([TaxClue](https://taxclue.in/guide/gstin-format); [Tally glossary](https://tallysolutions.com/glossary/gstin/)). The check character is computed with "Luhn mod 36" ([python-stdnum](https://sources.debian.org/src/python-stdnum/2.2-1/stdnum/in_/gstin.py)). A worked example: 27AAPFU0939F1Z gives V ([TaxClue validator](https://taxclue.in/tools/gstin-validator)). **No official GSTN or CBIC algorithm publication was found.** State codes are among the e-invoice "master codes" ([WB e-invoice FAQ/manual](https://comtax.wb.gov.in/GST/e-invoicing/FAQs%20&%20Manual%20for%20GST%20e-Invoice%20System.pdf); [WB glossary](https://comtax.wb.gov.in/GST/e-invoicing/Glossary%20on%20e-Invoicing.pdf)), and vendors mirror them ([ClearTax State Master](https://docs.cleartax.in/cleartax-docs/e-invoicing-api/e-invoicing-api-reference/resources-and-master/state-master); [ClearTax UQC Master](https://docs.cleartax.in/cleartax-docs/e-invoicing-api/e-invoicing-api-reference/resources-and-master/unit-master)). **UNVERIFIED:** Tamil Nadu's code is 33, so the hero's GSTIN starts "33". Verify against the e-invoice master before the demo.

**PROPOSAL.** The validation rule pack checks the GSTIN format, the state code, the embedded PAN shape and the check digit. A bill whose supplier GSTIN fails these checks is flagged before it ever reaches reconciliation. "Supplier has not filed" is inferred only from what the hero's own 2B shows (the invoice is missing from 2B or IMS). Supplier filing frequency is **SYNTHETIC** and labelled so.

#### Bills: e-invoice QR is the only live, free authenticity check

**FACT.** The official e-Invoice QR Code Verifier is "non-login based", verifies invoices "across all six IRPs" and "can be used offline". After a scan it shows Supplier GSTIN, Recipient GSTIN, Document Number, Type and Date, Total Invoice Value, No. of Line Items, Main HSN Code, IRN, IRN Generation Date and the issuing IRP. It cannot verify "physical invoices or receipts that do not have embedded QR codes". For suspected fraud the FAQ points to Search IRNs at [einvoice.gst.gov.in](http://einvoice.gst.gov.in) ([WB comtax FAQ](https://comtax.wb.gov.in/GST/e-invoicing/FAQs%20on%20e-Invoice%20QR%20Code%20Verifier%20Mobile%20App.pdf); [Google Play](https://play.google.com/store/apps/details?id=com.chrgraj.eInvoice_verifier); [App Store](https://apps.apple.com/in/app/e-invoice-qr-code-verifier/id6450592928); [NIC e-Invoice Verification iOS](https://apps.apple.com/us/app/id6758376586)). The IRP signs the QR, so tampering breaks verification. Generic QR readers do not check the signature, and keys can change ([WB pamphlet](https://comtax.wb.gov.in/GST/GST_Forms/e_invoice_pamphlet_English.pdf); [WB at a glance, 2020](https://comtax.wb.gov.in/GST/e-invoicing/e-invoicing%E2%80%93AtAGlance-V1_1_20201112.pdf); [Masters India](https://www.mastersindia.co/gst/qr-code-verification-app-under-e-invoicing); [Masters India, signed QR](https://www.mastersindia.co/gst/signed-qr-code-e-invoicing-system/); [ClearTax QR app](https://cleartax.in/s/qr-code-verify-app-e-invoicing); [ClearTax e-invoice basics](https://docs.cleartax.in/cleartax-docs/e-invoicing-api/learn-e-invoicing-api-basics)). **The verifier does not work on sandbox IRNs**, so testing needs production invoices ([SAP KBA 3607178, snippet](https://userapps.support.sap.com/sap/support/knowledge/en/3607178)). myBillBook markets its own scanner [VENDOR CLAIM] ([myBillBook](https://mybillbook.in/s/gst-e-invoice/einvoice-scanner/)).

E-invoicing applies to suppliers with AATO over ₹5 crore since 1 Aug 2023. Those at ₹10 crore or more must report within 30 days (secondary/vendor; **UNVERIFIED** against CBIC) ([calcguru.in](https://calcguru.in/e-invoicing-e-way-bill-threshold-penalty/); [Tally](https://tallysolutions.com/gst/e-invoice-in-gst/)). The NIC sandbox accepts self-registration with a GSTIN, its registered email and a captcha. NIC calls it "for demonstration or practice purpose and is not near to real/live systems". Vendors claim 50 success and 50 failure test cases are needed before production, and direct access needs IP whitelisting ([Zoho](https://www.zoho.com/in/books/help/e-invoicing/einvoicing-sandbox.html); [ClearTax FAQs](https://cleartax.in/s/e-invoice-api-faqs); [Tally sandbox](https://help.tallysolutions.com/tally-prime/e-invoice-tallyprime/e-invoice-sandbox); [Tally sandbox FAQs](https://help.tallysolutions.com/tally-prime/e-invoice-tallyprime/e-invoice-sandbox-faqs/); [TaxGuru](https://taxguru.in/?p=735103); [TaxGuru](https://taxguru.in/?p=745550)). The INV-01 schema was notified in 2020 ([GST Council notification 60/2020, Hindi](https://www.gstcouncil.gov.in/sites/default/files/2024-05/notfctn-60-central-tax-hindi-2020.pdf); [ClearTax schema explainer](https://cleartax.in/s/e-invoice-format-schema-template)). Bulk tools are on the e-invoice portal ([Tally help](https://help.tallysolutions.com/docs/te9rel66/Tax_India/gst/e-invoice-using-tally.htm)).

**PROPOSAL.** For the hero, toiletries distributors are likely to issue QR e-invoices, while small hardware suppliers are likely to issue paper or thermal bills. This split is an inference, not measured; **no survey data on bill formats was found**. The demo shows one real QR bill verified LIVE and synthetic paper bills read by OCR, and labels each.

#### E-way bill and customs imports are peripheral for this hero

**E-way bill.** Vendors say e-way bill credentials are shared with e-invoice [VENDOR CLAIM] ([ClearTax FAQs](https://cleartax.in/s/e-invoice-api-faqs)). The ₹50,000 trigger comes from a single secondary source ([calcguru.in](https://calcguru.in/e-invoicing-e-way-bill-threshold-penalty/)). A reported deferral of the August 2026 "Ship-to GSTIN" change is **UNVERIFIED** ([ClearTax](https://cleartax.in/s/e-invoicing-api-system)). The onboarding route on ewaybillgst.gov.in was not fetched (**UNVERIFIED**). **PROPOSAL:** capture the EWB number when it is printed on a bill (SYNTHETIC in the demo); do no validation.

**Customs Bill of Entry to IMPG.** **UNVERIFIED:** Bill of Entry data flows from ICEGATE into the IMPG (overseas) and IMPGSEZ (SEZ) sections of 2A/2B, and the importer has no separate API. **PROPOSAL:** include one SYNTHETIC IMPG row so the reconciler visibly handles it, and state that the hero does not import.

#### Rate schedules and the HSN master: build a 10-row, cited rate pack

**FACT.** Notification 9/2025-Central Tax (Rate), dated 17 Sep 2025, is the main goods-rate notification and supersedes 1/2017-CT(R). Notification 10/2025-CT(R) replaces the exemption list 2/2017 ([PIB FAQ](https://www.pib.gov.in/PressReleasePage.aspx?PRID=2168426)). Secondary summaries give CGST rates of 2.5%, 9%, 20%, 1.5%, 0.125%, 0.75% and 14% across Schedules I to VII, with total GST at twice CGST ([TaxGuru summary](https://taxguru.in/goods-and-service-tax/summary-cgst-rate-notification-issued-post-56th-council-meeting.html); [CA Club India HSN-wise](https://www.caclubindia.com/articles/gst-notification-no-92025-complete-hsnwise-rate-schedule-effective-from-september-22-2025-54119.asp)). **Sources conflict on the effective date.** Most give 22 Sep 2025 ([Taxscan](https://www.taxscan.in/top-stories/cbic-issues-gst-rate-notification-new-gst-rates-effective-from-22-september-2025-1432884); [EY](https://www.ey.com/en_in/technical/alerts-hub/2025/09/cbic-issues-notifications-giving-effect-to-the-recommendations-made)), but one says 17 Sep ([CA Club India](https://www.caclubindia.com/notice_circulars/notification-no-9-2025-central-tax-rate-dated-17th-september-2025-revised-gst-rates-on-intra-state-supply-of-goods-11493.asp)). **No official CSV, Excel or JSON rate table and no public rate API exist.** The GST portal's pre-login Search HSN offers an Excel download, and its page does not say whether rates are shown ([GST tutorial](https://tutorial.gst.gov.in/userguide/taxpayersdashboard/Search_HSN_SAC_Tax_Rates.htm)). The Table 12 "Download HSN Codes List" gives codes **and descriptions** for goods and SAC services in one Excel file ([GSTN advisory](https://tutorial.gst.gov.in/downloads/news/updated_advisory_hsn_table12_25042025.pdf)). No licence is stated for that Excel.

**Description scope.** A rate attaches to a schedule entry's *description*, not to a bare code. The HSN Excel gives code descriptions only, so it validates a code but cannot price it. **PROPOSAL:** each of the 10 rows in the hardware and toiletries pack should carry the HSN code at the reporting length (4 digits if the hero's AATO is ₹5 crore or less, 6 digits above), the verbatim schedule description, the schedule and serial number in Notification 9/2025-CT(R), the rate, `effective_from = 22-09-2025` with the date conflict noted, and the footer "derived from CBIC notification; not a statement of law". That footer mirrors the CBIC disclaimer ([CBIC-GST terms](https://cbic-gst.gov.in/terms.html)). Where a heading splits by description (for example, an item that falls only partly within an entry), the bot should ask the user a clarifying question rather than guess. **UNVERIFIED:** the specific rates for the 10 chosen hardware and toiletry items. A human must check each row against the CBIC PDF before the demo. The post-Sep 2025 services notification was not fetched.

#### Calendar and regulation feed: hand-curated, cited, and versioned

**FACT.** No official ICS, CSV or JSON due-date calendar was found, and the gst.gov.in due-date widget was not fetched. cbic-gst.gov.in has HTML "What's New" and circular listings but no official RSS ([CBIC What's New](https://cbic-gst.gov.in/index.html); [CBIC circulars](https://cbic-gst.gov.in/hindi/circulars.html)). TaxTMI offers unofficial RSS ([TaxTMI RSS](https://www.taxtmi.com/rss_feed_blog?id=656500)). GSTN advisories are PDFs under tutorial.gst.gov.in/downloads/news/ with predictable names. PIB allows reproduction free of charge ([PIB copyright](https://pib.gov.in/Content/102_2_Copyright-Policy.aspx); [PIB example](https://www.pib.gov.in/PressReleasePage.aspx?PRID=2168426)). The GST Council has terms and copyright pages ([terms](https://gstcouncil.gov.in/en/terms-and-conditions); [copyright, Hindi](https://gstcouncil.gov.in/hi/copyright-policy)). **UNVERIFIED (background):** monthly GSTR-1 is due on the 11th, IFF on the 13th and monthly GSTR-3B on the 20th. **PROPOSAL:** a DERIVED RULE PACK with one row per deadline (including draft-2B generation on the 14th) and a citation column, plus a small curated list of the advisories the demo cites. No live polling.

#### Pincode data is the one fully open dataset

**FACT.** data.gov.in hosts the Department of Posts "All India Pincode Directory", updated monthly. Fields are circle, region, division, office name, pincode, office type, delivery status, district and state. A web-service version exists (resource ID 5c2f62fe5afa4119a499fec9d604d5bd, about 157k records) ([data.gov.in resource](https://data.gov.in/resource/all-india-pincode-directory-till-last-month); [webservice catalog](https://data.gov.in/catalog/all-india-pincode-directory-through-webservice); [community post](https://community.data.gov.in/?p=113873)). There are mirrors and related datasets ([AIKosh](https://aikosh.indiaai.gov.in/home/datasets/details/all_india_pincode_directory_till_last_month_1.html); [LGD villages with PIN](https://www.data.gov.in/resource/local-government-directory-lgd-villages-pin-codes)). GODL-India allows use "for commercial as well as non-commercial purposes" with attribution ([Wikipedia GODL](https://www.wikipedia.org/wiki/GODL); [GODL template](https://www.wikipedia.org/wiki/Template:GODL-India-text); [data.gov.in note](https://community.data.gov.in/?p=32561); [India Post OGD PDF](https://app.indiapost.gov.in/documents/media/OGD.pdf); [OSM wiki](https://wiki.openstreetmap.org/wiki/Open_Geospatial_Data_from_Government_of_India)). The official licence page returned 403, so its exact wording is **UNVERIFIED** ([GODL page](https://data.gov.in/government-open-data-license-india)). Context datasets: [GST revenue Nov 2026](https://tutorial.gst.gov.in/downloads/news/final_monthly_gst_data_for_nov_2026_for_publishing.pdf), [Jul 2026](https://tutorial.gst.gov.in/downloads/news/final_for_publishing_july_2026_monthly_gst_revenue_report.pdf), [9-year report](https://tutorial.gst.gov.in/offlineutilities/gst_statistics/9YearsReport.pdf), [GST Council revenue](https://gstcouncil.gov.in/hi/gst-revenue?page=1); Udyam counts of about 10.27 crore combined, from search snippets ([Udyam](https://udyamregistration.gov.in/); [AIKosh Udyam](https://aikosh.indiaai.gov.in/home/datasets/details/district_wise_total_msme_registered_enterprises_under_udyam_registration_till_last_date.html); [data.gov.in Udyam 2022](https://community.data.gov.in/?p=115070)). **PROPOSAL:** use the LIVE GODL file, filtered to Krishnagiri district or Hosur, with an attribution note. Use it to tie supplier addresses to state codes for the inter-state (IGST) versus intra-state (CGST+SGST) check.

#### Owner-held money data: bank, UPI and accounting exports

**FACT / [VENDOR CLAIM].** Paytm lets users download UPI statements as PDF or Excel (Excel since March 2025) for a date range or financial year ([Paytm blog](https://paytm.com/blog/payments/paytm-expands-upi-statement-downloads-with-excel-format-for-easy-tax-filing-and-expense-tracking); [Paytm how-to](https://paytm.com/blog/payments/upi/how-to-download-upi-statement-from-paytm); [Business Standard](https://www.business-standard.com/amp/finance/personal-finance/paytm-upi-users-can-now-download-expense-statements-in-excel-format-125031100272_1.html)). **UNVERIFIED:** PhonePe Business, Google Pay and bank netbanking formats. UPI statements carry the counterparty's handle or name, not the supplier's GSTIN or invoice number, so payment matching relies on amount, date and name.

TallyPrime exports ASCII, Excel, HTML, JPEG, PDF, XML and JSON (Release 7.0), covering masters, vouchers and reports [VENDOR DOC] ([Tally Export](https://help.tallysolutions.com/tally-prime/data-management/export-data-in-tally/); [Tally export](https://help.tallysolutions.com/data-management/export-data-in-tally/); [Tally FAQ](https://help.tallysolutions.com/export-data-faq/); [Tally GSTR-1](https://help.tallysolutions.com/docs/te9rel60/Tax_India/gst/exporting_gstr-1.htm)). Vyapar documents GSTR-1 JSON and Excel GST export [VENDOR CLAIM] ([Vyapar GSTR-1](https://api1.vyaparapp.in/gstr-format/gstr1); [Vyapar video](https://vyaparapp.in/videos/how-to-download-json-file); [Vyapar Excel](https://vyaparapp.in/reconciliation-format/gstr3b-and-gstr1-in-excel)). **UNVERIFIED:** purchase-register export paths in Vyapar, myBillBook and Zoho, and whether Tally exports carry bill-wise references. **PROPOSAL:** the hero's accountant uploads a Tally Day Book or purchase register (Excel/XML) and a bank or UPI statement. Otherwise use synthetic equivalents labelled "sample".

#### Account Aggregator: real, but only for regulated FIUs

**FACT.** RBI added GSTN as a Financial Information Provider (FIP) on 23 Nov 2022, for "GSTR-1 and Form GSTR-3B" ([RBI](https://rbi.org.in/Scripts/NotificationUser.aspx?Id=12412)). The ReBIT schema covers GSTR-1 (Table 4) and 3B for the **last 18 months**, plus profile and filing details. It is limited to active regular taxpayers, needs consent from the Primary Authorised Signatory, and caps each session at 5 MB ([Sahamati](https://sahamati.org.in/rebit-publishes-gstn-data-schema-for-the-account-aggregator-framework); [deep dive](https://sahamati.org.in/wp-content/uploads/2023/08/Refresher-session-18th-Aug-__-GST-as-FIP-on-AA_Deep-Dive_Sahamati-v2-August.pdf)). The "GSTR1_3B" FI type is listed as live (search summary only). Setu shows sample XML [VENDOR CLAIM] ([Setu blog](https://setu.co/blog/the-gst-data-tale-on-account-aggregator)). **Only entities regulated by RBI, SEBI, IRDAI, PFRDA or the Department of Revenue can be FIUs** ([Sahamati membership](https://sahamati.org.in/?p=3183)). Onboarding requires certification and Central Registry entry, under a process revised on 20 Apr 2026 ([onboarding](https://sahamati.org.in/onboarding-for-participants); [sandbox](https://developer.sahamati.org.in/sahamatinet-mvp/integration-steps/sandbox-onboarding); [certification](https://sahamati.org.in/wp-content/uploads/2025/04/Sahamati-Certification-Guidelines.pdf); [CR guide](https://membersuccess.sahamati.org.in/cr_pre_onboarding_guide); [revised CR](https://sahamati.org.in/wp-content/uploads/2026/06/Important-Update-_-Revised-CR-Onboarding-Process-—-Effective-20th-April-2026.pdf)). Setu offers TSP help with go-live [VENDOR CLAIM] ([Setu go-live](https://docs.setu.co/data/account-aggregator/licenses-and-go-live/go-live); [Setu KYC FAQ](https://support.setu.co/support/solutions/articles/81000410135-what-are-the-kyc-requirements-to-get-on-boarded-as-an-fiu-on-the-aa-ecosystem-)). AA provides the hero's *outward* returns and bank data, **not supplier invoices (2A/2B)**. **PROPOSAL:** not used; shown on a "production roadmap" slide.

#### Channels: WhatsApp Cloud API and Telegram

**FACT.** Meta charges per delivered message (since 1 Jul 2025), and user-to-business messages are free. Free-form "service" replies are allowed only inside a 24-hour window that resets when the user writes again. Outside it, the business must use pre-approved Marketing, Utility or Authentication templates. Each number gets 1,000 free service messages a month; from **1 Oct 2026** Meta charges beyond that. India accounts must migrate to INR billing by **31 Dec 2026** ([Meta pricing](https://developers.facebook.com/docs/whatsapp/pricing)). Inbound media arrives as a media ID and is fetched through the Media API. Voice notes (OGG/OPUS, AAC, AMR, MP3) up to 16 MB, PDFs and images are supported; size limits conflict across sources ([Meta media](https://developers.facebook.com/documentation/business-messaging/whatsapp/business-phone-numbers/media); [media download](https://developers.facebook.com/documentation/business-messaging/whatsapp/reference/media/media-download-api); [AWS](https://docs.aws.amazon.com/social-messaging/latest/userguide/supported-media-types.html)). The policy requires opt-in, human escalation paths and a published privacy policy, and says "Don't share or ask people to share full length individual payment card numbers, financial account numbers" ([WhatsApp policy](https://whatsappbusiness.com/policy/)). The Business Solution Terms ban general-purpose AI assistants (for all users from 15 Jan 2026), while business-specific bots stay allowed ([Terms](https://www.whatsapp.com/legal/business-solution-terms?lang=en); [TechCrunch](https://techcrunch.com/2025/10/18/whatssapp-changes-its-terms-to-bar-general-purpose-chatbots-from-its-platform/); [Business Standard](https://www.business-standard.com/technology/tech-news/meta-bans-ai-chatbots-from-whatsapp-business-api-chatgpt-to-shut-down-jan-2026-125102200335_1.html)). Telegram bots can download files of up to 20 MB ([Bot API getFile](https://core.telegram.org/bots/api#getfile), not fetched; [bump.sh mirror](https://bump.sh/joscha-goetzer/doc/botapi/operation/operation-post-getfile); [aiogram](https://github-redirect.dependabot.com/aiogram/aiogram/discussions/557)). **UNVERIFIED:** Telegram's bot developer terms.

**PROPOSAL.** Keep LedgerGuard narrowly scoped to bills and GST so it stays outside the general-purpose AI ban. Never ask for full account numbers in chat; bank statements arrive as uploaded files. Deadline nudges count as utility templates. Use Telegram as the fallback if WhatsApp onboarding stalls.

---

### 3. What we cannot get, and how we say so in the demo

**PROPOSAL** for on-screen wording, one honest label per gap:

| What we cannot get | Why (cited above) | What the demo says |
|---|---|---|
| Live GSTR-2B / 2A / IMS pull | GSP + ASP + taxpayer OTP consent; sandbox takes weeks | "2B uploaded by the user from the GST portal. In production this arrives through a licensed GSP with the owner's OTP consent." |
| Taking IMS actions automatically | Taxpayer action on the portal; GSP availability UNVERIFIED | "LedgerGuard recommends; you click Accept/Reject on the GST portal (or in the IMS Excel tool)." |
| Supplier filing status and QRMP frequency | Captcha-gated search; scraping prohibited; no public API | "Supplier filing status: SAMPLE DATA. Production would use a licensed verification API." |
| Live GSTIN existence check | Same | "Format and check digit verified offline; existence not checked live." |
| E-invoice checks for non-QR bills | The verifier needs an IRP QR | "No e-invoice QR: authenticity cannot be machine-verified; matched against 2B instead." |
| Official rate table | Only PDF notifications | "Rate pack derived from Notification 9/2025-CT(R), effective 22-09-2025 (sources conflict on the date); not a statement of law." |
| GST data via Account Aggregator | Regulated FIUs only | "Future route via a regulated partner; not in this prototype." |
| Supplier bill-format mix | No survey data | "Bill mix in this demo is illustrative." |

Every synthetic screen should carry a visible "SYNTHETIC" badge, and every synthetic GSTIN should either use an obviously fictitious PAN segment or still pass the check digit while being clearly marked fake. **PROPOSAL:** never use a real third party's GSTIN in demo data.

---

### 4. Cost notes (all vendor claims unless stated)

GSTN publishes **no official price list or rate limits** (FACT: none found). Published vendor prices give the order of magnitude. GSTZen charges ₹5 per API call plus ₹5 per 100 records, with the free allowance stated as either the first 50 or the first 200 records [VENDOR CLAIM] ([GSTZen](https://gstzen.in/pricing-tax-practitioner); [GSTZen consultants](https://gstzen.in/a/pricing-for-tax-consultant.html)). Adaequare's ASP tier is ₹60,000/month, with ₹0.20 per search and ₹1 per additional call, possibly for value-added APIs only [VENDOR CLAIM] ([Adaequare](https://ugsp.adaequare.com/value-added-service-apis)). gstinapi.in charges 3 credits per successful GSTR-2B fetch, with the rupee value of a credit not stated [VENDOR CLAIM]. GSTIN verification costs roughly ₹0.10 to ₹0.22 per call [VENDOR CLAIM] ([GSTVerify](https://gst.getbusiness.co.in/pricing/); [apiserver.in](https://apiserver.in/)), and caching is advised ([Cashfree](https://www.cashfree.com/blog/bulk-gstin-validation-api/)). A 2017 report cited ₹1 to ₹7 per GSP call (possibly outdated) ([GovReports](https://www.govreports.co.in/blog/2017/08/29/gsp-toll-booths-on-gst-highway/)). On WhatsApp, inbound messages are free, 1,000 service replies per month are free, and "Meta Business Agent" is billed at $2.00 per million tokens (FACT, [Meta](https://developers.facebook.com/docs/whatsapp/pricing)). India rupee rates of about ₹0.86 per marketing message and about ₹0.115 per utility or service message come from the press and are **UNVERIFIED**. A BSP lists ₹0.145 per service message including its markup ([MyOperator](https://myoperator.com/blog/whatsapp-business-api-pricing-india-2026); [AiSensy](https://m.aisensy.com/blog/whatsapp-api-new-pricing/); [Free Press Journal](https://www.freepressjournal.in/tech/how-much-does-india-have-to-pay-for-whatsapp-messages-from-october-1)). Telegram Bot API: no charge. AA and TSP pricing: none found. **PROPOSAL:** the prototype's data cost is close to zero. Per-message and per-call figures belong only in a "unit economics at scale" note.

---

### 5. Privacy and consent under DPDP

**FACT.** The DPDP Rules, 2025 were notified on **14 Nov 2025**, and the Act on 11 Aug 2023. Core obligations phase in over **18 months**: a separate plain-language consent notice for each specific purpose, withdrawal at any time, responses to rights requests within **90 days**, breach notice to affected individuals "without delay", and a displayed contact point. Penalties reach **₹250 crore** for security-safeguard failures ([PIB backgrounder](https://static.pib.gov.in/WriteReadData/specificdocs/documents/2025/nov/doc20251117695301.pdf); [PIB release](https://www.pib.gov.in/PressReleasePage.aspx?PRID=2190014); [DPDP Rules](https://www.meity.gov.in/static/uploads/2025/11/53450e6e5dc0bfa85ebd78686cadad39.pdf); [DPDP Act](https://www.meity.gov.in/static/uploads/2024/06/2bf1f0e9f04e6fb4f8fef35e82c42aa5.pdf)). Notice, security, breach and rights obligations take effect around **13–14 May 2027**. Sources conflict on when the Consent Manager provision starts: one year after notification versus a date still to be notified ([Storyboard18](https://www.storyboard18.com/amp/digital/breaking-govt-notifies-final-dpdp-rules-sets-staggered-rollout-with-key-obligations-for-data-fiduciaries-84201.htm); [SCC Online](https://www.scconline.com/blog/post/2025/12/26/digital-personal-data-protection-rules-2025-key-highlights/); [Mondaq](https://webiis10.mondaq.com/india/data-protection/1706878/indias-digital-personal-data-protection-act-phased-rollout-and-key-compliance-milestones); [YourStory](https://yourstory.com/2025/11/digital-personal-data-protection-dpdp-rules-2025-rollout-over-18-months)). The SPDI Rules 2011 continue in the interim ([Legal500](https://www.legal500.com/intelligence/india/privacy/a-closer-look-at-the-dpdp-rules-2025)).

Five implications follow. First, **the hero and his accountant are the consenting users**, and LedgerGuard acts as a Data Fiduciary, or as a Processor for the accountant (PROPOSAL; legal review needed). Second, **suppliers are third parties.** Proprietor suppliers' names, phone numbers and addresses on bills are personal data they never consented to share with the app. Whether a Section 7 legitimate use or the owner's compliance purpose covers this is **UNVERIFIED**. The chase messages should therefore go *from the owner*, as drafts he approves, not from LedgerGuard directly. Third, the GST portal's own consent layer (OTP, View Logs, Revoke) and the AA consent artefact are separate from DPDP consent, and a production product needs all of them. Fourth, the WhatsApp policy limits data use to what is reasonably necessary for messaging that person (the fetched paraphrase was garbled; re-read the clause). Fifth, **demo data should be synthetic or the team's own.** No real supplier or customer records should go into a public demo, even though core DPDP obligations are not yet in force.

---

### 6. Full source list

#### Official: GST, CBIC, GSTN, RBI, MeitY, PIB and other government sources
- https://www.gst.gov.in/
- https://www.gst.gov.in/policies/website
- http://einvoice.gst.gov.in
- https://developer.gst.gov.in/apiportal/
- https://developer.gst.gov.in/apiportal/howToStart
- https://developer.gst.gov.in/apiportal/common/others
- https://tutorial.gst.gov.in/downloads/news/taxpayer_advisory_on_transparency_of_data_access_via_gsp_api.pdf
- https://tutorial.gst.gov.in/downloads/news/updated_advisory_hsn_table12_25042025.pdf
- https://tutorial.gst.gov.in/userguide/taxpayersdashboard/Search_HSN_SAC_Tax_Rates.htm
- https://tutorial.gst.gov.in/downloads/matchingtool.pdf
- https://tutorial.gst.gov.in/downloads/news/final_monthly_gst_data_for_nov_2026_for_publishing.pdf
- https://tutorial.gst.gov.in/downloads/news/final_for_publishing_july_2026_monthly_gst_revenue_report.pdf
- https://tutorial.gst.gov.in/offlineutilities/gst_statistics/9YearsReport.pdf
- https://www.mahagst.gov.in/public/uploads/gstnadvisory/1760596735_345%20Reporting%20of%20HSN%20codes%20in%20Table%2012%20and%20list%20of%20documents%20in%20table%2013%20of%20GSTR%201%201A.pdf
- https://cbic-gst.gov.in/terms.html
- https://cbic-gst.gov.in/index.html
- https://cbic-gst.gov.in/hindi/circulars.html
- https://gstcouncil.gov.in/en/terms-and-conditions
- https://gstcouncil.gov.in/hi/copyright-policy
- https://gstcouncil.gov.in/hi/gst-revenue?page=1
- https://www.gstcouncil.gov.in/sites/default/files/2024-05/notfctn-60-central-tax-hindi-2020.pdf
- https://comtax.wb.gov.in/GST/GST_Forms/e_invoice_pamphlet_English.pdf
- https://comtax.wb.gov.in/GST/e-invoicing/e-invoicing%E2%80%93AtAGlance-V1_1_20201112.pdf
- https://comtax.wb.gov.in/GST/e-invoicing/FAQs%20on%20e-Invoice%20QR%20Code%20Verifier%20Mobile%20App.pdf
- https://comtax.wb.gov.in/GST/e-invoicing/FAQs%20&%20Manual%20for%20GST%20e-Invoice%20System.pdf
- https://comtax.wb.gov.in/GST/e-invoicing/Glossary%20on%20e-Invoicing.pdf
- https://play.google.com/store/apps/details?id=com.chrgraj.eInvoice_verifier
- https://apps.apple.com/in/app/e-invoice-qr-code-verifier/id6450592928
- https://apps.apple.com/us/app/id6758376586
- https://www.pib.gov.in/PressReleasePage.aspx?PRID=2168426
- https://www.pib.gov.in/PressReleasePage.aspx?PRID=2190014
- https://pib.gov.in/Content/102_2_Copyright-Policy.aspx
- https://static.pib.gov.in/WriteReadData/specificdocs/documents/2025/nov/doc20251117695301.pdf
- https://www.meity.gov.in/static/uploads/2025/11/53450e6e5dc0bfa85ebd78686cadad39.pdf
- https://www.meity.gov.in/static/uploads/2024/06/2bf1f0e9f04e6fb4f8fef35e82c42aa5.pdf
- https://rbi.org.in/Scripts/NotificationUser.aspx?Id=12412
- https://data.gov.in/resource/all-india-pincode-directory-till-last-month
- https://data.gov.in/catalog/all-india-pincode-directory-through-webservice
- https://data.gov.in/government-open-data-license-india
- https://www.data.gov.in/resource/local-government-directory-lgd-villages-pin-codes
- https://community.data.gov.in/?p=113873
- https://community.data.gov.in/?p=115070
- https://community.data.gov.in/?p=32561
- https://app.indiapost.gov.in/documents/media/OGD.pdf
- https://aikosh.indiaai.gov.in/home/datasets/details/all_india_pincode_directory_till_last_month_1.html
- https://aikosh.indiaai.gov.in/home/datasets/details/district_wise_total_msme_registered_enterprises_under_udyam_registration_till_last_date.html
- https://udyamregistration.gov.in/

#### Account Aggregator ecosystem
- https://sahamati.org.in/rebit-publishes-gstn-data-schema-for-the-account-aggregator-framework
- https://sahamati.org.in/wp-content/uploads/2023/08/Refresher-session-18th-Aug-__-GST-as-FIP-on-AA_Deep-Dive_Sahamati-v2-August.pdf
- https://sahamati.org.in/?p=3183
- https://sahamati.org.in/onboarding-for-participants
- https://developer.sahamati.org.in/sahamatinet-mvp/integration-steps/sandbox-onboarding
- https://sahamati.org.in/wp-content/uploads/2025/04/Sahamati-Certification-Guidelines.pdf
- https://membersuccess.sahamati.org.in/cr_pre_onboarding_guide
- https://sahamati.org.in/wp-content/uploads/2026/06/Important-Update-_-Revised-CR-Onboarding-Process-—-Effective-20th-April-2026.pdf
- https://setu.co/blog/the-gst-data-tale-on-account-aggregator
- https://docs.setu.co/data/account-aggregator/licenses-and-go-live/go-live
- https://support.setu.co/support/solutions/articles/81000410135-what-are-the-kyc-requirements-to-get-on-boarded-as-an-fiu-on-the-aa-ecosystem-

#### Platforms: Meta/WhatsApp, Telegram, AWS
- https://developers.facebook.com/docs/whatsapp/pricing
- https://developers.facebook.com/documentation/business-messaging/whatsapp/business-phone-numbers/media
- https://developers.facebook.com/documentation/business-messaging/whatsapp/reference/media/media-download-api
- https://whatsappbusiness.com/policy/
- https://www.whatsapp.com/legal/business-solution-terms?lang=en
- https://docs.aws.amazon.com/social-messaging/latest/userguide/supported-media-types.html
- https://core.telegram.org/bots/api#getfile
- https://bump.sh/joscha-goetzer/doc/botapi/operation/operation-post-getfile
- https://github-redirect.dependabot.com/aiogram/aiogram/discussions/557

#### Vendor documentation and price pages
- https://docs.cleartax.in/cleartax-docs/gst-gsp-api/gst-gsp-api-reference
- https://docs.cleartax.in/cleartax-docs/gst-api/gst-api-reference/taxpayer-information
- https://docs.cleartax.in/cleartax-docs/e-invoicing-api/learn-e-invoicing-api-basics
- https://docs.cleartax.in/cleartax-docs/e-invoicing-api/e-invoicing-api-reference/resources-and-master/state-master
- https://docs.cleartax.in/cleartax-docs/e-invoicing-api/e-invoicing-api-reference/resources-and-master/unit-master
- https://cleartax.in/s/e-invoice-api-faqs
- https://cleartax.in/s/e-invoicing-api-system
- https://cleartax.in/s/invoice-management-system-ims-under-gst
- https://cleartax.in/s/qr-code-verify-app-e-invoicing
- https://cleartax.in/s/e-invoice-format-schema-template
- https://developer.sandbox.co.in/api-reference/gst/overview
- https://www.gstinapi.in/gst-return-api/gstr-2b-api
- https://www.cashfree.com/docs/secure-id/know-your-business/verify-gstin
- https://www.cashfree.com/blog/bulk-gstin-validation-api/
- https://attestr.developerhub.io/attestr-docs/gstin-verification-api
- https://razorpay.com/gst-number-search/
- https://gstzen.in/pricing-tax-practitioner
- https://gstzen.in/a/pricing-for-tax-consultant.html
- https://ugsp.adaequare.com/value-added-service-apis
- https://gst.getbusiness.co.in/pricing/
- https://apiserver.in/
- https://sovos.com/in/wiki/knowledge-base/enable-api-access/
- https://learn.quicko.com/gst-portal-manage-api-access
- https://tallysolutions.com/gst/how-to-view-and-manage-asp-access-on-the-gst-portal/
- https://tallysolutions.com/gst/gsp-selection-tallyprime/
- https://tallysolutions.com/gst/gst-portal-to-notify-taxpayers-about-asp-access-what-changes-for-businesses/
- https://tallysolutions.com/gst/e-invoice-in-gst/
- https://tallysolutions.com/glossary/gstin/
- https://help.tallysolutions.com/tally-prime/data-management/export-data-in-tally/
- https://help.tallysolutions.com/data-management/export-data-in-tally/
- https://help.tallysolutions.com/export-data-faq/
- https://help.tallysolutions.com/export-gstr-1-in-ms-excel-csv-formats-update-rate-wise-hsn-sac-summary/
- https://help.tallysolutions.com/docs/te9rel60/Tax_India/gst/exporting_gstr-1.htm
- https://help.tallysolutions.com/docs/te9rel66/Tax_India/gst/e-invoice-using-tally.htm
- https://help.tallysolutions.com/tally-prime/e-invoice-tallyprime/e-invoice-sandbox
- https://help.tallysolutions.com/tally-prime/e-invoice-tallyprime/e-invoice-sandbox-faqs/
- https://www.zoho.com/in/books/help/e-invoicing/einvoicing-sandbox.html
- https://www.zoho.com/in/books/kb/gst/export-gstr1-details.html
- https://mybillbook.in/s/gst-goods-and-services-tax/downloading-gstr1-json-file/
- https://mybillbook.in/s/gst-e-invoice/einvoice-scanner/
- https://api1.vyaparapp.in/gstr-format/gstr1
- https://vyaparapp.in/videos/how-to-download-json-file
- https://vyaparapp.in/reconciliation-format/gstr3b-and-gstr1-in-excel
- https://paytm.com/blog/payments/paytm-expands-upi-statement-downloads-with-excel-format-for-easy-tax-filing-and-expense-tracking
- https://paytm.com/blog/payments/upi/how-to-download-upi-statement-from-paytm
- https://www.mastersindia.co/gst/qr-code-verification-app-under-e-invoicing
- https://www.mastersindia.co/gst/signed-qr-code-e-invoicing-system/
- https://userapps.support.sap.com/sap/support/knowledge/en/3607178
- https://myoperator.com/blog/whatsapp-business-api-pricing-india-2026
- https://m.aisensy.com/blog/whatsapp-api-new-pricing/
- https://apify.com/codingfrontend/gstin-scraper
- https://taxclue.in/guide/gstin-format
- https://taxclue.in/tools/gstin-validator

#### Secondary, press, legal commentary and community sources
- https://toolongdidnotread.it/companies/gst-gov-in/terms/v/20260729_rev01
- https://gstsafar.com/wp-content/uploads/2025/07/GST-Advisory-on-API-Access.pdf
- https://www.taxmann.com/post/blog/gstn-to-launch-otp-alerts-and-access-controls-for-asp-data-use
- https://agentropic.ai/finance/blog/gst-portal-api-access-denied-fix/
- https://groups.google.com/g/gst-suvidha-provider-gsp-discussion-group/c/sWMXIRHY12w
- https://bharattax.co/gst/guides/invoice-management-system-and-gstr-2b
- https://clevercoins.org/invoice-management-system-ims-on-gst-portal/
- https://www.regitom.com/gst-invoice-management-system-ims-guide-2026
- https://taxreply.com/gst/GSTN_Advisory_regarding_IMS__Invoice_Management_System__during_initial_phase_of_its_implementation-1459.html
- https://www.taxtmi.com/news?id=28009
- https://www.taxtmi.com/rss_feed_blog?id=656500
- https://calcguru.in/e-invoicing-e-way-bill-threshold-penalty/
- https://taxguru.in/?p=735103
- https://taxguru.in/?p=740059
- https://taxguru.in/?p=745550
- https://taxguru.in/?p=884650
- https://taxguru.in/goods-and-service-tax/summary-cgst-rate-notification-issued-post-56th-council-meeting.html
- https://taxheal.com/scrapping-of-gst-portal-site-is-strictly-prohibited-gstn.html
- https://knowyourgst.com/news/gst-portal-updates-use-policy-terms-and-conditions-to-avoid-data-scrapping-17
- https://www.caclubindia.com/articles/gst-notification-no-92025-complete-hsnwise-rate-schedule-effective-from-september-22-2025-54119.asp
- https://www.caclubindia.com/notice_circulars/notification-no-9-2025-central-tax-rate-dated-17th-september-2025-revised-gst-rates-on-intra-state-supply-of-goods-11493.asp
- https://www.taxscan.in/top-stories/cbic-issues-gst-rate-notification-new-gst-rates-effective-from-22-september-2025-1432884
- https://www.ey.com/en_in/technical/alerts-hub/2025/09/cbic-issues-notifications-giving-effect-to-the-recommendations-made
- https://www.govreports.co.in/blog/2017/08/29/gsp-toll-booths-on-gst-highway/
- https://gist.github.com/the-solipsist/d60d4ec9dea279406916b604555ac21e
- https://sources.debian.org/src/python-stdnum/2.2-1/stdnum/in_/gstin.py
- https://www.wikipedia.org/wiki/GODL
- https://www.wikipedia.org/wiki/Template:GODL-India-text
- https://wiki.openstreetmap.org/wiki/Open_Geospatial_Data_from_Government_of_India
- https://www.business-standard.com/amp/finance/personal-finance/paytm-upi-users-can-now-download-expense-statements-in-excel-format-125031100272_1.html
- https://www.business-standard.com/technology/tech-news/meta-bans-ai-chatbots-from-whatsapp-business-api-chatgpt-to-shut-down-jan-2026-125102200335_1.html
- https://techcrunch.com/2025/10/18/whatssapp-changes-its-terms-to-bar-general-purpose-chatbots-from-its-platform/
- https://www.freepressjournal.in/tech/how-much-does-india-have-to-pay-for-whatsapp-messages-from-october-1
- https://www.storyboard18.com/amp/digital/breaking-govt-notifies-final-dpdp-rules-sets-staggered-rollout-with-key-obligations-for-data-fiduciaries-84201.htm
- https://www.scconline.com/blog/post/2025/12/26/digital-personal-data-protection-rules-2025-key-highlights/
- https://webiis10.mondaq.com/india/data-protection/1706878/indias-digital-personal-data-protection-act-phased-rollout-and-key-compliance-milestones
- https://yourstory.com/2025/11/digital-personal-data-protection-dpdp-rules-2025-rollout-over-18-months
- https://www.legal500.com/intelligence/india/privacy/a-closer-look-at-the-dpdp-rules-2025

---

### Conclusion

LedgerGuard's lack of a live government data feed works in its favour. Because the owner has to download his own 2B and IMS files, and has to act on the portal himself, the prototype matches how GSTN designed consent: the taxpayer stays in the loop. That position is also easier to defend to judges than a scraper. The real differentiators are the parts no API supplies: reading messy paper bills, the cited rate and validation packs, and turning a 2B mismatch into a supplier chase that the owner approves.

The weakest link is supplier filing status. It is the most valuable signal for "chase to closure", and it has no lawful free source, so the team should state openly that it is a paid production dependency. Before demo day, check the 10 rate-pack rows and the Tamil Nadu state code against primary text. Those two items are where an accountant judge is most likely to probe.
