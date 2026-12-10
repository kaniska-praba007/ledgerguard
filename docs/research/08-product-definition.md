# R8 · Product definition

*LedgerGuard AI research, 9 Dec 2026. Labels: **FACT** (cited; most cites point to R2–R7), **ASSUMED** (our belief about users, to test on the 10 Dec calls), **PROPOSAL** (my recommendation). No architecture, stack or API design here.*

**Decisions this builds on (yours, 9 Dec):**
- R7: differentiate on closure; integrate with ERPNext/India Compliance and Tally in production; the demo runs on uploaded and sample data, each labelled on screen.
- The signature moment is the **supplier chase on the 9th**. The **14th** is the "stuck, back next month" list. The **deposit-by-the-20th** nudge stays.
- **Supplier messages go from the owner's own WhatsApp, one tap, pre-filled in the supplier's language** (WhatsApp click-to-chat). LedgerGuard never messages suppliers.
- Five agents (capture, explainer, supplier chase, closure check, accountant evidence pack). Supplier track record is roadmap.
- Every person has their own language. The four numbers are the candidate home anchor.

---

## 1. One sentence

> **LedgerGuard turns a shop owner's bills into a monthly khata page of four numbers, catches the supplier bills that would cost him credit while there is still time to fix them, and hands him a one-tap message in his supplier's language. It then proves the fix from the government's own record, and gives his CA the evidence in English.**

Short form for the pitch: **"Your GST credit, chased and closed, in your language."**

---

## 2. In / roadmap / out

### In the 2-day build and mock (PROPOSAL; maps to R3 §7 capabilities C1–C8)

| # | Capability | Agent | Why it's in |
|---|---|---|---|
| 1 | **Capture with read-back:** photo, PDF, forwarded bill or a Tamil/Tanglish voice note becomes a bill; nothing is saved until confirmed. Field checks (GSTIN shape and check digit, state vs tax type, arithmetic, duplicates) and the 10-code rate pack, including split headings | Capture | O1. The "no typing" promise (R3 C1–C3) |
| 2 | **Mid-month chase list (by the 9th):** captured bills compared with what suppliers have filed so far (uploaded IMS/2A view). Each missing bill shows its ₹ and the 11th deadline | Supplier chase | O2, and R2's critical finding: only a fix by the 11th changes this month's cash |
| 3 | **One-tap supplier message:** a pre-filled WhatsApp message in the supplier's language that the owner sends from his own number; the owner sees a Tamil gloss | Supplier chase | The differentiator (R7); safe under DPDP (R6 §4) |
| 4 | **"Someone used your number" before the 14th:** a record in IMS that matches no captured bill; recommend Reject or Pending; the munim acts on the portal | Explainer | O3. IMS deemed acceptance on the 14th (R2 §2) |
| 5 | **The khata page on the 14th:** the four numbers (₹90,600 tax · ₹59,000 credit confirmed · ₹9,000 stuck · ₹31,600 to pay), plus the stuck list reframed as "back next month if filed by the 11th" | Explainer + closure check | The anchor you accepted |
| 6 | **Closure check:** each case re-checked against the next 2B; closed with "₹ back", or carried with its last date (30 Nov 2027) | Closure check | The step no competitor shows (R7) |
| 7 | **Dated nudges:** chase by the 9th, IMS before the 14th, deposit by the 20th (interest ₹0 even if filing slips), 180-day payment clock, 30 Nov last claim | Explainer | R2 §10; cheapest money saved |
| 8 | **Exception Passport (CA, English):** every flag with its evidence, rule and reason; accountant decisions (blocked categories such as P5 tiles); the month's case log; export | CA evidence pack | The CA signs off; the CA is our channel (R7) |
| 9 | **"Why?" on every number:** bill image → extracted line → 2B record → rule → arithmetic | Explainer | "Invisible but never opaque" |
| 10 | **One rule-change card:** expired goods (recommended, not law) shown as before and after on the same bill | Explainer | The judges' "rules keep changing" test (R3 E-31) |

### Roadmap (shown in the mock as one card each, labelled "coming")
- Supplier track record ("late 3 of 6 months").
- QRMP profile (Shabana: IFF on the 13th, PMT-06 on the 25th).
- Multi-GSTIN and outlets (Sunil, R4).
- Composition-dealer mode.
- E-commerce TCS credit matching.
- Imports (Bill of Entry in IMS).
- TDS explainer and refund detector (R5).
- Reverse-charge rent self-invoice reminder.
- Rule 37A supplier-3B tracking.
- Live data via a GSP with OTP consent.
- Tally and ERPNext connectors.
- Owner WhatsApp bot as the main channel.
- Purchase-return voice entry (first to cut, R3).

### Out (and why)
- **Filing returns and paying for the user:** "prepares and flags, never files" (Round 1 promise). It also keeps the CA in charge.
- **Messaging suppliers from our number:** your decision; DPDP third-party risk (R6).
- **Taking IMS actions automatically:** taxpayer action on the portal (R6).
- **Concluding eligibility for a specific business:** your hard rule. The accountant decides.
- **E-invoice and e-way bill generation, outward GSTR-1 preparation, stock-reversal computation, export refunds:** other products do these, and none of them is the gap (R3, R7).
- **General Q&A chatbot:** WhatsApp has banned general-purpose AI assistants since 15 Jan 2026 (R6).

**What I'd cut first if the build slips:** the rule-change card → the 180-day clock → voice input (keep voice *output*) → the "someone used your number" card. **Never cut** 2, 3, 5 or 6: together they are the story.

---

## 3. Coverage map: who it serves (your decision 1 on R1)

Everyone below is a **regular-scheme** business unless stated. The core loop (capture → chase by the 11th → 2B → close) does not depend on what the business sells, so it carries across traders, manufacturers and service providers.

| MSME type | Status | Reason |
|---|---|---|
| **Trader** (Ramesh) | **IN** | Many supplier bills, credit-heavy, thin margin. The hero |
| **Small manufacturer** | **IN (core loop)**; job work and capital goods roadmap | Same purchase-side credit problem, with more inputs. Job-work (ITC-04) and capital-goods rules add checks we haven't built |
| **Service provider** | **IN (core loop)**; rate checks roadmap | Fewer bills, but rent under reverse charge and professional fees matter. Our rate pack covers goods only |
| **Composition dealer** | **ROADMAP** | No input credit, so the four numbers don't apply. Value would be bill capture, the CMP-08 calendar and threshold warnings. Different product page |
| **E-commerce seller** | **ROADMAP** | Platform TCS credit and GSTR-8 matching are a separate loop (R5) |
| **Importer** | **ROADMAP** | Bills of Entry reach IMS and cannot be rejected; customs IGST matching (R3 E-43) |
| **Exporter** | **ROADMAP (later)** | LUT, zero-rating and refunds are a different money flow (R5); low frequency for micro |
| *QRMP filer (any type)* | **ROADMAP card** | Same loop, different calendar. Also changes how we treat a QRMP *supplier* (R2 §4.2) |
| *Multi-GSTIN business* | **ROADMAP card** | GSTIN is the unit of everything (R4) |

### Business-type profiles change which checks and nudges apply (PROPOSAL)

The profile is set once at onboarding, in one spoken or tapped question per line, and never asked again.

| Profile setting | Changes |
|---|---|
| **Scheme:** regular / composition | Composition hides the four numbers and credit chase, and shows the CMP-08 quarterly calendar |
| **Filing:** monthly / QRMP | The calendar (11th/20th vs 13th/25th/22nd–24th), the 2B timing, and when a missing bill counts as "late" |
| **What you sell:** goods / services / both | Which rate checks run; goods turn on e-way bill reminders over ₹50,000 (R2 S3) |
| **Premises:** own / rented from unregistered landlord | Rented turns on the monthly reverse-charge reminder (roadmap) |
| **Turnover band:** ≤₹1.5 cr / ₹1.5–5 cr / >₹5 cr | Late-fee cap shown; 4- vs 6-digit HSN; >₹5 cr expects e-invoices from the business itself |
| **Monthly supplies > ₹50 lakh** | Rule 86B minimum-cash warning |
| **Per supplier:** filing frequency, language, WhatsApp number | Chase timing and message language; learned on the first chase, not asked up front |
| **Per person:** language and role (owner / son / munim / CA) | Who gets what, and in which language (§4) |

---

## 4. Interaction model

### 4.1 The four modes (every step in §5 is marked)
| Mode | Meaning | Rule |
|---|---|---|
| **INVISIBLE** | Happens without the person | Checks, matching, date tracking. Logged, never hidden: every result opens to its evidence |
| **NOTIFY** | One short message (voice and text) | Only when ₹ or a deadline is at stake. **At most ~6 owner touches a month** (target from R1: under 15 minutes of owner time) |
| **DECIDE** | One tap or one word | Always offers the recommended choice first, plus "ask my CA". Never more than 3 options |
| **EXPLAIN** | "Why?" opens the chain | Bill → line → 2B record → rule text → arithmetic, in the reader's language; rule quotes stay in English with a gloss |

### 4.2 Each person in their own language (your language decision)
| Person | Default language | Channel | Sees |
|---|---|---|---|
| Owner (Ramesh) | **Tamil** (voice and text; Tanglish input welcome) | Chat on his phone | Khata page, nudges, decisions |
| Son (Karthik) | Tamil or English (his choice) | Same | Capture, sales-bill alerts |
| Munim (Lakshmi) | Tamil, with GST terms in English | Phone or laptop | Uploads, bill queue, IMS action list |
| CA (Prakash) | **English** | Laptop | Exception Passport, case log, export |
| Supplier (Bengaluru paint distributor) | **Kannada** (learned on first chase) | **Receives a WhatsApp message from Ramesh's own number. Never contacted by us** | One message per case |

- **Polished:** Tamil, Kannada, Hindi and English.
- **Best-effort:** other Indian languages are machine translated, and the owner sees the label *"machine-translated: please check before sending"*.
- **Every supplier message carries one English line** with the bill number, date, amount and Ramesh's GSTIN, so the supplier's accountant can act whatever language they read.

### 4.3 How a supplier message is sent (your decision 3)
1. **Decide.** The chase card shows the bill, ₹ at stake, the deadline and a Tamil gloss of the message. The buttons are **[Send on WhatsApp] [Edit] [I'll call instead]**.
2. **Send on WhatsApp** opens WhatsApp **on Ramesh's phone**, in the chat with the supplier's number, with the Kannada message already in the text box. This is WhatsApp's official click-to-chat link: `wa.me/<number>?text=<message>`, where the "pre-filled message … will automatically appear in the text field of a chat" (FACT: [WhatsApp FAQ](https://faq.whatsapp.com/5913398998672934/)). **Ramesh presses send himself.**
3. If the supplier's number isn't saved yet, the link opens with the message only, and Ramesh picks the contact (the `wa.me/?text=` form: secondary, [Bird](https://bird.com/explained/whatsapp/what-is-a-whatsapp-click-to-chat-link)). We remember the number for next time.
4. **What we cannot see:** whether he sent it, or what the supplier replied. So we ask nothing more. The case closes **only** on the government record (IMS/2A by the 11th, or the next 2B). He can optionally forward the supplier's reply to LedgerGuard to attach it to the case.
5. **I'll call instead** gives a 3-line Tamil call script with the bill number and deadline, and a reminder to tap "called" afterwards. This is the fallback if the 10 Dec calls show owners prefer calling (call script Q4).

---

## 5. Storyboards (every step marked)

Tax period November 2026, monthly filer. Dates: Wed 9 Dec · Fri 11 Dec · Mon 14 Dec · Tue 15 Dec · Sun 20 Dec · Thu 14 Jan 2027. Figures from R2 §9.

### 5.1 HERO: Ramesh, owner, Sri Murugan Stores & Hardwares, Hosur (primary persona)

| # | When | What happens | Mode | Owner's words / screen |
|---|---|---|---|---|
| 1 | All of Nov | Karthik photographs bills at the counter, or forwards supplier PDFs. Ramesh sometimes speaks: *"Krishnagiri dealer-kitta irundhu 120 bag cement vandhuchu, bill 5th date"* | **DECIDE** (1 tap on the read-back card) | "Cement, ₹1,20,000 + ₹21,600 GST, Krishnagiri dealer, 5 Nov. Correct? ✓" |
| 2 | Each capture | GSTIN check digit, state vs IGST/CGST, arithmetic, duplicates, rate pack (e.g. shampoo 5% vs other hair preparations 18%) | **INVISIBLE** | Problems only: "This bill's GSTIN has a typo. Ask Karthik to re-photograph" (NOTIFY) |
| 3 | Tue 8 Dec | Lakshmi uploads the IMS/2A view (sample data in the demo; in production, a pull via a GSP with Ramesh's OTP consent) | **INVISIBLE** for Ramesh | — |
| 4 | **Wed 9 Dec, 9 am** | **Chase card.** Bill 0457 (Bengaluru paint distributor, ₹59,000, ₹9,000 GST) is not in their return yet | **NOTIFY** (Tamil voice and text) | *"₹9,000 உங்க பணம் ஒரு பில்லுல மாட்டியிருக்கு. பெங்களூரு பெயிண்ட் சப்ளையர் வெள்ளிக்கிழமைக்குள்ள சேர்த்தா, இந்த மாசம் ₹9,000 குறைவா கட்டலாம்."* ("₹9,000 of your money is stuck on one bill. If the Bengaluru paint supplier adds it by Friday, you pay ₹9,000 less this month.") |
| 5 | 9 Dec | **Send on WhatsApp** → his own WhatsApp opens with the Kannada message pre-filled → he presses send | **DECIDE** (1 tap + send) | Kannada message, Tamil gloss above it (R9 §4) |
| 6 | 9 Dec | "Why ₹9,000?" → bill image → IGST line → not in the IMS/2A view → s.16(2)(aa), r.36(4) → arithmetic | **EXPLAIN** (optional) | Evidence drawer |
| 7 | Thu 10 Dec | One record in IMS matches no bill: tiles, ₹40,000, from a Hosur GSTIN Ramesh has never bought from | **NOTIFY + DECIDE** | *"யாரோ உங்க GST நம்பர்ல ₹7,200 வரி பில் போட்டிருக்காங்க. நீங்க வாங்கினீங்களா?"* ("Someone has put a bill with ₹7,200 tax on your GST number. Did you buy this?") **[I didn't buy it → reject] [Not sure → keep pending] [Yes, it's mine]**. Lakshmi then clicks on the portal |
| 8 | Fri 11 Dec | Cut-off passes. **Demo path:** the supplier replied "Monday" and missed it | **INVISIBLE** | — |
| 9 | **Mon 14 Dec** | 2B uploaded and matched. **The khata page:** four numbers. Bill 0457 moves to "back next month if filed by 11 Jan" | **NOTIFY** | **₹90,600** tax collected · **₹59,000** credit confirmed · **₹9,000** stuck (1 bill, back in Jan) · **₹31,600** to pay by Sun 20 Dec |
| 10 | Tue 15 Dec | The "bad Tuesday": the hotel calls about Karthik's ₹64,000 typo (should be ₹46,000). The case goes to Lakshmi as a GSTR-1A correction before 3B | **NOTIFY** (Ramesh) → **DECIDE** (Lakshmi) | Ramesh: *"Hotel bill-la ₹64,000 pottirukku, ₹46,000 thaan. Lakshmi 3B-kku munnaadi sari pannuvaanga."* ("The hotel bill says ₹64,000; it should be ₹46,000. Lakshmi will fix it before the 3B.") The hotel's own 2B updates only next month (R2) |
| 11 | 16–18 Dec | Prakash reviews the Passport: the P5 own-shop tiles (₹3,600) flagged "possible s.17(5)(d): capitalised?" He decides | **INVISIBLE** for Ramesh; **DECIDE** for the CA | — |
| 12 | Fri 18 Dec | Deposit nudge | **NOTIFY + DECIDE** | *"₹31,600 ஞாயிறுக்குள்ள கட்டுங்க. ரிட்டர்ன் லேட் ஆனாலும் வட்டி ₹0."* ("Pay ₹31,600 by Sunday. Even if the return is late, interest is ₹0.") **[Paid ✓ (share UPI screenshot)] [Remind me tomorrow]** |
| 13 | Sun 20 Dec | The CA files (outside LedgerGuard). The month closes | **NOTIFY** (the relief moment) | The khata page gets a "கணக்கு முடிஞ்சது ✓" stamp ("Accounts closed ✓") and "This month: 11 minutes of your time." |
| 14 | Sat 9 Jan | Bill 0457 still missing from the supplier's December filings → chase again, same one tap | **NOTIFY + DECIDE** | — |
| 15 | **Thu 14 Jan** | December 2B shows 0457 → **case closed** | **NOTIFY** (signature moment) | **"₹9,000 கிரெடிட் திரும்ப வந்தது ✓"** ("₹9,000 credit is back ✓"), subline "You pay ₹9,000 less in January". One line in the khata: "Chased 9 Dec, fixed 12 Jan, verified 14 Jan." |
| 16 | Apr 2027 | 180-day clock on the cement bill (day 180 = 4 May) | **NOTIFY** | "Pay the Krishnagiri dealer before 4 May, or ₹21,600 of credit comes back as tax, plus about ₹1,900 interest." |

**Owner touches in December: 6** (steps 4–5, 7, 9, 10, 12, 13), plus captures. That meets the R1 outcome if each takes about 2 minutes.

**Demo choice to confirm:** the main path above has the supplier **miss** the 11th. That keeps R2's ₹31,600 anchor and lets the finale be the January closure. The ₹22,600 "if they'd filed by Friday" figure appears on the step-4 card and on the khata page as the cost of the miss.

### 5.2 Lakshmi, munim (operates the tool for ~15 clients)
| When | Step | Mode |
|---|---|---|
| 8th | Uploads each client's IMS/2A view; sees the **chase list across clients**, sorted by ₹ | DECIDE (upload) → INVISIBLE (matching) |
| 9th–13th | **IMS action list:** our recommendation per record (accept / reject / pending) with reasons. She acts on the portal or in the IMS Excel tool | DECIDE + EXPLAIN |
| 14th | Uploads 2B; the bill queue shows only exceptions (value mismatch, low-confidence read, possible blocked category) | INVISIBLE → DECIDE |
| 15th | Ramesh's sales typo → "correct in GSTR-1A before 3B" task | NOTIFY |
| 16th–19th | Sends each client's Passport to the CA | DECIDE (1 tap) |

### 5.3 Prakash, CA (English; signs off)
| When | Step | Mode |
|---|---|---|
| 16th–18th | **Client list** ranked by open exceptions and ₹ at risk | NOTIFY |
| | **Exception Passport** per client: every flag with evidence, rule, reason; the case log (chased 9 Dec, missed 11 Dec, carried to Jan); accountant-only decisions (P5 tiles, blocked categories, reverse charge) | DECIDE + EXPLAIN |
| | Signs off with one note per decision; exports the pack (with sample-data labels in the demo) | DECIDE |
| 14 Jan | Closure appears in the log automatically | INVISIBLE |

### 5.4 Bengaluru paint distributor (supplier: receives only)
| When | Step | Mode |
|---|---|---|
| 9 Dec | Gets **one WhatsApp message from Ramesh's own number**, in Kannada, with one English line (bill no. 0457, 03-11-2026, ₹59,000, Ramesh's GSTIN 33…) | — (no account, no app, no data held by us beyond what's on Ramesh's bill) |
| 9 Jan | Possibly a second, polite message, again from Ramesh | — |

### 5.5 Roadmap personas (one card each in the mock)
- **Shabana** (QRMP, Krishnagiri): the same loop on the 13th/25th/22nd calendar. As a *supplier*, she gets the nudge "file IFF by the 13th or your hotel buyers wait two months for credit".
- **Sunil** (KA + TN outlets): one khata per GSTIN, with a combined owner view (R4).

---

## 6. Moments where invisibility is wrong (PROPOSAL)

1. **Anything sent to another person.** Supplier messages are always the owner's tap, from the owner's phone.
2. **Accepting or rejecting someone else's record in IMS.** It affects the supplier and possibly fraud, so a human decides and a human clicks.
3. **Eligibility judgments:** blocked credit (s.17(5)), business vs personal use, reverse charge, capitalisation. These are flagged for the CA, never concluded.
4. **Paying money and filing returns.** These are always the person's act; we only remind.
5. **Low-confidence reads**, especially amounts heard by voice. The read-back card shows the amount as a number, and a wrong amount costs more than a tap.
6. **A rule that is "recommended, not yet law".** It must be shown with that label, never silently applied.
7. **The first time anything new happens** (new supplier, new language, first chase). We ask once, remember, and don't ask again.
8. **Sample or synthetic data.** It is always labelled on screen. The demo must never look live.
9. **Bad news over ₹10,000**, or anything with a notice risk. Say it plainly and early, with the next step, not buried in a digest. (The threshold is ASSUMED; tune it after the calls.)

---

## 7. Final screen list (feeds the mock brief in 00-summary)

| # | Screen | Who / language | Mock priority |
|---|---|---|---|
| **O1** | **Khata page (home):** four numbers, stuck list with dates, "Month closed" stamp, time spent | Owner · Tamil | **Must** |
| **O2** | Capture read-back card (photo or voice → fields → ✓) | Owner/son · Tamil | **Must** |
| **O3** | **Chase card (9th):** bill, ₹, deadline, Tamil gloss, [Send on WhatsApp] [Edit] [I'll call] | Owner · Tamil | **Must** |
| **O3b** | WhatsApp hand-off: the owner's WhatsApp chat with the Kannada message pre-filled | Supplier sees · Kannada | **Must** |
| **O4** | "Someone used your number" (IMS unknown record) | Owner · Tamil | **Must** |
| **O5** | **"Why?" evidence drawer** (bill → line → 2B → rule → arithmetic) | Anyone · own language | **Must** |
| **O6** | Deposit-by-the-20th nudge + "Paid" | Owner · Tamil | Should |
| **O7** | **Case closed: "₹9,000 back ✓"** (14 Jan) | Owner · Tamil | **Must** |
| **O8** | Dates ahead (180-day clock, 30 Nov last claim) | Owner · Tamil | Could |
| **O9** | Rule-change card (expired goods: recommended, not law) | Owner/CA | Could |
| **M1** | Upload centre (IMS/2A on the 8th, 2B on the 14th, bank statement), each with a USER-UPLOADED / SAMPLE badge | Munim · Tamil/English | **Must** |
| **M2** | Cross-client chase list and IMS action list | Munim | Should |
| **M3** | Exception queue (low confidence, mismatch, flags) | Munim | Should |
| **C1** | CA client list (ranked by ₹ at risk) | CA · English | Should |
| **C2** | **Exception Passport** (flags, evidence, decisions, case log, sign-off, export). The CA's evidence view and the record behind every chase and closure; the owner never sees the word "passport" | CA · English | **Must** |
| **S1** | Profile: business type, filing frequency, people and their languages, supplier language | Owner/munim | Should |
| **R** | Roadmap cards: QRMP, multi-GSTIN, supplier track record, composition, e-commerce, imports, TDS/refunds | — | Could (one screen) |

That makes **9 must-have screens**. A clickable mock with these tells the whole hero story.

---

## 8. Open questions this file leaves for the calls (ASSUMED until answered)
- Will owners send a supplier message from their own WhatsApp? (call script Q4)
- Is voice speak-first or listen-first? (Q5)
- Who chases today, and does anyone check the next 2B? (CA Q5) If nobody does, closure is the headline.
- Are bills already on WhatsApp? (Q2) If not, capture is the munim's batch photos.
