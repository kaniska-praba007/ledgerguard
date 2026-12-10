# LedgerGuard AI: research summary and mock brief

*Tech4Bharat 2026, problem 3.1 · research closed 9 Dec 2026 · details in files 01–09. Labels: FACT (sourced in R2–R7), ASSUMED, PROPOSAL.*

**Product:** LedgerGuard turns a shop owner's bills into a monthly khata page of four numbers, catches the supplier bills that would cost him credit while there is still time to fix them, and hands him a one-tap message in his supplier's language. It then proves the fix from the government's own record, and gives his CA the evidence in English. The pitch leads with **LedgerGuard**; the assistant inside it is **Kanakku Kaaval** (கணக்கு காவல் · ಲೆಕ್ಕ ಕಾವಲು · हिसाब पहरेदार).

**Status:**
- R2 independently reviewed and fixed; CA review pending.
- All done criteria are met.
- The three CA points and the user assumptions are tested on the 10 Dec calls.

## Top 10 findings
1. **The money is in timing.** A monthly supplier's bill reaches the buyer's GSTR-2B only if filed by the **11th**. Anything later lands next month (FACT, R2 §4). A chase after the 14th can't save this month's cash, so ours runs by the 9th.
2. **The owner's month fits in four numbers:** tax ₹90,600 · credit confirmed ₹59,000 · stuck ₹9,000 · to pay ₹31,600 (R2 §9, arithmetic independently verified).
3. **Silence is acceptance.** IMS records with no action are deemed accepted on the 14th, so a bill someone else put on your GSTIN becomes your credit by default (FACT, R2 §2).
4. **The cheapest saving is depositing cash on time.** Cash in the ledger by the due date stops interest even if the return is late (Rule 88B; R2 §5.2). Late fee for Ramesh: ₹25 + ₹25 a day, capped at ₹1,000 + ₹1,000.
5. **Detection is commoditised; closure is not.** About a dozen products match against GSTR-2B. None, in any source, follows a mismatch through to the supplier's fix and confirms it in the next 2B (R7; a negative, so UNVERIFIED).
6. **Language and GST depth sit in different products.** GST tools are English-first; vernacular apps (OkCredit, 11 languages) do no 2B matching. No product had verified Tamil or Kannada voice in GST (R7).
7. **No live GST data is open to us.** GSTR-2B/IMS require a GSP plus the taxpayer's OTP consent, and scraping is prohibited. The demo uses uploaded and sample data, labelled (R6).
8. **Suppliers are third parties under DPDP**, and WhatsApp has banned general-purpose AI assistants since 15 Jan 2026. Messages must come from the owner, and the assistant must stay bills-and-GST only (R6).
9. **Speech coverage is good, code-mixing is not proven.** Tamil, Kannada, Hindi and English have STT and TTS from three or more services. Only Sarvam claims code-mix handling, and there is no public Tanglish benchmark. So amounts are never trusted by voice (R9).
10. **Rules keep moving, and that is demoable.** The 57th Council (Oct 2026) recommended a same-month late-fee waiver, credit on expired goods, and 3B-to-2B alignment from April 2027. A 2B-centred product is future-proof (R2 §8).

## The 5 decisions (and what you chose)
| # | Decision | Your choice |
|---|---|---|
| 1 | Who and what | Serve regular-scheme MSMEs broadly. Hero: **Ramesh**, monthly filer, general store plus hardware in Hosur, TN. The munim operates, the CA signs off, the supplier only receives. Coverage map and business-type profiles in R8 §3 |
| 2 | Build on, integrate or differentiate | **Differentiate on closure.** Integrate with ERPNext/India Compliance and Tally in production. The **demo runs on uploaded and sample data only**, each labelled on screen |
| 3 | When and how we chase | **Signature moment: chase on the 9th**, before the 11th cut-off. The 14th is the "stuck, back next month" list, and the deposit-by-the-20th nudge stays. The **owner sends from his own WhatsApp** via a pre-filled click-to-chat link in the supplier's language. We never message suppliers |
| 4 | Languages | Polished Tamil, Kannada, Hindi and English; other languages best-effort and labelled. **Each person has their own language:** owner Tamil, supplier Kannada, CA English |
| 5 | Two views, one record | The owner gets the **khata page**. The **Exception Passport is the CA's evidence view** (the accountant evidence pack) and the record behind every chase and closure. **The owner never sees the word "passport."** Five agents: capture, explainer, supplier chase, closure check, accountant evidence pack. Supplier track record is roadmap |

## Open questions for real users (10 Dec: 3 owners and 1 CA; script in 01a)
1. Will an owner send a supplier message **from his own WhatsApp**, or rather call? (If 2+ would call, the default becomes "I'll call" with a script.)
2. Do bills already arrive on WhatsApp, or as paper in a bag? (This decides between owner capture and munim batch photos.)
3. Do owners use voice notes and say amounts aloud? (If not, voice becomes listen-first.)
4. CA: who chases suppliers today, and **does anyone check the next 2B?** (If nobody does, closure is the headline.)
5. CA: typical ₹ stuck per client, and the price per client per month. (Under ₹5k stuck means lead with time saved; under ₹300 means rethink who pays.)
6. CA: the s.50(3) interest rate, how the 180 days are counted, and the 30-day Rule 47A deadline.
7. Is any hero-like owner actually on QRMP or composition? (If 2+ are, the default profile changes.)

## Mock brief

**Personas:**
- **Ramesh**, owner, Tamil (Tanglish), phone.
- **Lakshmi**, munim, Tamil with English GST terms.
- **Prakash**, CA, English, laptop.
- **Bengaluru paint distributor**, supplier, Kannada; receives one WhatsApp from Ramesh's number.
- Roadmap cards only: **Shabana** (QRMP) and **Sunil** (two states).

**Storyboard to click through** (November 2026 tax period). Every screen shows a USER-UPLOADED or SAMPLE badge.
1. **Capture (O2).** Karthik photographs the cement bill; Ramesh says *"Krishnagiri dealer-kitta irundhu 120 bag cement vandhuchu"*. Read-back card → ✓.
2. **Tue 8 Dec, upload (M1).** Lakshmi uploads the IMS/2A view.
3. **Wed 9 Dec, chase card (O3).** "₹9,000 stuck on bill 0457. If they add it by Friday you pay **₹22,600** instead of **₹31,600**." Tap *Send on WhatsApp* (O3b): Ramesh's WhatsApp opens with the Kannada message and the English fact line. He presses send.
4. **"Why?" (O5).** Bill → IGST line → not in the supplier's return → rule → arithmetic.
5. **Fri 11 Dec.** The supplier misses the cut-off.
6. **Mon 14 Dec, khata page (O1).** ₹90,600 · ₹59,000 · ₹9,000 stuck (red line: "back in January if filed by 11 Jan") · ₹31,600 by Sunday.
7. **16–18 Dec, Exception Passport (C2).** Prakash sees the case log (chased 9 Dec, missed 11 Dec, carried) and decides the own-shop tiles flag. He signs off.
8. **Sun 20 Dec.** The "Accounts closed ✓, 11 minutes this month" stamp appears on O1.
9. **Thu 14 Jan, case closed (O7).** "₹9,000 credit is back ✓. You pay ₹9,000 less in January." History: "Chased 9 Dec, fixed 12 Jan, verified 14 Jan."

**The 9 must-have screens:**
- **O1** Khata page (home, four numbers, closed stamp)
- **O2** Capture read-back
- **O3** Chase card
- **O3b** WhatsApp hand-off (Kannada)
- **O4** "Someone used your number"
- **O5** "Why?" evidence drawer
- **O7** Case closed
- **M1** Upload centre with data badges
- **C2** Exception Passport (CA)

Roadmap cards are a single optional screen.

*Correction:* R8 §7 had marked only 8 screens as Must; I miscounted when I told you 9. I promoted **O4** from Should to Must because it carries signature moment 2. This is now fixed in R8.

**The 5 signature moments:**
1. **9 Dec:** "₹9,000, one bill, one tap", in the supplier's language from the owner's own WhatsApp.
2. **10 Dec:** "Someone used your GST number. Did you buy this?"
3. **14 Dec:** the khata page, with its red line saying *when* the money comes back.
4. **20 Dec:** the "Accounts closed ✓, 11 minutes" stamp.
5. **14 Jan:** "₹9,000 credit is back ✓ · You pay ₹9,000 less in January", proven from the government's record. (Wording changed 10 Dec 2026 in mock v3: the money is credit, not cash, so it comes back as a smaller January payment.)
