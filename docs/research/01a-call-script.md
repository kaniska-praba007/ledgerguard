# Call script: 3 owners + 1 CA, Thu 10 Dec (≈15 min per call)

**Before each call (say it):** "We're students building a tool for GST paperwork. 15 minutes, no sales. I won't record unless you say yes, and I don't need your GSTIN or any numbers you'd rather not share." Ask about **what happened last time**, not "would you…". Don't explain our product until Q4.
*Tamil lines are my drafts. Have a native speaker glance at them before the calls; Tanglish is fine.*

## Owners: 5 questions (tests assumptions A1, A2, A7, A3, A5 from R1 §7)

| # | Ask (English / தமிழ்) | Listen for | **Answer that changes our design** |
|---|---|---|---|
| Q1 · A1 scheme | "When did you last file or pay GST? Monthly or every 3 months? Does your bill show GST separately?" / "கடைசியா GST எப்போ கட்டினீங்க? மாசா மாசமா, மூணு மாசத்துக்கு ஒரு தடவையா? உங்க பில்லுல GST தனியா போடுவீங்களா?" | Regular vs composition (a bill with no tax line usually means composition); monthly vs QRMP | If **2+ of 3 are composition**, the hero story is fine but the **owner value must lean on capture + deadlines**, not credit. If most are **QRMP**, quarterly timing becomes the default in R8 |
| Q2 · A2 bills | "What did you do with yesterday's purchase bills? Where are they now? Can you show me?" / "நேத்து வந்த பர்ச்சேஸ் பில்லை என்ன பண்ணீங்க? இப்போ எங்க இருக்கு? காட்ட முடியுமா?" | Bag / file / WhatsApp / photo / munim collects | If bills **already arrive on WhatsApp**, "forward to us" is the capture. If they're **paper in a bag**, capture is **the munim photographing in batches**, not the owner |
| Q3 · A7 money | "When did your accountant last say a bill was missing or didn't match? What happened next? How much money?" / "கடைசியா உங்க அக்கவுண்டன்ட் 'இந்த பில் 2B-ல வரல'ன்னு சொன்னது எப்போ? அப்புறம் என்ன ஆச்சு? எவ்வளவு பணம்?" | A recent, specific story; a rupee amount; who chased it | If **no one remembers a case** or amounts are **under ₹2,000/month**, the hero moment shifts from "credit recovered" to **"deadline + no late fee + understood my return"** |
| Q4 · A3 supplier msg | "When did you last call a supplier about a GST problem? What did you say? Was it fixed?" Then show: **«வணக்கம் சார், ஸ்ரீ முருகன் ஸ்டோர்ஸ், ஓசூர். உங்க பில் நம்பர் 0457 (03-11-2026, ₹59,000) உங்க GSTR-1-ல இன்னும் வரல. வெள்ளிக்கிழமை 11-ம் தேதிக்குள்ள சேர்த்துடுங்க. நன்றி.»** "Would you send this **from your own WhatsApp** in one tap? What would you change?" / "இதை உங்க பேர்ல அனுப்பலாமா? என்ன மாத்துவீங்க?" | Willingness; tone changes ("too direct", "add my phone"); WhatsApp vs call | If **2+ say they'd rather call**, the product drafts a **call script + reminder** instead of sending messages. If they want edits, the message becomes a **one-tap "send / edit / I'll call"** choice |
| Q5 · A5 voice | "Can you show me the last voice note you sent for business? To whom, about what?" / "பிசினஸுக்காக கடைசியா அனுப்பின வாய்ஸ் மெசேஜ் காட்ட முடியுமா? யாருக்கு, எதைப் பத்தி?" | Frequency; language mix; do they say amounts aloud in the shop? | If **no one uses voice notes** or they **won't say amounts aloud**, voice becomes **listen-first** (we speak, they tap), not speak-first |

**Close:** "Can we call you again next week with a picture of what we're building?" (Yes = recruit for the mock test.)

## CA: 7 questions (A4, A7, A8, IMS, closure, R2 open points)

1. "Tell me about last month's 14th–20th. Which client took longest, and why?"
2. "Last time a supplier's record didn't match: who chased it, and how did it end? Roughly how much was stuck across your clients?" → **If < ₹5,000/client/month typical, lead with time saved, not money recovered.**
3. "When did you last reject or keep pending a record in IMS? What made you decide?" → **If never, the "before the 14th" nudge is new value; if often, it's table stakes.**
4. "If bills arrived sorted and checked, how many more clients could you take? What would you pay per client per month?" (3.1's own question) → **If < ₹300 or "no", rethink who pays (owner tier / munim).** Also ask: "What would you **never** let a tool do?"
5. **Closure:** "Today, **who** chases a supplier whose bill is missing: you, your staff or the owner? By phone, WhatsApp or email? **How do you know it's fixed?** Do you check the next 2B, or wait for the owner to tell you?" → **If nobody checks, closure verification is the differentiator (R7). If the CA already tracks it in a sheet, our value is doing it automatically and in the owner's language.** Also: "Do you chase **before the 11th** or only after the 2B on the 14th?"
6. **R2 open points (ask as a quick check, note the answer and any source they name):**
   a. Interest rate actually applied on wrongly availed **and utilised** credit under s.50(3): 18% or 24%?
   b. The 180-day rule: is day 1 the invoice date or the day after? Is the reversal made in the 3B for the month after day 180 (for a 5 Nov 2026 bill, the May 2027 3B due 20 Jun 2027)?
   c. Rule 47A: is the self-invoice for reverse-charge purchases from unregistered suppliers due within **30 days**, and do clients actually issue it?
7. "Which software do you use for 2B matching: Tally, ERPNext or something else?" → decides production connector #1 (R7).

## Tally (fill in during the call; counts only)

| Question | Owner 1 | Owner 2 | Owner 3 | **Count** | Threshold that changes design |
|---|---|---|---|---|---|
| Q1 Regular scheme? (Y/N) · Monthly? (M/Q) | | | | Y: __ / M: __ | Composition ≥2 → rebalance value; QRMP ≥2 → quarterly default |
| Q2 Bills on WhatsApp already? (Y/N) | | | | __ | ≥2 Y → owner-forward capture; else munim batch capture |
| Q3 Recent mismatch story? (Y/N) · ₹ amount | | | | Y: __ · ₹__ | <2 Y or <₹2k → reframe hero moment |
| Q4 Would send message in own name? (Y/edit/N) | | | | Y+edit: __ | ≥2 N → call-script mode |
| Q5 Uses business voice notes? (Y/N) · Says amounts aloud? (Y/N) | | | | __ / __ | <2 Y → listen-first voice |
| CA: hours on sorting/chasing per 10 clients | | | | __ h | <10 h → lead with accuracy, not capacity |
| CA: ₹ stuck per client per month | | | | ₹__ | <₹5k → time > money story |
| CA: price per client/month | | | | ₹__ | <₹300 → revisit pricing |
| CA: who chases / checks next 2B? (owner/CA/nobody · Y/N) | | | | __ / __ | Nobody checks → closure is the lead message |
| CA: s.50(3) rate · 180-day day 1 · r.47A 30 days | | | | __ · __ · __ | Update R2 §9.4 and the checklist |

**One quote per call** (exact words, Tamil fine): ____________________________________________
