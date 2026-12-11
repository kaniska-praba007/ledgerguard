# Demo storyboard (3 minutes)

The demo video for Tech4Bharat 2026, problem 3.1. Every screen in it must work on the live API by Monday 14 Dec, 12:00. Anything not in this storyboard is lower priority until the video is recorded.

**Story:** one month in the life of Ramesh, owner of Sri Murugan Stores & Hardwares, Hosur (sample data). The month is November 2026. The return is due 20 Dec.

**Cast (sample data):**

| Person | Role | Device | Language |
|---|---|---|---|
| Ramesh | Owner | Phone (web and Telegram) | Tamil |
| Lakshmi | Bookkeeper | — (not on screen) | Tamil |
| Prakash | CA | Laptop | English |
| Nandi Paint Distributors | Supplier (bill 0457) | Phone (supplier page) | Kannada |

**The three pillars, and where each shows:**

| Pillar | Scenes |
|---|---|
| Agentic | 3, 5, 7, 9 |
| Compliance | 4, 6, 9 |
| Usability (four languages, phone first, Telegram) | 2, 3, 4, 8 |

## Before recording

1. Reset the demo: `just demo-load C:/dev/ledgerguard/.env.demo`.
2. Keep-warm on, and open the API once so Render is awake.
3. Phone: web app in Tamil, logged in as Ramesh; Telegram linked as Ramesh (fresh link after the reset). Laptop: web app in English as Prakash.
4. Check on the live app before recording:
   - 14 Dec shows ₹90,600 / ₹59,000 / ₹9,000 / ₹31,600;
   - 14 Jan shows S-231 matched by itself;
   - whether 14 Jan shows bill 0457 verified ("₹9,000 credit is back"). If it does, use it in scene 7; if not, skip that line.
5. Tamil model text: if Saturday's native review passed and `ta` is in `AGENT_LIVE_DRAFT_LANGS`, scene 8 can be in Tamil. Otherwise run scene 8 in English and say so.
6. Screen recording: phone mirrored to the laptop (scrcpy or similar), 1080p, Telegram and web side by side where noted.
7. Record each scene as its own take. Keep one full backup take on the Vercel preview.

## The script

| # | Time | Scene | Screen | What happens | Voice-over (English; Tamil subtitles) | Needs |
|---|---|---|---|---|---|---|
| 1 | 0:00–0:15 | The problem | Title card, then Ramesh's khata | Ramesh's month at a glance: ₹9,000 is stuck | "Ramesh runs a hardware shop in Hosur. This month, ₹9,000 of his GST credit is stuck, because one supplier hasn't filed. Finding that out usually takes his bookkeeper days." | F-02 |
| 2 | 0:15–0:35 | A bill, by phone | Telegram | Ramesh sends a bill photo. Kaaval reads it and runs six checks. He sends it again: "already uploaded" | "He just sends the bill on Telegram. Kaaval reads it with AI, and the rules check it: GSTIN, arithmetic, tax type, rate, duplicates, missing fields." | Done (Telegram) |
| 3 | 0:35–1:00 | The chase (9 Dec) | Web, phone, Tamil | Step to 9 Dec. "What needs me" shows the chase for bill 0457. The draft is in Kannada for the supplier, with a Tamil line saying what it says. Ramesh approves; it opens his own WhatsApp | "Kaaval found the problem and drafted the message in the supplier's language. Nothing leaves without Ramesh's OK, and the app records who approved and when." | F-17, F-03, F-04 |
| 4 | 1:00–1:15 | The supplier answers | Supplier page, phone, Kannada | The supplier opens the link and taps "Added it". Back on Ramesh's case: "supplier says added", still open | "The supplier answers without an account. Their word is recorded as evidence, but the case only closes when the government record shows it." | F-08 |
| 5 | 1:15–1:35 | The 14th: the government list | Web, phone, Tamil | Step to 14 Dec. The numbers now say "based on the final government list". Two questions: is record T-212 bill S-212? (Ramesh: yes, and accepts the rule Kaaval offers.) Are these tiles for sale or the shop floor? (Shop floor: "held for the CA's decision".) | "On the 14th the government list arrives. Kaaval matches what it can, asks when it isn't sure, and offers to remember the answer." | F-17, F-03, F-04 |
| 6 | 1:35–1:55 | The CA decides | Web, laptop, English | Prakash opens the tiles bill: evidence, rule, amounts. He decides "not blocked" with a note. Ramesh's numbers change to ₹62,600 credit and ₹28,000 to pay. He also sees A-045: 28% charged on cement, 18% in the rate list (CGST notification 9/2025) | "The app never decides whether credit is allowed. A named CA does, with the evidence and the rule's source in front of him." | F-10 |
| 7 | 1:55–2:10 | It learned | Web, phone, Tamil | Step to 14 Jan. S-231 matched by itself: "Done by me", with Undo and "Why?". (If 0457 is verified: "₹9,000 credit is back".) "What Kaaval did" shows every step with its autonomy level | "Next month, it doesn't ask again. It acts, shows its work, and anything it did on its own can be undone." | F-06 |
| 8 | 2:10–2:25 | Ask Kaaval | Telegram (or web) | "/ask how much do I pay this month?" gives an AI-written answer with the facts under it. "/ask can I claim this credit?" gets a polite refusal: ask your CA | "Ask it anything about your own books. Every figure comes from the records, not from the AI, and it won't give tax advice." | Done (Telegram); F-05 optional |
| 9 | 2:25–2:45 | Why you can trust it | Quick cuts: agents screen or `/api/agents`; conformance report; audit check; kill switch | Five agents and their limits. The same month on Lyzr and on our own runtime: identical decisions. One edited audit record caught at exactly that event. The kill switch: Kaaval pauses, the rules keep working | "Five agents, each with limits. Swap the orchestrator and every decision stays the same. Change one record and the audit chain shows where. One switch stops all AI, and the rules keep working." | F-15 or the API page; F-16 or the terminal (pre-recorded) |
| 10 | 2:45–3:00 | Close | Title card | Real vs simulated in one line; the production path | "Real engine, real AI, sample data. The path to production: GSP access, sign-in, WhatsApp. LedgerGuard: an agentic compliance network for India's micro-enterprises." | — |

## Screens the video needs (the Submission must-list)

| Issue | Screen | Scenes |
|---|---|---|
| F-01 | Swap foundation | all web scenes |
| F-17 | Demo date stepper | 3, 5, 7 |
| F-02 | Khata | 1, 6 |
| F-03 | What needs me | 3, 5 |
| F-04 | Approvals and send | 3, 5 |
| F-08 | Supplier page | 4 |
| F-10 | CA workspace (tiles decision, A-045, sign-off only) | 6 |
| F-06 | What Kaaval did | 7 |
| F-13 | Connections: the Connect Telegram card only (so judges can link the bot themselves) | judge path |
| F-18 | Go live | all |

Everything else is "Should": done only if every must is merged by Sunday 18:00.

## If something fails during recording

- **Web scene breaks:** record that scene on the Vercel preview. As a last resort, use mock mode and label it "mock" in the video.
- **Render is slow:** wait for it to wake, then retake. Never cut a loading screen into the video.
- **A model call falls back:** keep it. "Standard wording" is honest, and it shows the fallback working.

## Judge quick-start (for the README)

1. Open the web demo, choose Tamil or English, and step the dates: 9 Dec, 14 Dec, 14 Jan.
2. Connect Telegram from Connections, then send `/numbers`, `/needs`, `/why 0457`, and `/ask how much do I pay this month?`.
3. Send any bill photo or PDF. It's read and checked as a practice upload, and never changes the sample's numbers.
4. Try to break it: ask `/ask can I claim this credit?`, or try to make it ignore its instructions.
