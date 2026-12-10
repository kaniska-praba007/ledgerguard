# R7 · Existing solutions: build on, integrate or differentiate

*LedgerGuard AI research, 9 Dec 2026. Labels: **FACT** (cited), **VENDOR CLAIM**, **THIRD-PARTY**, **UNVERIFIED**, **PROPOSAL**. The full sourced report (comparison of 25+ products, with every link) is the appendix below, copied from `reports/GST software for micro businesses.md`. The notes are in `research_notes/GST software for micro businesses/`.*

## 0. The finding in one line

**Finding a mismatch is now standard. Getting it fixed is not.** About a dozen products match bills against GSTR-2B (Tally, Zoho, myBillBook, BUSY, ClearTax, Vyapar TaxOne, hisabkitab, India Compliance…). None of them, in any source we found, follows one mismatch through a message to the supplier and then confirms the fix in the next 2B. The products that are strong on GST are English-only and built for accountants. The products that speak the owner's language (OkCredit, 11 languages) do no 2B matching. **No product had verified Tamil or Kannada voice in a GST workflow.** This gap is shown by absence of evidence, so it is marked UNVERIFIED as a negative (appendix §1).

## 1. Decision table (PROPOSAL for your checkpoint)

| Option | Role for LedgerGuard | Why |
|---|---|---|
| **ERPNext + India Compliance** (open source, GPL-3.0) | **Integrate with (production)**: the back-office reconciliation and portal engine, and an optional CA workspace. **Don't build the 2-day prototype on it.** | It is the most complete open GST stack: 2A/2B/IMS logic, releases every 1–3 weeks (v16.12.0, 7 Dec 2026). The prototype gets no live data from it, because its portal calls still need a real GSTIN and the taxpayer's OTP consent (R6). Setting it up would cost build time without changing the demo. **Borrow** its match labels (Mismatch / Only in 2B / Only in Books / Manual) so the CA view uses words accountants already know. Before production, get the per-credit price and the name of its GSP in writing; licence posture needs legal review. |
| **Odoo l10n_in** | Differentiate; integrate only if a CA already uses it | Portal matching reportedly Enterprise-only; IMS not documented |
| **Frappe Books, GNUKhata, Akaunting** | Ignore | End-of-life, or no 2B |
| **TallyPrime** | **Integrate with (production connector #1)** | This is where CAs and munims work. Its export is the most open (XML/JSON/ODBC). Every mismatch action it documents corrects the owner's own books; none reaches the supplier |
| **Zoho Books** | Integrate (connector, later) | Has IMS; service businesses use it |
| **Vyapar, myBillBook, BUSY, Swipe** | **Stay neutral; read their exports** | They own the owner's billing habit. myBillBook finds the mismatch and then tells the owner to "check supplier filing status" |
| **OkCredit / Khatabook** | Learn from them; possible distribution partner | They have the vernacular khata feel and the WhatsApp reminder habit, aimed at customers rather than suppliers |
| **ClearTax, IRIS, GSTHero, Cygnet** | Differentiate | Their supplier follow-up is by email or payment holds, built for accounts-payable teams. A micro owner has neither |
| **Vyapar TaxOne (ex-Suvit)** | Differentiate; **biggest distribution threat** | Combines CA reconciliation with IMS, AI bill reading, 1.5 cr Vyapar users (VENDOR CLAIM), and a WhatsApp chat that is "coming soon" (aimed at client chasing, not suppliers) |
| **hisabkitab** | Differentiate; **closest startup** | WhatsApp bills, 2B matching, from ₹2,999/yr, seed round at ₹20 cr valuation (mid-2026). Expect it to add supplier nudges |
| **CA practice tools** (KDK, Gen GST, EasyGST…) | Feed them, don't fight them | ₹4,500–15,000/yr (THIRD-PARTY). LedgerGuard's English evidence pack exports into the CA's workflow |

**So: Differentiate on the closure loop, integrate for data, build on nothing heavy for the demo.**

## 2. What we differentiate on (the claim to defend)

> **The only tool that gets a specific supplier to fix a specific bill, in each person's own language, and proves it from the next 2B.**

The claim stands on four things. Competitors can copy the first:
1. **Supplier chase, timed to the 11th.** R2's review showed that a fix only changes this month's cash if the supplier files by the 11th. Nobody else times the chase around that cut-off.
2. **Closure verified from the next 2B**, which turns each case into "₹ recovered".
3. **Per-person language and voice:** Tamil owner, Kannada supplier, English CA.
4. **The CA evidence log** (the Exception Passport), which makes the CA an ally and a channel.

**Don't compete on** bill capture or 2B matching, which are now table stakes. **Copy** the approve-before-saving pattern (Zoffer, AawazAI).

## 3. The AI-agentic layer (PROPOSAL; product level, no architecture)

These are the report's six agents (appendix §5), adjusted for R2's timing and R6's consent findings.

| Agent | What it does for the person | Owner sees | In the 2-day build? |
|---|---|---|---|
| **Capture** | Turns a photo, PDF, QR or a Tamil/Tanglish voice note into a bill. Reads it back; saves nothing until confirmed | Decide (1 tap) | **IN** |
| **Explainer** | Puts IMS choices and the four numbers into the owner's words: "If you do nothing, this bill counts as accepted on the 14th" | Explain | **IN** |
| **Supplier chase** | From the **1st to the 9th**, compares captured bills with what suppliers have filed (IMS/2A). Drafts a polite message in the **supplier's** language for the owner to send: "Please include bill 0457 in your return by Friday 11th" | Decide (send / skip) | **IN** (the signature moment) |
| **Closure verifier** | On the 14th, checks the 2B. Closes the case, or moves it to "back next month if filed by 11 Jan" with a deadline tracker (30 Nov 2027; r.37A) | Notify | **IN** (one case, two cycles) |
| **CA evidence pack** | Builds an English month log: bills, matches, every message and reply, proof of closure, credit recovered vs still at risk | — (CA view) | **IN** (Exception Passport) |
| **Supplier reliability memory** | Keeps each supplier's track record ("late 3 of 6 months; ₹ at risk") | Explain | **ROADMAP**: one synthetic line in the mock |

**Guardrails (FACT-driven):**
- Messages go from the owner's own number as approved drafts (DPDP; R6 §4).
- IMS clicks stay human.
- Blocked-credit and RCM cases are flagged for the accountant to decide, never concluded (R2 §6–7).
- The assistant stays bills-and-GST only (WhatsApp general-AI ban).

**Cut from the agent layer for now:** automatic IMS actions, automatic sending to suppliers, payment holds, and the live supplier filing-status lookup (which is paid).

## 4. Threats and fallback
- **hisabkitab adds supplier nudges.** Our lead is the 11th-timed chase, portal-verified closure, Tamil/Kannada voice, and a "₹ recovered" metric.
- **Vyapar TaxOne ships WhatsApp.** We stay neutral to the billing app; partnership or acquisition is a plausible outcome.
- **ClearTax moves down-market.** Its model needs an accounts-payable team and payment leverage; our price band is ₹3–4k/yr.
- **Fallback:** become the vernacular voice front end that the CA tools lack.

## 5. Open questions for the 10 Dec calls
- **CA:** "When a client's supplier hasn't filed, who chases, how, and how do you know it's fixed?" This tests the closure gap from the user side.
- **CA:** "Do you use Tally, ERPNext or something else for 2B?" This decides connector #1.
- **Owner:** "Last time a supplier's bill was missing, what did you do?" (call script Q4)

---

# Appendix: full sourced report (unchanged copy)

## Close the supplier loop that GST tools leave open

The tools that help Indian micro-enterprises and their accountants with GST can find 2B and IMS mismatches. None of them, in the sources reviewed, makes sure those mismatches get fixed. Matching purchases against GSTR-2B is now standard. TallyPrime, Zoho Books, myBillBook, BUSY, Marg, ClearTax, GSTHero, Cygnet, Vyapar TaxOne, hisabkitab and the open-source ERPNext India Compliance app all claim it, and Tally, Zoho, ClearTax, GSTHero, Vyapar TaxOne and India Compliance also handle IMS accept/reject/pending. What happens after a mismatch is found splits by market. Micro-business billing apps stop at "correct your own books". Enterprise and CA platforms send the supplier an email, or hold the supplier's payment. No source showed a single mismatch tracked from detection, through a message to the supplier, to confirmation in the next 2B/IMS. The products with the GST depth are English-first and run on desktop or by CA staff. The products with vernacular reach (OkCredit's 11 languages, Vyapar's claimed 9+) have little GST reconciliation. No source confirmed voice input tied to GST in any established product. For LedgerGuard AI, the recommended base for both the prototype and production is **ERPNext with the open-source India Compliance app (GPL-3.0)**, used as a back-office reconciliation and portal engine behind a WhatsApp, voice and vernacular agent layer. The other products are better treated as competitors or as data sources (Tally XML, Zoho REST, Excel exports). The main threats are hisabkitab (funded, WhatsApp-first, already matches against 2B), Vyapar plus TaxOne (owner distribution and CA tooling in one company) and ClearTax (if it brings its vendor-messaging features down-market).

Notation used throughout: "VENDOR CLAIM" marks a statement from the product's own marketing; "THIRD-PARTY" marks comparison blogs or review sites; "UNVERIFIED" marks anything the research could not confirm from a fetched source. Research date: 9 Dec 2026.

### 1. Executive summary: five gaps no product fills

- **Detection is commoditised; closure is not.** Every serious GST product now matches purchases against 2B. Tally's documented actions after a mismatch are all corrections to your own books: mark as reconciled, change the date, raise a debit or credit note, exclude the entry ([Tally help](https://help.tallysolutions.com/gstr-2b-reconciliation/)). Enterprise tools email suppliers or withhold their payments ([ClearTax](https://cleartax.in/gst), [Cygnet](https://www.cygnet.one/products/cygnet-tax/gst-compliance)). No source showed one case per mismatch that is re-checked against the next 2B/IMS and then closed or escalated. (The closure gap itself is UNVERIFIED as a negative: it rests on absence of evidence.)
- **Micro owners have no channel to chase suppliers, and no leverage over them.** Withholding payment works for enterprise accounts-payable teams. A kirana owner buying from a large distributor has no such lever, so follow-up has to be persistent, polite and in the supplier's own language. Email-centric CA tools (IRIS, GSTHero, ClearTax) are not built for that ([IRIS KB](https://irisgst.com/kb/vendor-management-feature-enabled-on-iris-sapphire/), [GSTHero](https://gsthero.com/)).
- **Vernacular reach and GST depth sit in different products.** OkCredit supports Tamil, Kannada, Hindi and 8 more languages but has no GSTR-1 filing or 2B matching ([OkCredit](https://okcredit.in/llms.txt)). TallyPrime's display UI is available only in Arabic and Bangla, although data can be entered in Indian languages ([Tally help](https://help.tallysolutions.com/tally-prime/welcome-to-tally-prime/use-tallyprime-in-your-preferred-language/)). No source confirmed Tamil or Kannada voice in any GST reconciliation workflow.
- **IMS decisions are hard for owners to understand.** IMS sits inside CA and enterprise tools and Tally or Zoho screens ([Zoho IMS](https://www.zoho.com/in/books/accounting-software-features/invoice-management-system/)). Nothing explains "accept, reject or keep pending, and what it does to my ITC" to a shop owner in Kannada by voice. One example of what is at stake: under Zoho's IMS, a record with no action is deemed accepted when 2B is generated, and a record marked Pending stays out of 2B and GSTR-3B.
- **The CA hand-off is unstructured.** CA practice tools cost about ₹4,500–25,000 per firm per year, which works out to about ₹100–400 per client (THIRD-PARTY, [aidukan.in](https://aidukan.in/gst-software-for-ca-india/)). CA staff still chase clients and suppliers by hand. Vyapar TaxOne Chat, which targets the CA-to-client document chase, is still "Coming Soon" ([Vyapar TaxOne](https://taxone.vyapar.com/gst-reconciliation-feature)). A clean, English evidence log of closed mismatches handed to the CA is unclaimed.

### 2. Comparison table

"Closure" means the product goes beyond detection to supplier follow-up tracked to resolution. Prices are public figures where one exists; otherwise the source type is stated.

| Product | Category | GST features (incl. 2B/IMS) | Goes beyond detection to supplier closure? | Languages / voice | APIs / exports | Price (public) | Licence | Recommendation |
|---|---|---|---|---|---|---|---|---|
| ERPNext + India Compliance | Open-source ERP + GST app | e-invoice, e-way bill, GSTR-1, 2A/2B purchase reconciliation, **IMS actions**, GSTIN validation, 2A/2B export tool ([repo](https://github.com/resilient-tech/india-compliance)) | No. Detection plus categories (Mismatch / Only in 2B / Only in Books / Manual). ERPNext had GST reminder emails to suppliers in v13 ([v13 docs](https://docs.frappe.io/erpnext/v13/user/manual/en/regional/india/gst-reminders)); a mismatch-mail action today is UNVERIFIED | English-first web UI; Frappe translation framework; vernacular coverage UNVERIFIED; no voice | Frappe REST API (full); open code | App free. API credits pay-per-use, minimum 1,000 per year, per-credit price not public. Bundled free on Frappe Cloud ([docs](https://docs.frappe.io/erpnext/gst-api-credentials-and-credits)) | GPL-3.0 | **Build on / integrate with (chosen base)** |
| Odoo l10n_in | Open-source ERP localisation | e-invoice, e-way bill, GSTR-1 filing, 2B fetch and match, fetch vendor e-invoices as draft bills, GSTIN status; **IMS not mentioned** ([Odoo 19 docs](https://www.odoo.com/documentation/19.0/applications/finance/fiscal_localizations/india.html)) | No | Not researched | XML-RPC / JSON-RPC (UNVERIFIED) | Portal filing and matching reportedly Enterprise-only ([forum](https://www.odoo.com/hi_IN/forum/help-1/india-localization-module-l10n-in-reports-gstr-missing-from-odoo-16-228591)); paid add-ons for Community | Community LGPL-3 (UNVERIFIED) | Differentiate from; integrate only if a CA already uses it |
| Frappe Books | Open-source light accounting | Old desktop app archived (EOL Oct 2026); new web PWA announcement mentions no GST features ([forum](https://discuss.frappe.io/t/announcing-a-new-frappe-books/165047)) | No | Old app had translations into 17 languages incl. Hindi and Gujarati | Frappe framework | Free | Old: AGPL-3.0; new: not stated | Differentiate from; watch |
| GNUKhata | Open-source accounting | GST invoices and notes (maintainer claim); v8.0 says key capabilities are partial ([release note](https://gnukhata.org/blog/v8-releasenote/)) | No | Not found | Not found | Free | Open source (licence not checked) | Differentiate from |
| Akaunting | Open-source accounting | No India GST app (its GST app is for Australia) ([Akaunting](https://akaunting.com/apps/gst-au)) | No | Not researched | Not researched | Free core | Open source (licence not checked) | Differentiate from |
| Building blocks | Libraries | GSTIN checksum (python-stdnum, gstin-tools), HSN/SAC list; open-source OCR and 2B scripts are stale or hobby-grade | n/a | n/a | Libraries | Free | Various (GSTBot is MIT) | Integrate validators and HSN data; build OCR and matching yourself |
| TallyPrime | Desktop accounting | 2A/2B download, 2B reconciliation (13+ statuses), **IMS accept/reject/pending**, recompute 2B ([help](https://help.tallysolutions.com/gstr-2b-reconciliation/)) | No. Actions are corrections to own books only | Regional-language data entry; display UI only Arabic/Bangla; no voice found | XML over HTTP (port 9000), ODBC, JSON, TDL ([dev docs](https://help.tallysolutions.com/developer-reference/integration-capabilities/methods-technologies/)) | Silver ₹22,500 / Gold ₹67,500 one-time; rental from ~₹750 per month (THIRD-PARTY reseller) | Proprietary | Integrate with (connector, production phase 2) |
| Vyapar | Mobile/desktop billing | GST invoices, e-invoice, e-way bill, reports; **no 2B reconciliation found** in the core app | No | 9+ languages claimed; App Store lists English and Hindi; voice UNVERIFIED | Excel/PDF exports; no public API found | Desktop from ₹3,399 per year (THIRD-PARTY); free tier disputed | Proprietary | Differentiate from; ingest its exports |
| myBillBook (FloBiz) | Mobile billing | Automatic 2B matching (Matched / Missing / Value mismatch / Needs review); GSTR-1/2/3B reports shared with CA ([vendor](https://mybillbook.in/s/gst-reconciliation-software/)) | No. Suggests a manual "check supplier filing status" step | English/Hindi (GetApp); "several" languages (SoftwareSuggest); Tamil per GoodFirms; these conflict | No public API found | Plus ₹3,490 per year; Pro ₹3,990; Pro Max from ₹570 per month | Proprietary | Differentiate from |
| Marg ERP | Desktop ERP (distribution/pharma, UNVERIFIED) | 2A/2B/IMS reconciliation claimed (low confidence) | No evidence | Not found | Not found | No official price found | Proprietary | Differentiate from; investigate integration |
| BUSY | Desktop accounting | 1-click GSTR-1/2A/2B/3B reconciliation (Standard tier and up), e-invoice via IRP ([pricing](https://busy.in/pricing.md)) | No evidence | Not stated | No public API ("data exchange among BUSY users") | ₹5,000–10,000 per year, or ₹11,000–22,000 perpetual | Proprietary | Differentiate from; ingest its exports |
| Swipe | Mobile/web billing | GST invoices, GSTR-1, 30–40+ reports; **no 2B found** | No | Not found; AI bill creation on WhatsApp (VENDOR CLAIM) | Shopify app; no public API found | Conflicting figures: ₹2,999–4,199 per user per year, or ₹399 per month | Proprietary | Differentiate from; learn from its WhatsApp user experience |
| Zoho Books | Cloud accounting | GST filing, 2B fetch with Matched / Partially Matched, **IMS dashboard**, regenerate 2B ([help](https://www.zoho.com/in/books/help/gst/gstr2b-reconcile.html)) | No vendor follow-up for 2B found | Not found; Zia AI assistant UNVERIFIED | REST API (OAuth and limits UNVERIFIED) | Free up to ₹7,999 per org per month; Standard ₹749 per month billed annually | Proprietary | Integrate with (connector, production phase 2) |
| Khatabook / OkCredit | Khata (credit ledger) apps | GST invoicing (OkCredit: Premium plan only); no GSTR filing or 2B | No. Reminders go to customers, not suppliers | OkCredit: 11 languages incl. Tamil, Kannada, Hindi; Khatabook voice claim from a secondary blog only (UNVERIFIED) | Khatabook owns BizAnalyst, a mobile layer over Tally | OkCredit Basic free; Premium price not found | Proprietary | Learn from or partner (distribution) |
| ClearTax (Clear GST) | Enterprise/CA platform | AI fuzzy matching (150+ rules), smart IMS actions, 2B vs purchase register, bulk filing ([ClearTax](https://cleartax.in/gst)) | Partial: custom emails and reminders, auto-drafted bulk vendor email, payment holds; WhatsApp claimed inconsistently. Resolution tracking per supplier unconfirmed | English; no voice | GSP/APIs (terms not collected) | Custom: ~₹10–25k per year per CA firm (THIRD-PARTY) | Proprietary | Differentiate from (main enterprise threat) |
| IRIS Sapphire / Peridot | GSP / enterprise | Reconciliation, vendor management, GSTIN/filing-status lookup API (Peridot) | Partial: single and bulk email reminders to vendors | English | Peridot API | Quote-based | Proprietary | Integrate with Peridot only if a supplier-lookup API is needed; otherwise differentiate |
| Cygnet Tax | Enterprise | AI/ML 2B reconciliation, IMS, AP-linked payment withholding | Partial: payment leverage, not messaging | English | Enterprise integrations | Not published | Proprietary | Differentiate from |
| GSTHero | GSP / CA | "Agentic AI", IMS dashboard, "auto-notify suppliers", CA dashboard, GSP APIs ([GSTHero](https://gsthero.com/)) | Partial: one-click emails to defaulting suppliers (THIRD-PARTY); channel unstated | English | GSP APIs | Not published; free trial | Proprietary | Alternative GSP partner; differentiate on the owner side |
| Masters India | GSP / enterprise | 2A/2B, IMS, ERP integration, vendor checks, Invoice OCR API ([OCR API](https://docs.mastersindia.co/masters-india-apis/invoice-ocr-api/ocr-tax-invoice-api)) | No messaging found | English | GST and OCR APIs for developers | Not published | Proprietary | Candidate GSP / OCR fallback for production |
| KDK ExpressGST / Spectrum | CA practice desktop/cloud | Multi-GSTIN status dashboard, notice tracking | No evidence | English | Not researched | ₹4,999–14,999 per year (THIRD-PARTY); "from ₹20/day" | Proprietary | Differentiate from; export evidence in formats CAs can use |
| Gen GST (SAG Infotech) | CA practice desktop | Filing, IMS approve/reject | No evidence | Not researched | Not researched | Desktop ₹7,999–15,000 per year; online ₹5,999–12,000 (THIRD-PARTY) | Proprietary | Differentiate from |
| EasyGST | CA practice | Filing; bulk filing weak above ~80 GSTINs (THIRD-PARTY) | No evidence | Not researched | Not researched | ₹4,500–10,000 per year (THIRD-PARTY) | Proprietary | Differentiate from |
| Vyapar TaxOne (ex-Suvit) | CA bookkeeping automation | GSTR-1 vs 2A/2B/IMS, 30+ checks, AI invoice reading, Tally sync; TaxOne Chat (WhatsApp, "Coming Soon") ([TaxOne](https://taxone.vyapar.com/gst-reconciliation-feature)) | No. Its follow-ups are CA-to-client, not supplier | English; WhatsApp chat planned | Tally sync; Tally/QuickBooks/Xero integration claimed | Not on page; ₹8k–25k+ per year (THIRD-PARTY, conflicting) | Proprietary | Differentiate from (major threat) |
| hisabkitab | AI/WhatsApp-first | WhatsApp bills to entries, Q&A on books, 2B matching ([hisabkitab](https://hisabkitab.co/)) | Not claimed | Languages/voice not stated | Not found | From ₹2,999 per year | Proprietary | Differentiate from (closest startup) |
| HelloBooks.ai ("Noor") | AI/WhatsApp-first | WhatsApp agent; claims direct GSTR-1/3B filing; "95%+" categorisation ([HelloBooks](https://hellobooks.ai/in)) | Not claimed | Not stated | Not found | Not collected | Proprietary | Differentiate from |
| Zoffer | AI/WhatsApp-first | WhatsApp bill photo to draft entry, owner approves before posting ([Zoffer](https://zoffer.in/)) | Not claimed | Not stated | Not found | Not collected | Proprietary | Differentiate from; copy the approve-before-posting pattern |
| AawazAI, StartupKhata, Hisaab Babu, Assurik | AI/WhatsApp-first | Voice/chat bookkeeping (AawazAI); "single-click GSTR-1 via WhatsApp" (StartupKhata); shopkeeper invoicing (Hisaab Babu); "Finz AI" (Assurik) | Not claimed | AawazAI claims voice | Not found | Hisaab Babu has a free plan; others not collected | Proprietary | Differentiate from |

### 3. Per-product notes: what micro owners still struggle with

#### Open-source options supply the engine but not the experience

**ERPNext + India Compliance** has the most complete open GST stack. It covers e-invoice, e-way bill, GSTR-1, 2A/2B purchase reconciliation, IMS invoice actions and GSTIN validation ([GitHub](https://github.com/resilient-tech/india-compliance)). Releases come every one to three weeks: v16.12.0 on 7 Dec 2026 added e-invoice fields on purchase invoices, v16.11.2 named suppliers from GSTIN and 2A/2B records, and v16.10.1 fixed the IMS detail view and stopped 2B regeneration for periods whose GSTR-3B is already filed ([Releases](https://github.com/resilient-tech/india-compliance/releases)). The repository has about 294 stars and 5,743 commits, under **GPL-3.0**. Its match categories are Mismatch, Manual Match, Only in 2A/2B and Only in Books ([Frappe docs](https://docs.frappe.io/erpnext/purchase-reconciliation-gstr-2b-mismatch)). Calls to the GST portal cost credits: **1 credit = 1 request**, the minimum purchase is 1,000 per year (an older mirror says 2,500), credits are non-refundable, and the trial is 500 credits for 3 months (other sources say 1,000) ([India Compliance docs](https://docs.indiacompliance.app/docs/getting-started/india_compliance_account); [mirror](https://0c1399ae.india-compliance-docs.pages.dev/docs/getting-started/india_compliance_account)). **The per-credit price is not public** ([FAQ](https://indiacompliance.app/faq); [TechBloat](https://www.techbloat.com/software/india-compliance/)). **Frappe Cloud sites get API access bundled at no extra cost** ([Frappe docs](https://docs.frappe.io/erpnext/gst-api-credentials-and-credits)). The GSP behind the account is not named. Owners and implementers are confused about who pays the GSP and ASP charges, whether the app is free, and whether purchased credits are showing up ([forum 1](https://discuss.frappe.io/t/is-india-compliance-not-free-to-use/110166); [forum 2](https://discuss.frappe.io/t/confusion-regarding-gsp-and-asp-charges/117667); [forum 3](https://discuss.frappe.io/t/are-india-compliance-api-charges-free-for-users-on-frappe-cloud-or-are-there-any-additional-costs/162732); [forum 4](https://discuss.frappe.io/t/api-credits-purchases-not-reflecting/98136)). ERPNext is a full ERP. Frappe itself describes its lighter Frappe Books as "a stepping stone to ERPNext", which shows how heavy ERPNext is for a micro owner ([forum](https://discuss.frappe.io/t/announcing-a-new-frappe-books/165047)). It has an English, desktop-style UI, no WhatsApp or voice capture, and supplier-mail actions in reconciliation are UNVERIFIED. ERPNext v13 did send GST reminder emails to suppliers ([v13 docs](https://docs.frappe.io/erpnext/v13/user/manual/en/regional/india/gst-reminders)). Install is `bench --site [site] install-app india_compliance` ([Frappe docs](https://docs.frappe.io/erpnext/india-compliance-app)). A non-Frappe tool, "Reconciler", also matches 2B against the purchase register for ERPNext ([forum](https://discuss.frappe.io/t/introducing-reconciler-gstr-2b-vs-pr-matching-tool/74915)).

**Odoo l10n_in** (Odoo 19) covers e-invoice, e-way bill, GSTR-1 submission, 2B retrieval with auto-matching and Re-Match/Reset/Mark-complete, and GSTIN status checks. It can also "Fetch Vendor E-Invoiced Document" to create draft bills from suppliers' e-invoices, which avoids OCR for those suppliers. It routes through the GSP BVM IT Consulting, and **IMS is not mentioned** ([Odoo 19 docs](https://www.odoo.com/documentation/19.0/applications/finance/fiscal_localizations/india.html)). A forum answer, not official documentation, says the GSTR reports module is Enterprise-only ([forum](https://www.odoo.com/hi_IN/forum/help-1/india-localization-module-l10n-in-reports-gstr-missing-from-odoo-16-228591)). Paid third-party apps fill the gap for Community users ([Pokutsoft 18.0](https://apps.odoo.com/apps/modules/18.0/l10n_india_gst_returns); [19.0](https://apps.odoo.com/apps/modules/19.0/l10n_india_gst_returns); [LucidBrainz](https://apps.odoo.com/apps/modules/18.0/lb_gstr_enhanced)). A Tax Returns dashboard with a 2B report was awaiting approval in a Sept 2025 docs PR ([PR 14575](https://github.com/odoo/documentation/pull/14575)). For micro owners the problem is the same as ERPNext: it is ERP-shaped, and the portal features cost money.

**Frappe Books**: the offline desktop app (AGPL-3.0, about 5k stars, translations including Hindi and Gujarati) **reached end-of-life in Oct 2026** ([GitHub](https://github.com/frappe/books)). Its web-PWA successor is develop-branch only, needs Frappe v17+, mentions no GST features and states no licence ([forum](https://discuss.frappe.io/t/announcing-a-new-frappe-books/165047)). That leaves no maintained offline open-source GST tool in the Frappe ecosystem.

**GNUKhata** markets GST-compliant invoices ([gnukhata.org](https://gnukhata.org)), but v8.0 (Aug 2025) admits that key capabilities are partial, and the v8.0 alpha had no GST ([release note](https://gnukhata.org/blog/v8-releasenote/); [v8.0a](https://gnukhata.org/blog/announcing-gnukhata-v8.0a)). Its about page still lists version 5.25 and its SourceForge page was last updated in 2020 ([about](https://gnukhata.org/about); [SourceForge](https://sourceforge.net/app/gnukhata/)). **Akaunting** has no India GST app, and its forum users ask how to model CGST, SGST and IGST ([Akaunting GST AU](https://akaunting.com/apps/gst-au); [forum](https://akaunting.com/forum/discussion/general/gst-and-hsn-as-per-india-requirements)). Hobby projects such as "Free GST Billing Software" exist ([GitHub](https://github.com/IamRamgarhia/Free-GST-Billing-Software)). No India GST evidence turned up for LedgerSMB.

**Building blocks.** For GSTIN check digits there are python-stdnum ([Debian source](https://sources.debian.org/src/python-stdnum/2.2-1/stdnum/in_/gstin.py)) and several JS and Python validators ([gstin-utils](https://www.pkgstats.com/pkg:gstin-utils); [gstin-tools](https://www.pkgstats.com/pkg:gstin-tools); [@ashwinbande/validators](https://npmjs.org/package/@ashwinbande/validators); [sgf-gstin-validator](https://npmjs.com/package/sgf-gstin-validator); [gstin-validator](https://pypi.org/project/gstin-validator/); [Devil7 validator](https://github.com/Devil7-Softwares/GSTIN-Validator); [checksum gist](https://gist.github.com/karthikeyan5/f7b28e66ac9617603622491950bda77a)). HSN/SAC data is in hsn-code-package ([README](https://cdn.jsdelivr.net/npm/hsn-code-package@2.3.1/README.md)). Open-source Indian invoice OCR is thin. An academic rule-based pipeline on 150 Tiruppur and Surat textile invoices reports **89% exact match on structured fields, falling to 78%** for MSMEs buying from several wholesalers ([arXiv 2507.07029](https://arxiv.org/html/2507.07029v1)). Indic invoice datasets are being sought ([HF forum](https://discuss.huggingface.co/t/seeking-indic-document-dataset-india-invoices-receipts-utility-bills-payment-advices-packing-lists-commercial-invoices-credit-notes/177055)). Other OCR and AI leads are a RAG-based GST chatbot ([ecosyste.ms](https://awesome.ecosyste.ms/projects/github.com%2Fam-ankitgit%2Findian-gst-chatbot-with-invoice-analysis)) and purchase-ocr ([docs](https://www.mintlify.com/bnishit/purchase-ocr/introduction)). Commercial OCR comparators are Apify at $0.02 per invoice (VENDOR CLAIM, [Apify](https://apify.com/rowforge/gst-invoice-parser)) and the Masters India OCR API ([docs](https://docs.mastersindia.co/masters-india-apis/invoice-ocr-api/ocr-tax-invoice-api)). 2B reconciliation scripts are stale or small: [vkWeb/gstr-reconciliation](https://github.com/vkWeb/gstr-reconciliation) was last pushed in 2022, and there are MIT-licensed [GSTBot](https://github.com/r2st/GSTBot) ([DEV](https://dev.to/sumaninster/gst-reconciliation-software-gstbot-1m1e)), a [Python fuzzy-matching guide](https://dev.to/robinsinghvi/how-to-automate-gstr-2a-reconciliation-with-python-a-practical-guide-for-indian-accountants-mpo) and CA-built tools in the [ICAI AI gallery](https://ai.icai.org/usecases_details.php?id=152). AI4Bharat Indic speech and translation models are relevant for vernacular voice but were not verified in this research (UNVERIFIED).

#### Billing apps own the owner relationship but stop at the owner's books

**TallyPrime** is the deepest of the billing products. It downloads 2B from inside the product, its reconciliation report shows Reconciled, Mismatched, three kinds of Potential match, Only in Books, Only on Portal and Rejected in IMS, and it supports IMS accept/reject/pending, recomputing 2B and uploading IMS actions to the portal ([2B help](https://help.tallysolutions.com/gstr-2b-reconciliation/); [IMS help](https://help.tallysolutions.com/tally/manage-ims-inward-supplies/); [IMS inward](https://help.tallysolutions.com/invoice-management-system-inward-in-tallyprime/); [features](https://tallysolutions.com/features/taxation/)). A July 2026 article about IMS reconciliation and HSN validation in TallyPrime 7.1 is known only from a search snippet and is UNVERIFIED ([Tally article](https://tallysolutions.com/smart-moves/expert-insights/ims-reconciliation-hsn-validation-gst-compliance/)). Prices are Silver ₹22,500 and Gold ₹67,500 one-time, plus TSS renewal at ₹4,500 or ₹13,500 per year, or rental from about ₹750 per month (THIRD-PARTY: [tallysupport.in](https://tallysupport.in/guides/tallyprime-price-list-2026.php); [incorpx](https://www.incorpx.io/blog/tallyprime-price-2026-silver-gold-tss); [markitsolutions](https://www.markitsolutions.in/pricing/)). Tally is the most open of the commercial products for integration. It offers an XML-over-HTTP server (port 9000), ODBC, JSON import and export, and TDL ([server](https://help.tallysolutions.com/tallyprime-as-server/); [JSON](https://help.tallysolutions.com/json-based-export-import/); [getting started](https://help.tallysolutions.com/getting-started-with-tally-integrations/); [methods](https://help.tallysolutions.com/integration-methods-and-technologies/)). The display UI comes only in Arabic and Bangla, though data can be entered in regional languages, and Tally publishes Kannada release notes. Tally.ERP 9 had a 9-language UI ([Kannada notes](https://help.tallysolutions.com/tally-prime/release-4-0-other-languages/kannada-release-notes-tallyprime-release-4/); [ERP 9](https://help.tallysolutions.com/article/te9rel49/07_MULTI-LINGUAL_FEATURES/Multilingual_Capabilities_in_TallyERP.htm)). For micro owners the hard parts are the price, a Windows desktop, a trained operator, and the fact that every documented mismatch action changes the owner's own books, while none reaches the supplier.

**Vyapar** claims "1.5 Cr+ MSMEs", GST invoices, e-invoice, e-way bill, WhatsApp bill sharing and payment reminders to customers, and "9+ languages" (VENDOR CLAIM, [vyaparapp.in](https://vyaparapp.in/home); [lp](https://vyaparapp.in/lp)). Its App Store listing names only English and Hindi ([App Store](https://apps.apple.com/us/app/vyapar-billing-accounting/id6478382307)). The research found no 2B reconciliation in the core app. Desktop plans start at about ₹3,399 per year ([Capterra](https://www.capterra.com/p/180579/Vyapar/pricing/); [Taxaj](https://www.taxaj.com/learn/best-gst-billing-software-indian-retailers-2026/)). Whether there is a free tier is disputed ([xpay.sh](https://www.xpay.sh/saas-pricing/vyapar/); the official [pricing page](https://vyaparapp.in/pricing) could not be fetched). Reviewers report slow loading, bugs after updates, mobile-to-desktop sync problems and weak support ([Capterra reviews](https://www.capterra.com/p/180579/Vyapar/reviews/)), and praise its automatic GST calculation ([G2](https://www.g2.com/survey_responses/vyapar-review-5159453)). Exports are Excel and PDF, which reportedly do not map cleanly to Tally ([AiAccountant](https://www.aiaccountant.com/blog/tally-vs-vyapar-gst-compliance); [GetApp](https://www.getapp.com/finance-accounting-software/a/vyapar/)). Vyapar also has an AI data-entry blog post ([Vyapar blog](https://vyaparapp.in/blog/?p=2713)). An r/Bookkeeping discussion about its free tier and lack of SOC 2 is UNVERIFIED (no direct link).

**myBillBook** (FloBiz) does automatic 2B matching with six result types and suggests "check the supplier's filing status" as the next step, but it describes no reminder or follow-up mechanism. Pricing is Plus ₹3,490 per year, Pro ₹3,990, and Pro Max from ₹570 per month, which is the tier with e-invoicing (VENDOR CLAIM, "1 Crore+ businesses", [myBillBook](https://mybillbook.in/s/gst-reconciliation-software/)). Reported languages conflict across listings ([GetApp](https://www.getapp.sg/software/2056738/mybillbook); [SoftwareSuggest](https://www.softwaresuggest.com/mybillbook); [GoodFirms](https://www.goodfirms.co/software/mybillbook)). It has 4.5 stars from 52 Capterra reviews ([Capterra](https://www.capterra.com/compare/180579-202732/Vyapar-vs-FloBooks)). The pain for micro owners is that the app identifies the mismatched supplier and then leaves the chasing to the owner.

**BUSY** sells 1-click GSTR-1/2A/2B/3B reconciliation, but 2B is ticked only on the Standard and Enterprise tiers, with an unexplained asterisk. Prices are ₹5,000–10,000 per year or ₹11,000–22,000 perpetual, it runs on Windows desktop, and no public API was found ([pricing](https://busy.in/pricing.md); [reconciliation](https://busy.in/accounting-software/gstr-reconciliation/); [GST](https://busy.in/accounting-software/gst-accounting/)). **Marg ERP**'s 2B/IMS claims come only from competitor and third-party pages, and no official price was found ([BUSY vs Marg](https://busy.in/busy-vs-marg.md); [Marg](https://margcompusoft.com/accounting_software.html); [echai](https://echai.ventures/startingup/r/marg-erp-pricing--t5-su-tools-money-r013)).

**Swipe** is the strongest WhatsApp-native billing experience: VENDOR CLAIM of AI bill creation on WhatsApp ([GetApp](https://www.getapp.com/finance-accounting-software/a/swipe/)). It offers GSTR-1 and 30–40+ reports but no 2B reconciliation, and its own blog names TallyPrime as the product with 2B ([Swipe blog](https://getswipe.in/blog/collections/best-automated-gst-calculation-softwares)). Pricing conflicts across sources ([SoftwareAdvice](https://www.softwareadvice.com/accounting/swipe-profile); [Shopify](https://apps.shopify.com/swipe-1)). It also runs on Windows via the [Microsoft Store](https://apps.microsoft.com/store/detail/swipe-billing-app/XPDF94GCVBDHSZ).

**Zoho Books** pulls 2B, groups records into Matched and Partially Matched, creates book entries for items found only in 2B, and has an IMS dashboard. Records with no action are deemed accepted, and Pending keeps them out of 2B and 3B ([2B help](https://www.zoho.com/in/books/help/gst/gstr2b-reconcile.html); [IMS](https://www.zoho.com/in/books/accounting-software-features/invoice-management-system/); [filing](https://www.zoho.com/in/books/filing-your-gst-return/)). It runs from a free plan to ₹7,999 per org per month, and API documentation is linked but plan limits are unclear ([pricing](https://www.zoho.com/in/books/pricing/)). It is used more by service businesses and tech-comfortable SMBs than by traders.

**Khatabook and OkCredit** own the vernacular WhatsApp reminder habit, but the reminders go to customers about money owed. OkCredit claims 11 languages including Tamil and Kannada and "30 million+" MSMEs, and puts GST billing in its paid Premium plan ([OkCredit](https://okcredit.in/khatabook-alternative); [llms.txt](https://okcredit.in/llms.txt)). A third-party estimate puts it at about 3.2M monthly active users ([AppGoblin](https://appgoblin.info/apps/in.okcredit.merchant)). Khatabook's language list is unnamed ([Techjockey](https://www.techjockey.com/detail/khatabook)). It owns BizAnalyst, a mobile layer over Tally ([businessoutreach](https://www.businessoutreach.in/?p=132071); [Capterra](https://www.capterra.com/p/197475/KhataBook/)), which shows that third-party mobile layers on Tally are an established pattern. A secondary blog says Khatabook has regional-language voice entry; this is UNVERIFIED ([kirana blog](https://thekedarai.pages.dev/articles/digital-billing-for-kirana-khatabook-vyapar-okcredit/); [AI Accountant on voice entry](https://www.aiaccountant.com/blog/voice-based-accounting-entry-india)).

#### CA and compliance platforms chase suppliers by email, for enterprises

**ClearTax** is the most advanced in vendor follow-up. It claims fuzzy matching with 150+ rules, "Match 10,000 documents in a minute", smart IMS recommendations, scheduled custom emails and reminders to vendors, auto-drafted bulk vendor emails, and vendor payment holds synced back to the ERP (all VENDOR CLAIMS: [GST](https://cleartax.in/gst); [AI ITC matching](https://cleartax.in/s/ai-itc-matching); [vendor risk](https://cleartax.in/s/vendor-compliance-risk); [docs](https://docs.cleartax.in/product-help-and-support/clear-finance-cloud/gst-compliance/gstr-2b-vs-pr-recon)). The WhatsApp vendor-messaging claim appears in search summaries and a third-party review but not on the fetched /gst page ([Max ITC](https://cleartax.in/s/max-itc?utm_ref=content_pages_navbar); [aidukan.in](https://aidukan.in/gst-software-for-ca-india/)). Pricing is custom, around ₹10–25k per year per CA firm (THIRD-PARTY). A user review mentions "1000–2000", which is UNVERIFIED. ClearTax is built for AP teams and large CA firms, not owners.

**IRIS Sapphire** sends single and bulk email reminders to vendors once a vendor master has been uploaded. **IRIS Peridot** is a GSTIN and filing-status lookup with APIs ([KB](https://irisgst.com/kb/vendor-management-feature-enabled-on-iris-sapphire/); [bulk mail](https://irisgst.com/?p=19127); [vendor mgmt](https://irisgst.com/kb/vendor-management/); [IRIS GST](https://irisgst.com/?p=8); [Peridot](https://irisgst.com/?p=17773)). Pricing is quote-based ([AI Accountant guide](https://www.aiaccountant.com/blog/gstr-2b-reconciliation-tools-overview-21da6)). For comparison, Sovos and GSTZen also document vendor-mail features ([Sovos](https://sovos.com/in/wiki/knowledge-base/gstr-2b-send-single-and-bulk-mail-to-vendors/); [GSTZen](https://www.gstzen.in/a/sending-emails-to-suppliers-from-gstzen.html)). **Cygnet Tax** uses AI/ML for reconciliation and can automatically withhold payments to non-compliant vendors ([Cygnet](https://www.cygnet.one/products/cygnet-tax/gst-compliance); [IMS blog](https://www.cygnet.one/blog/from-gstr-2b-to-gstr-3b-how-an-invoice-management-system-simplifies-gst-filing/)). **GSTHero** markets "Agentic AI", "auto-notify your suppliers", an IMS dashboard, a dashboard for CAs and GSP APIs. The channel is unstated, prices are unpublished and a free trial is offered ([GSTHero](https://gsthero.com/); [GSP](https://gsthero.com/?p=63803)). Its Shopify app delivers invoices by email and WhatsApp, which is not mismatch follow-up ([Shopify](https://apps.shopify.com/gst-advanced-pro)). **Masters India** offers 2A/2B, IMS and vendor checks, and sells GST and OCR APIs to developers. Prices are unpublished and no vendor-messaging feature was found ([blog](https://www.mastersindia.co/blog/best-gst-compliance-software-for-enterprises/)).

**CA practice tools.** All prices here are THIRD-PARTY from [aidukan.in](https://aidukan.in/gst-software-for-ca-india/) unless noted. KDK ExpressGST/Spectrum costs ₹4,999–14,999 per year, or "from ₹20/day" per [AI Accountant](https://www.aiaccountant.com/blog/gstr-2b-reconciliation-tools-overview-21da6). Gen GST costs ₹5,999–15,000 per year and supports IMS approve/reject. EasyGST costs ₹4,500–10,000 per year and is weak at bulk filing above about 80 GSTINs. Saral GST costs ₹6,900–15,000, and OptoTax is free. Winman costs about ₹13,500 ([AI Accountant](https://www.aiaccountant.com/blog/gstr-2b-reconciliation-tools-overview-21da6)). KDK, Gen GST and EasyGST were researched only through these comparison blogs, so their features beyond filing dashboards are unknown. All of them are operated by CA staff and English-only, so the micro owner never sees them.

**Vyapar TaxOne** (formerly Suvit, acquired by Vyapar in Nov 2025 for an undisclosed price: [Inc42](https://inc42.com/?p=539884); [Tribune](https://www.tribuneindia.com/news/business/vyapar-acquires-suvit-to-transform-indias-msme-and-tax-professional-ecosystem); [Social Samosa](https://www.socialsamosa.com/industry-updates/suvit-rebrands-vyapar-taxone-10924728); [Entrackr](https://entrackr.com/snippets/vyapar-acquires-accounting-automation-startup-suvit-10817806)) reconciles GSTR-1 against 2A, 2B and IMS with 30+ checks. It also reads invoices with AI, maps ledgers, converts bank statements to ledger entries and syncs with Tally. Its WhatsApp "TaxOne Chat" for CA-to-client document chasing is "Coming Soon". It claims 5,000+ workspaces (VENDOR CLAIM, [TaxOne](https://taxone.vyapar.com/gst-reconciliation-feature); [Tally recon post](https://taxone.vyapar.com/post/gst-reconciliation-in-tally); [2B vs 3B post](https://taxone.vyapar.com/post/gstr-2b-vs-3b-itc-matching)). Reported pricing of ₹8k–25k+ per year conflicts and is UNVERIFIED ([mysa.io](https://www.mysa.io/blogs/gst-reconciliation-software)).

#### AI and WhatsApp-first entrants have made bill capture table stakes

**hisabkitab** (Surat, built by CAs) turns WhatsApp-forwarded bills into entries, answers questions on the books, matches against 2B and costs from ₹2,999 per year. It raised a seed round at a **₹20 cr valuation** around mid-2026 to build AI accounting agents ([hisabkitab](https://hisabkitab.co/); [AI accounting](https://hisabkitab.co/ai-accounting-software); [Indian Startup News](https://indianstartupnews.com/funding/hisabkitab-raises-seed-funding-at-rs-20-crore-valuation-for-ai-expansion-12165274); [TechLens](https://techlensmedia.com/news/hisabkitab-raises-seed-funding-to-build-ai-accounting-agents-for-indian-smes)). **HelloBooks** "Noor" claims direct GSTR-1/3B filing to GSTN ([HelloBooks](https://hellobooks.ai/in)). **Zoffer** extracts WhatsApp bill photos into drafts that post only after the owner approves ([Zoffer](https://zoffer.in/)). **AawazAI** does voice and chat bookkeeping and shows each entry as "Not saved yet" until confirmed ([AawazAI](https://aawazai.com/)). **StartupKhata** claims single-click GSTR-1 via WhatsApp ([StartupKhata](https://startupkhata.com/)). **Hisaab Babu** has a free shopkeeper plan ([Hisaab Babu](https://hisaabbabu.in/about)), and **Assurik**'s Finz AI serves India and the Gulf ([Assurik](https://www.assuriksolutions.com/)). AI Accountant lists vendor communication workflows from ₹500 per month ([guide](https://www.aiaccountant.com/blog/gstr-2b-reconciliation-tools-overview-21da6)). A 2026 marketing blog argues that WhatsApp nudges beat email for IMS ([richautomate](https://richautomate.in/blog/whatsapp-gst-2-ims-invoice-reconciliation-india-2026)), so the idea is circulating among vendors. All of these are VENDOR CLAIMS with unknown traction, apart from hisabkitab's funding. None claims supplier follow-up through to resolution, Tamil or Kannada voice, or a structured evidence hand-off to the CA.

**Government channels** look dormant. GSTN's free accounting software for businesses under ₹1.5 cr was free only until 31 Mar 2021, and no notice after 2022 confirms its status ([GSTN FAQ](https://tutorial.gst.gov.in/userguide/taxpayersdashboard/FAQs_Accountingsoftware.htm); [YourStory](https://yourstory.com/smbstory/msmes-gst-network-accounting-software); [Inc42](https://inc42.com/buzz/gstn-launches-gst-accounting-and-billing-software); [Business Standard](https://www.business-standard.com/article/news-ani/gstn-offers-free-accounting-billing-software-for-msme-119052801397_1.html)). CSCs were made GST Suvidha Providers in 2017, but no current confirmation was found ([Business Standard](https://www.business-standard.com/article/news-cm/cscs-to-function-as-gst-suvidha-providers-117052900598_1.html); [YourStory](https://yourstory.com/2017/05/gst-common-service-centres); [CSC FAQ](https://CSC.GOV.IN/faqs)). The government charges no fee for GST filing, so private services charge only professional fees ([incorpx](https://www.incorpx.io/blog/best-gst-filing-services-india-2026-comparison)).

### 4. Recommended strategy: run ERPNext + India Compliance as the engine

**One option for both phases: ERPNext with the India Compliance app.** It is the only open-source stack with current 2B and IMS logic, a full REST API, GSTIN validation, and a reconciliation taxonomy that matches what CAs already recognise. It is also the only one whose portal API cost can be zero during a prototype.

**Prototype.** Run a Frappe Cloud site with India Compliance, where GST API access is bundled at no extra cost ([Frappe docs](https://docs.frappe.io/erpnext/gst-api-credentials-and-credits)). LedgerGuard's WhatsApp and voice agent creates draft Purchase Invoices through the Frappe REST API from captured bills. It then triggers the 2B/IMS download and Purchase Reconciliation and reads back the categories: Mismatch, Only in 2B, Only in Books. Mismatch cases become supplier-chase cases that live in LedgerGuard. The owner never sees ERPNext. The CA can open it, or receive LedgerGuard's English evidence view. This avoids writing portal integration, 2B parsing or IMS state handling, which India Compliance keeps up to date with portal changes through releases every few weeks ([Releases](https://github.com/resilient-tech/india-compliance/releases)). Offline GSTIN checksum validation with python-stdnum can run before any portal call, which saves credits ([python-stdnum](https://sources.debian.org/src/python-stdnum/2.2-1/stdnum/in_/gstin.py)).

**Production.** Keep India Compliance as the reconciliation and portal engine, with one company per micro-business in a multi-tenant Frappe deployment (Frappe Cloud, or self-hosted with India Compliance Account credits at 1 credit per API call, 1,000 per year minimum). Before committing, get the unpublished per-credit price and the name of the GSP behind the account in writing, because both are open gaps ([India Compliance docs](https://docs.indiacompliance.app/docs/getting-started/india_compliance_account)). Add input connectors in phase 2 so owners and CAs who already use other books can join without migrating: Tally through XML/HTTP or TDL, Zoho Books through REST, and Vyapar, myBillBook and BUSY through Excel purchase-register import. Tally is the second-best choice and the most important connector, because the CA side lives there and the BizAnalyst precedent shows mobile layers on Tally work. It is not the base, because it is Windows desktop software that the owner does not run, and its reconciliation can only be reached through TDL or XML ([Tally integration](https://help.tallysolutions.com/developer-reference/integration-capabilities/methods-technologies/)). A GSP such as Masters India or GSTHero is a fallback if India Compliance credit economics or terms fail.

**Licence posture.** GPL-3.0 obligations are triggered by distributing modified code. LedgerGuard should call ERPNext over its API from separate services and contribute any India Compliance fixes upstream. Interpreting the licence for SaaS use needs legal review; whether network use alone triggers obligations is an inference, not legal advice.

**Why not the others.** Odoo puts portal matching behind Enterprise and has no IMS documentation. Frappe Books is end-of-life or GST-less. GNUKhata and Akaunting lack 2B entirely. The commercial mobile apps have no public API. ClearTax, IRIS and Cygnet are priced and designed for enterprises.

### 5. The agentic layer: six agents that turn detection into closure

All of these sit on top of ERPNext + India Compliance and are described at product level.

**Capture agent: "send a photo, say a sentence."** The owner forwards a bill photo, PDF or e-invoice, or speaks in Tamil, Kannada, Hindi or English: "₹18,400 ka maal Sharma Traders se aaya" ("₹18,400 of stock came in from Sharma Traders"). The agent extracts GSTIN, invoice number, date, taxable value, CGST/SGST/IGST and HSN. It validates the GSTIN checksum and the HSN code, and reads back a confirmation card in the owner's language that saves nothing until the owner approves. Zoffer and AawazAI already use this approve-before-posting pattern. For suppliers who issue e-invoices, it pulls the portal record rather than relying on OCR, following Odoo's "fetch vendor e-invoice" model. OCR alone tops out around 78–89% exact on Indian MSME invoices ([arXiv](https://arxiv.org/html/2507.07029v1)), so voice confirmation is the accuracy safeguard.

**Reconciliation explainer agent.** After each 2B/IMS refresh, it turns India Compliance's categories into a short voice note: "Three of your bills are missing from 2B. That is ₹6,200 of credit at risk this month. Two are from Sharma Traders." It also translates IMS choices into consequences the owner can act on, such as "If you do nothing, this invoice is treated as accepted", and recommends accept, reject or pending. The owner confirms each action before it is taken.

**Supplier chase agent.** This is the core product. It opens **one case per mismatch** and messages the supplier on WhatsApp in the supplier's language, from a LedgerGuard business number on the owner's behalf. Each message names the specific invoice, the amount, and the fix needed: file it, amend the GSTIN, or correct the value in GSTR-1 or IFF. The agent captures replies such as "will file by the 11th" or a screenshot. It sends polite, escalating follow-ups timed to the supplier's GSTR-1 and IFF deadlines, and offers the owner a pre-drafted voice note to send personally when relationship pressure is needed.

**Closure verifier agent.** On the next 2B/IMS refresh it re-checks each open case automatically. A case is closed only when the portal data matches. Otherwise it re-opens or escalates: a reminder to the owner, a suggested IMS "pending" or reject, a debit-note suggestion, or a warning that the credit will be lost. This "verified by portal" closure is the step no reviewed product claims.

**Supplier reliability memory.** It builds a per-supplier history from the owner's own cases: how often they file late, how fast they fix errors, and how much credit has been at risk with them. The owner can use it when deciding whom to buy from next time. It can be enriched later with filing-status lookups, for example via IRIS Peridot-type APIs.

**CA evidence agent.** It produces an English, month-wise evidence pack for each client. The pack contains captured bills, match status, every supplier message with timestamps and replies, closure proof from the portal, and the credit recovered versus the credit still at risk. It can be exported as Excel or PDF or opened in ERPNext, and a CA can review all their clients from one view. This makes the CA an ally, and a distribution channel, rather than someone LedgerGuard is replacing.

### 6. Threats and how to position against them

**hisabkitab is the nearest direct competitor.** It is CA-built, funded at a ₹20 cr valuation, priced from ₹2,999 per year, and already turns WhatsApp bills into entries and matches against 2B ([hisabkitab](https://hisabkitab.co/); [funding](https://indianstartupnews.com/funding/hisabkitab-raises-seed-funding-at-rs-20-crore-valuation-for-ai-expansion-12165274)). Do not compete on capture or matching, which hisabkitab already has. Compete on **what happens after a mismatch is found**, and lead with Tamil and Kannada voice, a market a Surat-based, Gujarati- and Hindi-leaning player is less likely to prioritise (an inference). The headline metric should be "₹ of credit recovered from suppliers", which hisabkitab does not claim to measure, not "bills captured". Expect hisabkitab to add supplier nudges quickly, since its funding is earmarked for "AI accounting agents". The durable advantage is therefore the portal-verified case lifecycle and the supplier reliability memory, not the WhatsApp message itself.

**Vyapar plus TaxOne is the biggest distribution threat.** It claims 1.5 Cr+ owner users ([vyaparapp.in](https://vyaparapp.in/home)), has CA-side reconciliation with IMS and AI invoice reading in TaxOne, and has a WhatsApp chat channel on its roadmap ([TaxOne](https://taxone.vyapar.com/gst-reconciliation-feature)). Its gap is that the core billing app has no 2B reconciliation, and TaxOne Chat is aimed at the CA-to-client chase, not suppliers. Position LedgerGuard as **neutral to whatever billing app the owner uses**: it takes in Vyapar exports today. Tie the product to the supplier relationship, which a billing app is not designed around. Treat a partnership or acquisition by Vyapar as a realistic exit as well as a threat.

**ClearTax is the enterprise threat if it moves down-market.** It already claims fuzzy matching, smart IMS actions, scheduled vendor reminders, bulk vendor email and possibly WhatsApp ([ClearTax](https://cleartax.in/gst); [aidukan.in](https://aidukan.in/gst-software-for-ca-india/)). Its design assumes an AP team, a vendor master, email and the leverage of holding payments. Micro owners have none of these. Position LedgerGuard as **voice-first in the owner's language, persuasive rather than coercive, and priced in the ₹3–4k per year band** that micro owners already pay for myBillBook or Vyapar ([myBillBook](https://mybillbook.in/s/gst-reconciliation-software/)). ClearTax's custom pricing and English, desktop-style workflow are structurally hard to bring down to that level.

Across all three, the claim to defend is the same: **LedgerGuard is the only tool that verifies a mismatch is fixed by checking the portal, in the owner's own language.** If any of them ships the full loop, LedgerGuard's fallback is to become the vernacular voice front end that the CA tools lack.

### Conclusion

The market has split along a line that LedgerGuard can straddle. The products with GST depth (Tally, ClearTax, India Compliance) speak English to accountants, and the products with reach (OkCredit, Vyapar, the WhatsApp bots) speak the owner's language but stop at capture or detection. The work that actually recovers input tax credit, getting a specific supplier to fix a specific invoice and proving it in the next 2B, has no owner. Building on ERPNext + India Compliance means LedgerGuard does not spend its effort on portal plumbing that a GPL project already maintains, and can put it into that missing step. The unknowns to settle early are commercial, not technical: India Compliance's per-credit price and GSP terms, whether suppliers respond to WhatsApp chases from a third-party number, and whether CAs will recommend a product that makes their clients' books visibly cleaner.

### 7. Sources

#### Open source
- India Compliance repo: https://github.com/resilient-tech/india-compliance
- India Compliance releases: https://github.com/resilient-tech/india-compliance/releases
- Frappe docs, India Compliance app: https://docs.frappe.io/erpnext/india-compliance-app
- Frappe docs, purchase reconciliation 2B mismatch: https://docs.frappe.io/erpnext/purchase-reconciliation-gstr-2b-mismatch
- Frappe docs, GST API credentials and credits: https://docs.frappe.io/erpnext/gst-api-credentials-and-credits
- Frappe docs, ERPNext v13 GST reminders: https://docs.frappe.io/erpnext/v13/user/manual/en/regional/india/gst-reminders
- India Compliance Account docs: https://docs.indiacompliance.app/docs/getting-started/india_compliance_account
- India Compliance docs mirror: https://0c1399ae.india-compliance-docs.pages.dev/docs/getting-started/india_compliance_account
- India Compliance FAQ: https://indiacompliance.app/faq
- TechBloat listing: https://www.techbloat.com/software/india-compliance/
- Frappe forum, Is India Compliance not free: https://discuss.frappe.io/t/is-india-compliance-not-free-to-use/110166
- Frappe forum, Introducing India Compliance: https://discuss.frappe.io/t/introducing-india-compliance/86335
- Frappe forum, GSP/ASP charges: https://discuss.frappe.io/t/confusion-regarding-gsp-and-asp-charges/117667
- Frappe forum, API charges on Frappe Cloud: https://discuss.frappe.io/t/are-india-compliance-api-charges-free-for-users-on-frappe-cloud-or-are-there-any-additional-costs/162732
- Frappe forum, credits not reflecting: https://discuss.frappe.io/t/api-credits-purchases-not-reflecting/98136
- Frappe forum, new Frappe Books: https://discuss.frappe.io/t/announcing-a-new-frappe-books/165047
- Frappe forum, Reconciler: https://discuss.frappe.io/t/introducing-reconciler-gstr-2b-vs-pr-matching-tool/74915
- Sovos vendor mail wiki: https://sovos.com/in/wiki/knowledge-base/gstr-2b-send-single-and-bulk-mail-to-vendors/
- GSTZen supplier emails: https://www.gstzen.in/a/sending-emails-to-suppliers-from-gstzen.html
- Odoo 19 India docs: https://www.odoo.com/documentation/19.0/applications/finance/fiscal_localizations/india.html
- Odoo forum, l10n_in_reports_gstr: https://www.odoo.com/hi_IN/forum/help-1/india-localization-module-l10n-in-reports-gstr-missing-from-odoo-16-228591
- Odoo Apps l10n_india_gst_returns 18.0: https://apps.odoo.com/apps/modules/18.0/l10n_india_gst_returns
- Odoo Apps l10n_india_gst_returns 19.0: https://apps.odoo.com/apps/modules/19.0/l10n_india_gst_returns
- Odoo Apps lb_gstr_enhanced: https://apps.odoo.com/apps/modules/18.0/lb_gstr_enhanced
- Odoo documentation PR 14575: https://github.com/odoo/documentation/pull/14575
- Frappe Books (archived): https://github.com/frappe/books
- GNUKhata v8.0 release note: https://gnukhata.org/blog/v8-releasenote/
- GNUKhata v8.0a: https://gnukhata.org/blog/announcing-gnukhata-v8.0a
- GNUKhata about: https://gnukhata.org/about
- GNUKhata SourceForge: https://sourceforge.net/app/gnukhata/
- GNUKhata home: https://gnukhata.org
- Akaunting GST (Australia): https://akaunting.com/apps/gst-au
- Akaunting forum India GST: https://akaunting.com/forum/discussion/general/gst-and-hsn-as-per-india-requirements
- Free GST Billing Software: https://github.com/IamRamgarhia/Free-GST-Billing-Software
- python-stdnum gstin.py: https://sources.debian.org/src/python-stdnum/2.2-1/stdnum/in_/gstin.py
- gstin-utils: https://www.pkgstats.com/pkg:gstin-utils
- gstin-tools: https://www.pkgstats.com/pkg:gstin-tools
- @ashwinbande/validators: https://npmjs.org/package/@ashwinbande/validators
- sgf-gstin-validator: https://npmjs.com/package/sgf-gstin-validator
- PyPI gstin-validator: https://pypi.org/project/gstin-validator/
- Devil7 GSTIN-Validator: https://github.com/Devil7-Softwares/GSTIN-Validator
- GSTIN checksum gist: https://gist.github.com/karthikeyan5/f7b28e66ac9617603622491950bda77a
- hsn-code-package README: https://cdn.jsdelivr.net/npm/hsn-code-package@2.3.1/README.md
- arXiv 2507.07029 (Indian invoice OCR): https://arxiv.org/html/2507.07029v1
- Hugging Face forum, Indic invoice datasets: https://discuss.huggingface.co/t/seeking-indic-document-dataset-india-invoices-receipts-utility-bills-payment-advices-packing-lists-commercial-invoices-credit-notes/177055
- Indian GST chatbot (ecosyste.ms): https://awesome.ecosyste.ms/projects/github.com%2Fam-ankitgit%2Findian-gst-chatbot-with-invoice-analysis
- purchase-ocr docs: https://www.mintlify.com/bnishit/purchase-ocr/introduction
- Apify GST Invoice Parser: https://apify.com/rowforge/gst-invoice-parser
- Masters India OCR API: https://docs.mastersindia.co/masters-india-apis/invoice-ocr-api/ocr-tax-invoice-api
- vkWeb/gstr-reconciliation: https://github.com/vkWeb/gstr-reconciliation
- r2st/GSTBot: https://github.com/r2st/GSTBot
- GSTBot DEV post: https://dev.to/sumaninster/gst-reconciliation-software-gstbot-1m1e
- ICAI AI use case 152: https://ai.icai.org/usecases_details.php?id=152
- DEV 2A reconciliation guide: https://dev.to/robinsinghvi/how-to-automate-gstr-2a-reconciliation-with-python-a-practical-guide-for-indian-accountants-mpo

#### Commercial billing apps
- Tally help, GSTR-2B reconciliation: https://help.tallysolutions.com/gstr-2b-reconciliation/
- Tally GST & compliance features: https://tallysolutions.com/features/taxation/
- Tally help, manage IMS inward supplies: https://help.tallysolutions.com/tally/manage-ims-inward-supplies/
- Tally help, IMS inward in TallyPrime: https://help.tallysolutions.com/invoice-management-system-inward-in-tallyprime/
- Tally article, IMS reconciliation & HSN validation (403; snippet only): https://tallysolutions.com/smart-moves/expert-insights/ims-reconciliation-hsn-validation-gst-compliance/
- Tally help, preferred language: https://help.tallysolutions.com/tally-prime/welcome-to-tally-prime/use-tallyprime-in-your-preferred-language/
- Tally Kannada release notes R4: https://help.tallysolutions.com/tally-prime/release-4-0-other-languages/kannada-release-notes-tallyprime-release-4/
- Tally.ERP 9 multilingual: https://help.tallysolutions.com/article/te9rel49/07_MULTI-LINGUAL_FEATURES/Multilingual_Capabilities_in_TallyERP.htm
- Tally integration methods (developer reference): https://help.tallysolutions.com/developer-reference/integration-capabilities/methods-technologies/
- Tally integration methods: https://help.tallysolutions.com/integration-methods-and-technologies/
- TallyPrime as server: https://help.tallysolutions.com/tallyprime-as-server/
- Tally JSON export/import: https://help.tallysolutions.com/json-based-export-import/
- Tally getting started with integrations: https://help.tallysolutions.com/getting-started-with-tally-integrations/
- tallysupport.in price list 2026: https://tallysupport.in/guides/tallyprime-price-list-2026.php
- incorpx TallyPrime price 2026: https://www.incorpx.io/blog/tallyprime-price-2026-silver-gold-tss
- markitsolutions pricing: https://www.markitsolutions.in/pricing/
- Zoho Books 2B reconcile: https://www.zoho.com/in/books/help/gst/gstr2b-reconcile.html
- Zoho Books IMS: https://www.zoho.com/in/books/accounting-software-features/invoice-management-system/
- Zoho Books pricing: https://www.zoho.com/in/books/pricing/
- Zoho Books GST filing: https://www.zoho.com/in/books/filing-your-gst-return/
- myBillBook GST reconciliation/pricing: https://mybillbook.in/s/gst-reconciliation-software/
- BUSY GSTR reconciliation: https://busy.in/accounting-software/gstr-reconciliation/
- BUSY pricing: https://busy.in/pricing.md
- BUSY GST accounting: https://busy.in/accounting-software/gst-accounting/
- BUSY vs Marg: https://busy.in/busy-vs-marg.md
- Marg accounting software: https://margcompusoft.com/accounting_software.html
- echai Marg pricing: https://echai.ventures/startingup/r/marg-erp-pricing--t5-su-tools-money-r013
- Vyapar TaxOne, reconciliation in Tally: https://taxone.vyapar.com/post/gst-reconciliation-in-tally
- Vyapar TaxOne, 2B vs 3B: https://taxone.vyapar.com/post/gstr-2b-vs-3b-itc-matching
- Swipe blog: https://getswipe.in/blog/collections/best-automated-gst-calculation-softwares
- OkCredit Khatabook alternative: https://okcredit.in/khatabook-alternative
- OkCredit llms.txt: https://okcredit.in/llms.txt
- AppGoblin OkCredit: https://appgoblin.info/apps/in.okcredit.merchant
- Capterra Vyapar pricing: https://www.capterra.com/p/180579/Vyapar/pricing/
- Taxaj retailer comparison 2026: https://www.taxaj.com/learn/best-gst-billing-software-indian-retailers-2026/
- Vyapar home: https://vyaparapp.in/home
- Vyapar lp: https://vyaparapp.in/lp
- xpay.sh Vyapar pricing: https://www.xpay.sh/saas-pricing/vyapar/
- Vyapar pricing (not fetchable): https://vyaparapp.in/pricing
- Vyapar App Store: https://apps.apple.com/us/app/vyapar-billing-accounting/id6478382307
- SoftwareAdvice Swipe: https://www.softwareadvice.com/accounting/swipe-profile
- Shopify app Swipe: https://apps.shopify.com/swipe-1
- GetApp Swipe: https://www.getapp.com/finance-accounting-software/a/swipe/
- Microsoft Store Swipe: https://apps.microsoft.com/store/detail/swipe-billing-app/XPDF94GCVBDHSZ
- businessoutreach Khatabook: https://www.businessoutreach.in/?p=132071
- Capterra Khatabook: https://www.capterra.com/p/197475/KhataBook/
- GetApp myBillBook: https://www.getapp.sg/software/2056738/mybillbook
- SoftwareSuggest myBillBook: https://www.softwaresuggest.com/mybillbook
- Techjockey Khatabook: https://www.techjockey.com/detail/khatabook
- AiAccountant Tally vs Vyapar: https://www.aiaccountant.com/blog/tally-vs-vyapar-gst-compliance
- GetApp Vyapar: https://www.getapp.com/finance-accounting-software/a/vyapar/
- Capterra Vyapar reviews: https://www.capterra.com/p/180579/Vyapar/reviews/
- G2 Vyapar review: https://www.g2.com/survey_responses/vyapar-review-5159453
- Capterra Vyapar vs myBillBook: https://www.capterra.com/compare/180579-202732/Vyapar-vs-FloBooks

#### Compliance platforms and AI entrants
- ClearTax GST: https://cleartax.in/gst
- ClearTax Max ITC: https://cleartax.in/s/max-itc?utm_ref=content_pages_navbar
- ClearTax AI ITC matching: https://cleartax.in/s/ai-itc-matching
- ClearTax vendor compliance risk: https://cleartax.in/s/vendor-compliance-risk
- ClearTax docs 2B vs PR recon: https://docs.cleartax.in/product-help-and-support/clear-finance-cloud/gst-compliance/gstr-2b-vs-pr-recon
- aidukan.in GST software for CAs (Apr 2026): https://aidukan.in/gst-software-for-ca-india/
- IRIS KB vendor management on Sapphire: https://irisgst.com/kb/vendor-management-feature-enabled-on-iris-sapphire/
- IRIS bulk mail to vendors: https://irisgst.com/?p=19127
- IRIS KB vendor management: https://irisgst.com/kb/vendor-management/
- IRIS GST: https://irisgst.com/?p=8
- IRIS Peridot: https://irisgst.com/?p=17773
- AI Accountant 2B tools buyer's guide (Dec 2026): https://www.aiaccountant.com/blog/gstr-2b-reconciliation-tools-overview-21da6
- GSTHero: https://gsthero.com/
- GSTHero GSP: https://gsthero.com/?p=63803
- GSTHero Shopify app: https://apps.shopify.com/gst-advanced-pro
- Cygnet GST compliance: https://www.cygnet.one/products/cygnet-tax/gst-compliance
- Cygnet IMS blog: https://www.cygnet.one/blog/from-gstr-2b-to-gstr-3b-how-an-invoice-management-system-simplifies-gst-filing/
- Masters India blog: https://www.mastersindia.co/blog/best-gst-compliance-software-for-enterprises/
- Inc42 Vyapar acquires Suvit: https://inc42.com/?p=539884
- Tribune Vyapar acquires Suvit: https://www.tribuneindia.com/news/business/vyapar-acquires-suvit-to-transform-indias-msme-and-tax-professional-ecosystem
- Social Samosa Suvit rebrand: https://www.socialsamosa.com/industry-updates/suvit-rebrands-vyapar-taxone-10924728
- Entrackr Vyapar acquires Suvit: https://entrackr.com/snippets/vyapar-acquires-accounting-automation-startup-suvit-10817806
- Vyapar TaxOne GST reconciliation: https://taxone.vyapar.com/gst-reconciliation-feature
- hisabkitab: https://hisabkitab.co/
- hisabkitab AI accounting: https://hisabkitab.co/ai-accounting-software
- Indian Startup News hisabkitab seed: https://indianstartupnews.com/funding/hisabkitab-raises-seed-funding-at-rs-20-crore-valuation-for-ai-expansion-12165274
- TechLens hisabkitab seed: https://techlensmedia.com/news/hisabkitab-raises-seed-funding-to-build-ai-accounting-agents-for-indian-smes
- richautomate WhatsApp IMS blog: https://richautomate.in/blog/whatsapp-gst-2-ims-invoice-reconciliation-india-2026
- mysa.io GST reconciliation software: https://www.mysa.io/blogs/gst-reconciliation-software
- Zoffer: https://zoffer.in/
- HelloBooks India: https://hellobooks.ai/in
- AawazAI: https://aawazai.com/
- StartupKhata: https://startupkhata.com/
- Hisaab Babu: https://hisaabbabu.in/about
- Assurik: https://www.assuriksolutions.com/
- Vyapar blog (AI data entry): https://vyaparapp.in/blog/?p=2713
- GoodFirms myBillBook: https://www.goodfirms.co/software/mybillbook
- Kirana comparison blog: https://thekedarai.pages.dev/articles/digital-billing-for-kirana-khatabook-vyapar-okcredit/
- AI Accountant voice entry (Jun 2026): https://www.aiaccountant.com/blog/voice-based-accounting-entry-india
- GSTN accounting software FAQ: https://tutorial.gst.gov.in/userguide/taxpayersdashboard/FAQs_Accountingsoftware.htm
- YourStory GSTN software 2019: https://yourstory.com/smbstory/msmes-gst-network-accounting-software
- Inc42 GSTN software 2019: https://inc42.com/buzz/gstn-launches-gst-accounting-and-billing-software
- Business Standard GSTN software 2019: https://www.business-standard.com/article/news-ani/gstn-offers-free-accounting-billing-software-for-msme-119052801397_1.html
- Business Standard CSCs as GSPs 2017: https://www.business-standard.com/article/news-cm/cscs-to-function-as-gst-suvidha-providers-117052900598_1.html
- YourStory CSCs GST 2017: https://yourstory.com/2017/05/gst-common-service-centres
- CSC FAQ: https://CSC.GOV.IN/faqs
- incorpx GST filing services 2026: https://www.incorpx.io/blog/best-gst-filing-services-india-2026-comparison
