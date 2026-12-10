# R1 — Problem 3.1, how judges will read it, and who we are building for

LedgerGuard AI · Tech4Bharat 2026 · research workstream R1 · written Wed 9 Dec 2026 · **revised 9 Dec after your R1 decisions**

> **Decisions recorded (from you, 9 Dec):**
> 1. **Breadth:** the product serves **regular-scheme MSMEs broadly** (traders, small manufacturers, service providers). The hero is only the demo story. A coverage map by MSME type goes in R8.
> 2. **Hero:** **Ramesh**, regular scheme, monthly filer, general store + hardware supply in **Hosur, Tamil Nadu**. The munim operates the tool, the CA signs off, and the supplier only receives our messages.
> 3. **Setting and languages (revised 9 Dec, second decision):** Hosur, Tamil Nadu. **Primary, polished languages: Tamil, Kannada, Hindi and English** (the hackathon is in Bengaluru). **Other Indian languages are best-effort:** machine-translated messages are labelled as such, and voice works where the speech service supports the language. **Each person has their own language:** owner Ramesh in Tamil, a supplier receiving our message in e.g. Kannada, the CA in English. (This supersedes the earlier 'Hindi is roadmap'.)
> 4. Cross-border (imports, imported services, exports) goes into R3 and R5.
> 5. You will run user calls on 10 Dec. Script: `01a-call-script.md`.
> 6. 57th GST Council: checked against PIB (see §0).
> 7. Owner gets a warm khata-style view; the Exception Passport becomes the accountant's evidence view.

**Labels used throughout.** **FACT** = sourced (link or input file given). **ASSUMED** = what we believe about users, not yet tested. **PROPOSAL** = my recommendation. **UNVERIFIED** = a factual claim I could not source.

**Note on ITC.** Nothing in this file concludes that any specific business is or is not eligible for input tax credit (ITC). Phrases like "credit at risk" mean "a record that needs checking before credit is claimed".

---

## 0. Inputs digest (what the folder already says)

| Input | What it contributes | What it does NOT settle |
|---|---|---|
| `Tech4Bharat-2026-Problem-Statements.pdf` §3.1 + "What we expect you to build" + "Conditions" + "Evaluation" | The problem, cost figures, boundaries, field questions, the agentic bar, voice-first/vernacular condition, judging dimensions | Final weightages ("published with the registration details") |
| `Idea Submission Round - Cleared.pdf` | What we promised in Round 1: WhatsApp-first intake, extraction → rules → GSTR-2B reconciliation → **Compliance Exception Passport** → resolution loop, "prepares and flags but never files", Hindi/Kannada owner summary, accountant as first customer, ₹499/client/month pilot hypothesis | Owner-side experience; voice; anything beyond purchase-side reconciliation |
| `LedgerGuard_AI_Revised_Pitch.pdf` | Positioning: **"The gap is not detection. It is closure."** Case LG-0017 (₹18,000 invoice vs ₹16,000 supplier record) | — |
| `13-scenarios-and-requirements-addendum.md` | 32 scenarios (NS-01…NS-32) and requirements RQ-01…RQ-23, tiered T1/T2/T3 | Which persona is primary; the owner's experience |
| `14-regulatory-agility-and-decision-contract.md` | Rule packs (regulation as dated data), watcher loop, autonomy levels L0–L3, Decision Card, honest data-source matrix | — (architecture detail is out of scope for this research by your hard rules; I only use its *product* consequences) |
| `notification-9-2025-ct-rate*.pdf` (English + bilingual gazette, G.S.R. 641(E)) | **FACT:** Notification 9/2025-Central Tax (Rate), dated 17 Sep 2025, supersedes 01/2017-CT(Rate), in force **22 Sep 2025**. CGST rates of 2.5% (Sch I), 9% (Sch II), 20% (Sch III), 1.5% (Sch IV), 0.125% (Sch V), 0.75% (Sch VI), 14% (Sch VII). With the matching SGST share this gives the familiar **5% / 18% / 40%** structure (plus 3% and special rates for precious metals/stones). Kirana staples such as ghee, toilet soap, toothpaste, hair oil/shampoo, biscuits and namkeen sit in Schedule I (2.5% CGST). | Compensation cess (separate notifications); services rates |

**FACT (new, and important for us):** the **57th GST Council meeting was held on 8 Oct 2026**. The official PIB press release is "Recommendations of the 57th Meeting of the GST Council" ([PIB PRID 2320934](https://www.pib.gov.in/PressReleasePage.aspx?PRID=2320934&lang=1&reg=3)). Our fetch of that page returned HTTP 403. Its title, date and headline items (arrest power withdrawn, prosecution threshold ₹1 cr → ₹5 cr, system-based refunds from the April 2027 return period) were confirmed through the search index and match secondary coverage. **Status: confirmed by PIB (two PIB documents), not by news alone.** The detail below I read in full from PIB's own backgrounder. On **9 Oct 2026** PIB published "Next-Gen GST Process Reforms", describing the 57th Council recommendations. Among them: an alternate mechanism to correct liability/ITC in GSTR-3B so it aligns with GSTR-1/1A/IFF and GSTR-2B, "proposed to apply from the April 2027 return period"; a **late-fee waiver** for taxpayers up to ₹5 crore turnover if the delayed return is filed by the end of the month it was due; easing blocked credit on, among others, "goods destroyed or written off after their shelf life expires"; a concept note for an optional **Annual Return Quarterly Payment (ARQP)** scheme for B2C-only taxpayers up to ₹5 crore. These are *recommendations*; whether and when each is notified is **UNVERIFIED**. ([PIB backgrounder PDF, 9 Oct 2026](https://static.pib.gov.in/WriteReadData/specificdocs/documents/2026/oct/doc_10142_20261009_21430401.pdf))
→ This is a live demonstration of "rules that keep changing" (the hardest thing 3.1 names). The product must be able to say "this is recommended, not yet law" in plain words.

**FACT (rule change already in force):** Notification No. 05/2026-Central Tax (26 Oct 2026, mostly from 1 Nov 2026) amended the CGST Rules, including rule 36 (input service distributor wording), registration, refunds and cancellation. CBIC's rule-36 page footnotes it. Corrigenda dated 19 and 25 Nov 2026 exist. ([CBIC rule 36](https://taxinformation.cbic.gov.in/content/html/tax_repository/gst/rules/cgst_rules/active/chapter5/rule36_v1.00.html); [notification PDF on GSTN e-invoice site](https://tutorial.gst.gov.in/einvoice/files/Notification_No._05_2026.pdf)). Its effect on micro traders is mostly indirect. It goes in R3/R6 as a rule-pack example.

---

## 1. What problem 3.1 actually requires

Source for every row: `Tech4Bharat-2026-Problem-Statements.pdf`, §3.1 and pp. 2–3 (**FACT**).

| 3.1 says | Exact signal | What it means for the product (PROPOSAL) |
|---|---|---|
| Cost | "GST filing through accountants costs 1,500-3,000 per filing and 8-12% of annual profits" | Our money story must be in rupees, per month, for the owner, not "hours saved" alone |
| Time | "Owners spend 15-20 hours a month on paperwork, TDS and e-way bills" | The owner's minutes per month are the headline metric. TDS and e-way bills are named, so we must at least *address* them (see R5) |
| Physical risk | "consignments are held for missed documents" | A dispatch check is explicitly in the brief. Our addendum demoted it to T3. Revisit in R3/R8 |
| Who | "traders, small manufacturers, transporters and service businesses just above the GST threshold … the owner either keeps the books himself or pays a part-time accountant" | Two buyers: the owner *and* the part-time accountant. "Just above the threshold" means small, new to GST, thin margins |
| Today | "Bills pile up in a bag or a WhatsApp chat … e-way bills get generated at the last minute … notices often arrive before anyone has noticed a problem" | Capture from WhatsApp/bag; act *before* the notice; proactive timing |
| Costs beyond fees | "late fees and interest, lose input credit when suppliers file badly, … consignments sit at checkpoints" | Four measurable losses: **late fee, interest, lost credit, held goods** |
| Others in the picture | accountants, **suppliers whose filings affect input credit**, transporters, GST department/portal | The supplier is a first-class actor. Our "closure" thesis fits exactly here |
| Hard part | "Answers have to stay correct under rules that keep changing, and there is a strict line between preparing a return and filing it" | Two judge tests: (a) show a rule change handled; (b) show we prepare, a human files |
| Boundary | "Filing stays with the owner or a professional, and is simulated during the hackathon" | Never file. Label simulations |
| Field questions | Six questions (which task takes most hours; how bills reach the accountant; consignments held; how they hear of rule changes; supplier mismatch; how much the owner understands of the return) | Question 6, **"How much does the owner understand of the return filed in his name?"**, is the opening for "explain" moments. We should show the owner *understanding* his month |
| Following the money | "Ask an accountant how many more clients he could carry if half the sorting arrived done." | The organisers already believe in the accountant-as-channel model. Our pricing is aligned |

**Cross-cutting conditions (FACT, p. 3):** "voice-first and vernacular"; "limited literacy"; "entry-level Android phones"; "connectivity comes and goes"; "an assisted path through a JanAI Café wherever documents, authentication or physical presence are needed"; "Consent is explicit, data collection stays limited"; "mock integrations are clearly labelled". **Agentic bar:** "plans, acts in external systems, keeps memory of the case, recovers when something fails and seeks human approval before any action involving money, legal commitment or personal data … well beyond answering questions."

## 2. How judges will read it (PROPOSAL, reasoning from the FACTs above)

Judging has two halves (FACT, p. 3): **technical** (architecture, quality of AI, working prototype, innovation) and **entrepreneurial** (problem relevance, market, business model, scalability, job creation). Weightages are not yet published (FACT). From the wording, I expect judges to check:

1. **Does it act, not answer?** A chatbot that explains GST fails the stated bar. The loop of detect → chase the supplier → re-check → close is exactly what "acts for its user" means. **Our closure thesis is our best asset.**
2. **Is it voice-first and vernacular in the demo, not only in the roadmap?** Round 1 put voice in Phase 2. The conditions make it a requirement. **Gap to close.**
3. **Is the human-approval line visible?** Money, legal commitment and personal data need visible approval. Approval moments should be designed as features, not hidden.
4. **Does it survive a rule change?** "Rules that keep changing" is named as *the* hard part. The Notification 9/2025 rate change and the 57th Council recommendations give us a real, current example to demo.
5. **Who pays, and does it create jobs?** The accountant/munim channel and the JanAI Café assisted path both make a credible job story.
6. **Is it honest?** Labelled mocks, synthetic data, no filing, and no ITC verdicts. Our pitch already does this well. Keep it.

**Risk in our current framing (PROPOSAL):** the Round 1 story is accountant-centric ("Compliance Exception Passport", "accountant sign-off"). 3.1 is written about the **owner's** lost hours and profit. Judges will want to see the owner's month get lighter. The passport should stay as the accountant's evidence view, while the owner sees something warmer (a khata page; see R9).

---

## 3. Regulatory facts the personas depend on

| Fact | Detail | Source |
|---|---|---|
| Registration threshold | ₹40 lakh for suppliers of goods (₹20 lakh in listed states); ₹20 lakh for services (₹10 lakh in some NE states) | [PIB, MSME GST Council decisions, 2019](https://www.pib.gov.in/Pressreleaseshare.aspx?PRID=1567975&reg=48&lang=2); [CBIC "GST – Concept & Status"](https://cbic-gst.gov.in/pdf/01042019_GST-Concept-Status.pdf). Current-year confirmation **UNVERIFIED** (sources are 2019) |
| Composition scheme | Goods suppliers up to ₹1.5 crore (₹75 lakh in special category states). Pay a fixed % of turnover quarterly in **CMP-08** and file an annual **GSTR-4**. Composition dealers cannot collect tax on bills or take ITC | [CBIC press release on composition](https://cbic-gst.gov.in/pdf/press-release/Changes-recommended-Composition-Scheme.pdf); [GSTN welcome kit](https://tutorial.gst.gov.in/downloads/news/welcome_kit_for_new_taxpyers.pdf). The "cannot take ITC / bill of supply" detail is widely known but the snippet I found didn't state it: **to be cited in R2** |
| How common composition is | ~17.74 lakh composition taxpayers out of ~1.32 crore total (~13%) as of 31 Mar 2019; no current figure found | [CBIC Concept & Status, 1 Apr 2019](https://cbic-gst.gov.in/pdf/01042019_GST-Concept-Status.pdf). 2026 share **UNVERIFIED** |
| QRMP | Aggregate turnover up to ₹5 crore may file GSTR-1 and GSTR-3B **quarterly** and pay tax **monthly** (PMT-06). Optional IFF for B2B invoices in months 1–2, due the **13th**. Chosen per GSTIN | [GSTN QRMP FAQ](https://tutorial.gst.gov.in/downloads/news/faq_on_qrmp_iff.pdf); [QRMP advisory](https://tutorial.gst.gov.in/offlineutilities/returns/QRMP_Advisory.pdf) |
| IMS → GSTR-2B | Records with "No Action" are **deemed accepted** when draft GSTR-2B is generated on the **14th** of the following month. "Pending" keeps a record out of 2B/3B. Actions can change until 3B is filed. Credit notes cannot be kept pending | [GSTN revised IMS advisory](https://tutorial.gst.gov.in/downloads/news/revised_advisory_on_ims.pdf); [IMS FAQs](https://tutorial.gst.gov.in/downloads/news/final_faqs_on_ims_22_09_2024.pdf) |
| 3B due dates | Monthly GSTR-3B for Nov 2026 due **20 Dec 2026**; quarterly (Oct–Dec 2026) due **22 or 24 Jan 2027** by state | [gst.gov.in home page](https://www.gst.gov.in/), as of 9 Dec 2026 |
| Late fee | Per day of delay, computed separately under CGST and SGST. ₹25/day (₹10/day nil) is from an older user guide | [GSTN 3B user guide](https://tutorial.gst.gov.in/userguide/returns/Create_and_Submit_GSTR3B.htm). Current amounts and caps **UNVERIFIED**, to settle in R2 |
| Scale | ~1.70 crore registered taxpayers, Sept 2026 | [PIB, 9 Oct 2026](https://static.pib.gov.in/WriteReadData/specificdocs/documents/2026/oct/doc_10142_20261009_21430401.pdf) |
| Proprietorships | Round 1 stated 76.9% of the active base | Our Round 1 submission cited [PIB PRID 2279318](https://www.pib.gov.in/PressReleasePage.aspx?PRID=2279318&reg=48&lang=2). I could not re-open the page today, so it is **UNVERIFIED** this session; re-check before reuse |

**Product consequence (PROPOSAL):** a micro business falls into one of three GST shapes, and each needs a very different product:

| Shape | ITC matters? | Monthly rhythm | Fit for LedgerGuard's reconciliation core |
|---|---|---|---|
| **Composition** (small kirana, many sub-₹1.5 cr retailers) | No ITC | Quarterly CMP-08, annual GSTR-4 | **Weak.** Value is only bookkeeping, bill capture and threshold watch |
| **Regular + QRMP** (most ₹40 lakh–₹5 crore traders) | Yes | Monthly payment, quarterly returns, IFF optional | **Strong** |
| **Regular, monthly filer** (B2B-heavy, buyers want credit fast; or above ₹5 cr) | Yes | GSTR-1 by the 11th, 2B on the 14th, 3B by the 20th | **Strongest.** Month-end pressure is real |

→ **Biggest early finding:** "kirana owner" is the most relatable persona, but if a given kirana is on composition, our ITC reconciliation does nothing for it. **Decision (you, 9 Dec):** the product targets **regular-scheme MSMEs broadly**: traders, small manufacturers and service providers. The hero is one demo story. Composition dealers, e-commerce sellers, importers and exporters get an explicit in / roadmap / out call in the **R8 coverage map**. **Business-type profiles** decide which checks and nudges apply (e.g. no ITC checks for composition; quarterly timing for QRMP; customs records for importers). ASSUMED share of kiranas on composition: high. Test A1 in the calls.

---

## 4. Personas

All persona details are **ASSUMED** (composite, not from interviews) unless a cell cites a source. **Setting (decided): Hosur, Krishnagiri district, Tamil Nadu (GSTIN state code 33)**. It is a border industrial town 40 km from Bengaluru, so Karnataka (state code 29) suppliers are next door and inter-state IGST purchases are everyday. Hosur is bilingual. Ramesh's language is **Tamil**, with Kannada as his second. The product's polished set is **Tamil, Kannada, Hindi, English** (decided); each person gets their own language. Code-mixed Tamil-English ("Tanglish") is normal in trade (ASSUMED; R9 to source). The "bad Tuesday" for everyone is **Tuesday 15 Dec 2026**. The draft GSTR-2B for November was generated on Mon 14 Dec (FACT, IMS advisory). The November monthly GSTR-3B is due on the 20th (FACT, gst.gov.in), which falls on a Sunday; I assume no automatic extension (UNVERIFIED).

### P1 — Ramesh, general store + hardware supply (**primary, decided**)

| | |
|---|---|
| Business | "Sri Murugan Stores & Hardwares", Hosur. Two counters under one GSTIN: **(a) retail groceries and toiletries** (groceries; hair oil, shampoo, toothpaste, tooth powder, soap: mostly B2C cash/UPI); **(b) hardware supply**: cement, fasteners, hand tools, paint, pipes and tiles to local workshops, contractors and hotels (mostly B2B, on credit). ~₹1 crore/yr (ASSUMED). **Regular scheme, monthly filer.** Contractors and hotels want tax invoices and their credit every month; he sometimes sells to Bengaluru contractors (inter-state) |
| Demo rate pack (**decided**: your sourced pack; worked example and demo bills use only these) | **18%**: 2523 cement, 7318 fasteners, 8205 hand tools, 3209 paint, 3917 plastic pipes, 6907 tiles. **5%**: 3305 hair oil and shampoo, 3306 toothpaste, 3306 10 10 tooth powder, 3401 toilet soap bars. **Scope notes** (FACT, Notification 9/2025 Sch I vs II): other hair preparations, other oral-hygiene preparations, and industrial or liquid/cream skin-wash soaps under the same headings are **18%**. Groceries stay in the story only. Full table: R2 §9.0 |
| People | Ramesh (47, Tamil first, good spoken Kannada, reads Tamil slowly, numbers in English digits; lives on WhatsApp voice notes), son Karthik (21, college, helps on weekends and with the billing app), two counter staff. Part-time munim **Lakshmi** (P3) comes on the 8th and the 17th |
| Bills | ~150 purchase bills/month from ~30 suppliers: FMCG and oil distributors in Hosur; cement dealer in Krishnagiri; paint, tiles and pipes partly from **Bengaluru distributors (IGST)**. ~70% paper, the rest PDF on WhatsApp. ~60 B2B sale bills/month |
| Money at stake / month | Tax on purchases ~₹70–80k/month (see R2 worked example). Munim + CA ≈ ₹2,500/month, matching the 3.1 range |
| What he wants | "Evvalavu kattanum, ellam correct-a nu sollunga" ("Tell me how much to pay and that everything's correct"). To never sit with the munim at night. To not lose credit because a distributor was careless |
| What he fears | A notice. Paying tax twice. Looking foolish in front of the CA. A contractor walking away over a wrong bill |
| Voice | Already sends voice notes to distributors ("Anna, 50 bag cement nalaikku anuppunga": "Anna, send 50 bags of cement tomorrow"). Won't type GST numbers |

**Bad Tuesday (15 Dec).** At 8:40 Lakshmi WhatsApps: "Sir, 2B vandhuruchu. 9 bills illa, GST around ₹11,300. 20th file pannanum." (2B has come; 9 bills are missing; must file by the 20th.) Ramesh doesn't know which 9. She sends a photo of a handwritten list. Four are from a Bengaluru paint-and-tiles distributor. Ramesh calls them; the salesman says "we filed, sir", and the accounts lady is on leave till Friday. Two bills on the list he can't find; they were in the plastic bag Karthik tidied. At 11:30 a hotel's manager calls: their CA says Ramesh's November invoice for tiles, ₹46,000, shows a different amount in *their* 2B. Karthik had typed ₹64,000 into the billing app. Ramesh doesn't know how to fix a sent invoice. He closes the shop at 9 pm, sits with Lakshmi on the 17th for two hours, and they file on the 20th leaving the 9 bills out: "we'll take it next month." He doesn't know whether next month is allowed (R2 answers this). He pays ₹11,300 more cash tax than he thinks he should, from money meant for Pongal stock.
*Feelings:* confusion → dependence → embarrassment (the hotel's call) → resignation. **No one owns the 9 bills after the 20th.**

### P2 — Sunil, multi-outlet trader

| | |
|---|---|
| Business | Electrical and hardware: 2 outlets in Bengaluru (Karnataka) and 1 in Hosur (Tamil Nadu); a competitor and occasional supplier of Ramesh. ~₹4.2 crore/yr. Two GSTINs (one per state: FACT to confirm in R4). Monthly filer. Sells B2B to electricians and contractors |
| People | Sunil (36, Hindi/Marwari at home, Kannada and Tamil for trade, English on screens), branch managers at each outlet, in-house accountant Imran. External CA files |
| Bills | ~400 purchase bills/month; Tally at head office; branches send bills as photos in a WhatsApp group "SA Electricals Accounts" |
| Pains | Can't see Hosur's position until Imran consolidates. Stock transfers to Hosur need an invoice and an e-way bill (R4). Branch staff forget |
| What he wants | One view across outlets, by state. Credit he can count on. A heads-up before goods get held |

**Bad Tuesday.** A tempo carrying ₹1.4 lakh of cable from Bengaluru to Hosur is stopped at the Attibele border because the transfer has no e-way bill. The branch manager thought the transfer was "our own goods". Sunil spends the morning on the phone and the evening hearing about the penalty from the CA. (Penalty and detention rules to be cited in R3/R4. The 57th Council recommended narrowing interception for documented consignments: FACT, PIB 9 Oct 2026. That does not cover goods without an e-way bill: FACT, same source, "Missing documents exception".) In the afternoon Imran reports that the Karnataka 2B has 31 supplier records he can't place. Some may belong to the Hosur GSTIN (a supplier used the wrong GSTIN). Sunil asks "how much are we losing?" Nobody can answer before the 20th.
*Feelings:* exposed (goods stuck, staff blamed) → blind (no cross-state view) → angry at "paperwork that costs real money".

### P3 — Lakshmi, munim / bookkeeper

| | |
|---|---|
| Work | Part-time bookkeeper in Hosur for 15 shops (including P1), working under a CA (P4). Speaks Tamil and Kannada, reads English. Uses Tamil with owners and English with the CA (ASSUMED). Visits each shop twice a month on a scooter. Enters bills into Tally. Gets ₹800–1,500/shop/month (ASSUMED) |
| Tools | Tally, a phone full of WhatsApp chats (one per shop), a ledger notebook, the GST portal via the CA's login practice (ASSUMED; credential sharing is common and risky, to be tested) |
| Pains | Bills arrive late, unreadable and duplicated. Owners forward the same bill twice. She spends her time *finding* bills, not checking them. When 2B doesn't match, she has no authority to call suppliers. "I tell the owner; the owner forgets." |
| What she wants | Bills that arrive already sorted and readable. A list of "what's missing, from whom". To look competent to the CA |

**Bad Tuesday.** Fifteen shops, one 2B day. She has a 14th–20th window to reconcile all of them. On Tuesday she does 4. Ramesh's list takes 90 minutes because 2 bills are missing and 3 are duplicates under different photos. A pharmacy owner sends 60 bill photos at 10 pm, six of them blurry. She guesses at a "7" that might be a "1". She knows she'll leave unmatched bills out for every shop, and she knows the CA will ask why.
*Feelings:* overloaded, undervalued, anxious about being blamed for errors she can't control.
**Why she matters:** she is the person who would actually *operate* LedgerGuard for most micro-shops. She is also the job-creation story: one munim could serve 30 shops instead of 15.

### P4 — CA Prakash, practice with ~60 GST clients

| | |
|---|---|
| Practice | CA in Hosur (works in English; Tamil with clients) with 2 article assistants and 3 field munims (one is P3). ~60 GST clients (mostly regular-scheme traders, some composition), plus income tax and audit work. Fee ₹1,500–3,000 per filing (FACT range from 3.1) |
| Tools | Tally/ERP data from clients, a GST filing tool with GSP access (ASSUMED; see R7), Excel for 2B matching |
| Pains | The 11th–20th crunch. Clients' data arrives late and incomplete. Supplier follow-up is not billable and not his job, but clients blame him. Liability for what he files |
| What he wants | Clients sorted by *money at risk* and *days left*. Evidence he can trust: every number traced to a bill. To take more clients without more articles |

**Bad Tuesday.** Prakash has 60 clients, 6 days to the 20th, and 2 assistants. By 11 am he has triaged nothing; he is answering client calls about "missing bills". He finds that one client's 2B includes a ₹2.3 lakh invoice from a supplier the client says they never bought from. Under IMS it was **deemed accepted** on the 14th because nobody acted (FACT, IMS advisory). He has to decide whether to reject it before filing 3B. He has the authority but not the client's confirmation. He files 41 clients on time, 19 late; late-fee waivers depend on the rules in force (57th Council recommendation not yet notified: **UNVERIFIED**).
*Feelings:* firefighting, professional risk, frustration with clients who "send everything on the 19th".
**Why he matters:** he is the payer in the Round 1 model and the person who signs. He also acts as the judges' stand-in for "is this safe?"

### P5 — Shabana, small supplier (the other side of the mismatch)

| | |
|---|---|
| Business | Makes and packs murukku, mixture and other namkeen in a small unit in Krishnagiri (Tamil Nadu, same state as Ramesh, so CGST+SGST); sells to ~80 kiranas (including Ramesh's grocery counter) and 3 distributors. ~₹55 lakh/yr. Regular scheme, **QRMP**. Pre-packaged and labelled namkeen falls in Schedule I of Notification 9/2025 (2.5% CGST, so 5% total) (FACT, notification Sch. I, "Namkeens, bhujia, mixture, chabena…") |
| People | Shabana (41, Urdu/Dakhni at home, Tamil for trade), husband does delivery, nephew makes bills in a free billing app |
| Pains | She doesn't file IFF (optional), so her buyers' credit appears only after the quarter (FACT, QRMP FAQ). Her buyers call her "the one who never files". The nephew types buyer GSTINs wrong. Credit notes for damaged returns are handled with a phone call, not a document |
| What she wants | To keep her customers. To not be blamed. To know exactly *which* bill a buyer is complaining about |

**Bad Tuesday.** Three kirana owners call before noon, including Ramesh. "Your bill is not in 2B." She doesn't know what 2B is. Two of the bills are in a quarter she files in January; one has a mistyped GSTIN. Her nephew can't amend it today. One buyer says he'll hold payment of ₹18,000 until it shows. **Her cash is held hostage by a filing timing she chose without understanding its effect on buyers.**
*Feelings:* defensive, then worried about money.
**Why she matters:** a supplier message from LedgerGuard must be specific, polite and actionable *for her*: "Bill 0457 of 3 Nov, ₹18,900. My GSTIN is 29ABC…; it shows 29ABD…". This is the "supplier problem resolved without a phone call" moment (R9). She is also a second market: suppliers want their buyers' records clean.

### Persona-level summary

| | P1 Ramesh (store + hardware, Hosur) | P2 Sunil (multi-outlet, KA + TN) | P3 Lakshmi (munim, Hosur) | P4 Prakash (CA, Hosur) | P5 Shabana (supplier, Krishnagiri) |
|---|---|---|---|---|---|
| Role in product (decided) | **Hero / owner** | Stretch / roadmap user | **Operator** | **Signer + payer** | Counterparty (receives messages only) |
| Main loss | Lost/late credit, cash paid early, time | Held goods, blind spots across states | Hours searching, blame | Crunch, liability, capacity | Held payments, lost customers |
| Channel today | WhatsApp voice + paper bag | WhatsApp group + Tally | WhatsApp + Tally + notebook | Excel + filing tool | Phone calls |
| Language (decided: each person their own) | **Tamil** (+Kannada, Tanglish) | Hindi/English (polished set) | Tamil/Kannada with owners, English with CA | **English** view | Message in **her** language (Tamil); a Bengaluru supplier would get **Kannada** |
| In 2-day prototype? | **Yes, hero** | One screen (state view) or roadmap (R4) | **Yes**, as operator of owner queue | **Yes**, one triage + evidence screen | **Yes**, as message recipient only |

---

## 5. Current-state experience map (one month, P1 with P3 and P4)

ASSUMED, built from the 3.1 text ("bag or a WhatsApp chat", "last minute", "notices before anyone noticed") and the IMS/3B dates above. To be validated in interviews.

| Step | Days | Who | Actions | Thoughts / feelings | Pain → opportunity |
|---|---|---|---|---|---|
| 1. Buy | All month | Owner | Receives goods, gets bill (paper/PDF), drops in bag, pays by UPI/cash/credit | "Bill is safe in the bag" | Bills lost, duplicated, unreadable → **O1** |
| 2. Sell | All month | Owner/son | Counter sales in cash/UPI; B2B bills in a billing app or handwritten | "Hotel needs proper bill" | Wrong amounts/GSTINs on outgoing B2B bills → **O5** |
| 3. Collect | ~8th | Munim | Collects bag, photographs or carries bills, chases missing ones | "Same thing every month" | Munim's time goes on *finding* → **O1** |
| 4. Report sales | by 11th (monthly) | Munim/CA | GSTR-1 prepared and filed | Owner not involved | Owner doesn't know what was declared → **O6** |
| 5. 2B arrives | 14th | System/CA | Draft 2B generated; IMS "No Action" deemed accepted | Nobody looks at IMS before the 14th | Wrong/unknown records accepted silently → **O3** |
| 6. Match | 14th–18th | Munim/CA | Excel matching of purchase register vs 2B | Panic, guesswork | Mismatches found late, no owner of the fix → **O2** |
| 7. Chase | 15th–19th | Owner (by phone) | Calls suppliers, often fruitless | Embarrassment, anger | Supplier never fixes; no record of the ask → **O2, O4** |
| 8. Decide & pay | 19th–20th | CA + owner | Decide what credit to claim and what to leave out; pay cash | "I don't understand, I just pay" | Owner pays more than needed or risks a notice → **O6, O7** |
| 9. After | Next month | Nobody | Left-out bills forgotten | Relief, then forgetting | Deferred credit never claimed → **O2** |
| 10. Surprise | Any time | Department | Notice / held consignment / late fee | Fear | Problems found by others first → **O7, O8** |

---

## 6. Opportunity Solution Tree (outcome → opportunities)

**Desired outcome (PROPOSAL; product outcome, measurable in the prototype on synthetic data):**
> *A micro-business owner closes each month knowing what they owe and why, with no avoidable credit lost or late fee paid, in under 15 minutes of their own time.*

(Each part is measurable: "knowing what and why" = owner can restate the result. "No avoidable loss" = seeded issues resolved before the 3B due date. "15 minutes" = owner touch time. The 15-minute target is a PROPOSAL to replace the 15–20 hours/month in 3.1.)

Opportunities, framed in the customer's words (ASSUMED until interviews):

```
OUTCOME: month closed, understood, no avoidable loss, <15 min owner time
├── O1 "Bills get lost, doubled or unreadable before anyone checks them"
│     ├── O1a I don't want to type anything
│     └── O1b The munim spends her visit finding bills, not checking them
├── O2 "When a supplier's record doesn't match, nobody owns the fix"          ← core (our closure thesis)
│     ├── O2a I don't know WHICH bills are the problem, or how much they cost me
│     ├── O2b Calling suppliers doesn't work and leaves no record
│     └── O2c Bills left out this month are forgotten next month
├── O3 "Things I never bought get accepted in my name"   (IMS deemed acceptance)
├── O4 "My supplier is the problem, but I lose the money"   (non-filer, QRMP timing, wrong GSTIN)
├── O5 "Mistakes in my own sale bills make my customers angry"   (outward side, buyer's 2B)
├── O6 "I sign/pay for a return I don't understand"   (3.1 field question 6)
├── O7 "I find out about problems from a notice, a late fee or a held truck"
│     ├── O7a deadlines sneak up
│     └── O7b goods held for a missing e-way bill
└── O8 "Rules change and I hear about it last"
```

### Head-to-head comparison (PROPOSAL)

Scored relatively (H/M/L), for **P1 + P3 + P4** on the 2-day build.

| Opportunity | How many hurt | How often | How badly (₹) | Fit with our closure thesis | Demo-able in 2 days | Evidence today | **Rank** |
|---|---|---|---|---|---|---|---|
| O2 nobody owns the fix | H (all regular-scheme buyers) | Monthly | H | **Exact** | H | Round 1 thesis; 3.1 names it | **1** |
| O1 bills lost/unreadable | H | Daily | M | Enabler (input to O2) | H | 3.1 names "bag or WhatsApp" | **2** |
| O6 don't understand return | H | Monthly | M (trust, overpayment) | High (the explain layer) | H | 3.1 field Q6 | **3** |
| O3 deemed acceptance | M | Monthly | H when it happens | High | H | FACT (IMS rule) | **4** |
| O4 supplier at fault | H | Monthly | H | Part of O2 | M | 3.1 "suppliers file badly" | merged into O2 |
| O7a deadlines | H | Monthly | M (late fee, interest) | Medium (nudges) | H | FACT dates | **5** (cheap, include as nudges) |
| O5 outward mistakes | M | Monthly | M | Medium | M | ASSUMED | roadmap |
| O7b held trucks | M (goods movers) | Occasional | H | Low (different flow) | M | 3.1 names it | roadmap, one checklist moment at most |
| O8 rule changes | H | Several times a year | L–H | Medium (judges care) | M | FACT (Notif. 9/2025; 57th Council) | **one demo moment**, not a feature |

**What I'd cut (PROPOSAL):** full e-way bill generation, outward-supply GSTR-1 preparation, multi-state consolidation and TDS (all roadmap, decided in R4/R5/R8). Also any composition-scheme support beyond detecting "this supplier is composition, so no tax on the bill".

---

## 7. Assumption map: our riskiest beliefs

Importance = if wrong, the product or demo fails. Evidence = what we have now. **Leap-of-faith** = high importance, low evidence. Test those first.

| # | Assumption | Type | Importance | Evidence now | Leap-of-faith? |
|---|---|---|---|---|---|
| A1 | Our target owners are on the **regular** scheme (not composition), so ITC reconciliation matters to them | Desirability/viability | **H** | Weak: 2019 data says ~13% composition overall; kirana share unknown | **YES** |
| A2 | Owners will **forward bill photos/PDFs** to a bot as they get them, instead of dropping them in a bag | Usability/desirability | **H** | Weak: we know they use WhatsApp; not that they'll do it per bill | **YES** |
| A3 | Owners will **approve a supplier message** sent in their name (and suppliers will act on a specific, polite message) | Desirability | **H** | None | **YES** |
| A4 | The munim/CA, not the owner, is who **pays**, and ₹499/client/month is acceptable | Viability | **H** | Round 1 hypothesis; 3.1 "following the money" hints at it | **YES** |
| A5 | Owners will **speak** to the product (voice notes in Tamil/Kannada, code-mixed Tanglish) and trust an amount read back to them | Usability | H | Medium: voice notes to distributors are common (ASSUMED) | YES |
| A6 | Owners want to **understand** their month (the "why"), not only be told "all OK" | Desirability | M | 3.1 field Q6 implies a gap; desire unknown | Medium |
| A7 | Missed/late credit from supplier mismatches is a **material ₹ amount** for micro traders (enough to care monthly) | Viability | **H** | Round 1 assertion, no numbers | **YES** |
| A8 | CAs will let a tool **pre-sort** their clients' data and trust its evidence | Desirability | H | Medium: 3.1 "following the money" | Medium |
| A9 | Owners will let the product hold their **GST portal data** (2B download, or consent-based API access later) | Feasibility/trust | H | Low; credential sharing practice unknown | YES (but out of scope for a mock: user-uploaded 2B) |
| A10 | Reading Indian bills (handwritten, Tamil/Kannada/English, thermal paper) is **accurate enough** with confirmation | Feasibility | H | Partial (tested in R6/R7 desk research only) | Medium |

### Tests for the leap-of-faith assumptions (doable this week by phone or a shop visit)

| Assumption | Smallest test | Success criterion (set before testing) |
|---|---|---|
| A1 regular vs composition | Ask 5 kirana/traders and 1 CA: "Which scheme are you on? How many of your clients are composition?" | ≥3/5 traders on regular scheme **or** the CA says ≥50% of trader clients are regular |
| A2 forwarding bills | Ask 3 owners to forward every purchase bill they receive tomorrow to a team member's WhatsApp | ≥2/3 forward ≥70% of that day's bills without a reminder |
| A3 supplier message | Show 3 owners a printed draft supplier message (P5 style) and ask "would you send this in your name? What would you change?" Then ask 1 supplier: "If you got this, what would you do?" | ≥2/3 owners would send it with ≤1 change; the supplier names a concrete action |
| A4 who pays | Ask 2 CAs/munims: "Last month, how many hours went on bill sorting and supplier chasing? What would you pay per client to get half of that back?" | Stated willingness ≥ ₹300/client/month from ≥1 of 2, or hours ≥10/month per 10 clients |
| A7 money at stake | Ask 1 CA to look at 3 real (anonymised) clients' last 2B mismatch totals | Mismatch ≥ ₹5,000/month for ≥2 of 3 clients |

### Story-based interview questions (past behaviour, not opinions)

**Owners (P1/P2/P5):**
1. "Tell me about the last time your accountant said a bill was missing or didn't match. What happened next? What did it cost you?"
2. "Walk me through what you did with yesterday's purchase bills, from the moment the goods came."
3. "When did you last call a supplier about GST? What did you say? What happened?"
4. "Show me the last voice note you sent for business. Who to, about what?"
5. "When did you last pay a late fee or interest? How did you find out?"
6. "Tell me about your last GST return. What do you remember about what it said?" (3.1 Q6)
7. "Has anyone ever sent you a message about a rule change? Who, how, and what did you do?" (3.1 Q4)
8. "Have goods ever been held on the way to or from you? What happened?" (3.1 Q3)

**Munims/CAs (P3/P4):**
1. "Tell me about the last 14th–20th. Which client took the longest and why?"
2. "Last time a supplier's record didn't match, who chased it and how did it end?"
3. "When did you last reject or keep pending a record in IMS? What made you decide?"
4. "How do bills reach you today, client by client? Show me your WhatsApp."
5. "How many more clients could you take if bills arrived sorted and checked?" (3.1's own question)
6. "What would you never let a tool do without you?"

---

## 8. Implications for the product (PROPOSAL; carried into R8/R9)

1. **Hero = P1 Ramesh (Hosur), regular scheme, filing monthly** (decided), with P3 as operator and P4 as signer. P5 appears only as the recipient of a supplier message. P2 becomes one "outlets" screen or roadmap (R4 decides). **Product scope is regular-scheme MSMEs broadly** (decided); business-type profiles are specified in R8.
2. **The core promise is O2: "every mismatch has an owner and an ending."** O1 (no-typing capture) and O6 (explain) are the two supports that make it invisible yet transparent.
3. **Time the product to the real calendar:** 11th (GSTR-1), 13th (IFF), 14th (2B and deemed acceptance), 20th (3B). The single most valuable nudge is the one **before the 14th**: "2 records in your name you may not recognise; they'll be deemed accepted on the 14th."
4. **Owner-facing language stays human:** "₹11,300 of your tax credit is stuck with 3 suppliers" rather than "9 GSTR-2B mismatches". The passport stays as the accountant's evidence view.
5. **One rule-change moment in the demo** using a real change (Notification 9/2025 rates, or a 57th Council recommendation shown as "recommended, not yet law"). This satisfies the "rules that keep changing" judge test without building a watcher.
6. **Cut list (draft):** e-way bill generation, GSTR-1 preparation, multi-GSTIN consolidation, TDS, composition-scheme returns, bank/AA integration. Each becomes at most one roadmap card.

## 9. Open questions: status

- ~~Primary persona~~: **decided**: Ramesh, Hosur, regular, monthly.
- ~~Setting and languages~~: **decided**: Hosur TN; polished Tamil, Kannada, Hindi, English; others best-effort and labelled; each person's own language (R8, R9).
- ~~Field tests~~: **you are calling 3 owners + 1 CA on 10 Dec**; script in `01a-call-script.md`. Bring back the tally table.
- ~~Demo HSN codes~~: **decided**: your sourced rate pack (R2 §9.0).

---

### Sources
- `Tech4Bharat-2026-Problem-Statements.pdf` (local), §3.1, pp. 2–3
- `Idea Submission Round - Cleared.pdf`, `LedgerGuard_AI_Revised_Pitch.pdf`, `13-…addendum.md`, `14-…contract.md` (local)
- `notification-9-2025-ct-rate.pdf`, `notification-9-2025-ct-rate-gsr-641E-gazette.pdf` (local): Notification No. 9/2025-Central Tax (Rate), 17 Sep 2025, G.S.R. 641(E), in force 22 Sep 2025
- [PIB — Next-Gen GST Process Reforms, 9 Oct 2026 (PDF)](https://static.pib.gov.in/WriteReadData/specificdocs/documents/2026/oct/doc_10142_20261009_21430401.pdf)
- [PIB — Implementation of GST Council decisions for MSME sector (2019)](https://www.pib.gov.in/Pressreleaseshare.aspx?PRID=1567975&reg=48&lang=2)
- [CBIC — GST Concept & Status, 1 Apr 2019](https://cbic-gst.gov.in/pdf/01042019_GST-Concept-Status.pdf)
- [CBIC — Press release, changes recommended in Composition Scheme](https://cbic-gst.gov.in/pdf/press-release/Changes-recommended-Composition-Scheme.pdf)
- [GSTN — Welcome kit for new taxpayers](https://tutorial.gst.gov.in/downloads/news/welcome_kit_for_new_taxpyers.pdf)
- [GSTN — FAQs on QRMP and IFF](https://tutorial.gst.gov.in/downloads/news/faq_on_qrmp_iff.pdf); [QRMP advisory](https://tutorial.gst.gov.in/offlineutilities/returns/QRMP_Advisory.pdf)
- [GSTN — Revised advisory on IMS](https://tutorial.gst.gov.in/downloads/news/revised_advisory_on_ims.pdf); [IMS FAQs, 22 Sep 2024](https://tutorial.gst.gov.in/downloads/news/final_faqs_on_ims_22_09_2024.pdf)
- [GST portal home (due dates as shown 9 Dec 2026)](https://www.gst.gov.in/)
- [GSTN — GSTR-3B user guide (late fee)](https://tutorial.gst.gov.in/userguide/returns/Create_and_Submit_GSTR3B.htm)
- [PIB — Nine Years of GST (PRID 2279318)](https://www.pib.gov.in/PressReleasePage.aspx?PRID=2279318&reg=48&lang=2): cited in Round 1; not re-verified this session
