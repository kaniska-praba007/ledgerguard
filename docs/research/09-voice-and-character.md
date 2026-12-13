# R9 · Voice and character

*LedgerGuard AI research, 9 Dec 2026. Labels: **FACT** (cited), **VENDOR CLAIM**, **ASSUMED**, **PROPOSAL**, **UNVERIFIED**. **All Tamil, Kannada and Hindi text here is my draft and must be checked by a native speaker before the mock.** Tanglish is intended where shown.*

---

## 1. Character (PROPOSAL)

**Name:** **கணக்கு காவல் · Kanakku Kaaval** ("the ledger's guard", a literal rendering of LedgerGuard).
- Kannada users: **ಲೆಕ್ಕ ಕಾವಲು · Lekka Kaavalu**.
- Hindi users: **हिसाब पहरेदार · Hisaab Pehredaar**.
- English (CA view): plain **LedgerGuard**.
- I avoided "Kanakkupillai" and "Munimji": both are job titles with caste or regional baggage. Kaaval is neutral, and it is what the product does.

**Who it is:** a trusted, experienced shop assistant who has kept the books for years. It is respectful, brief and calm, and it is on the owner's side against lost money, never against his supplier or his CA.

| It is | It is not |
|---|---|
| Money first, then the reason, in one sentence | A tax lecture |
| Sure about dates and arithmetic | Sure about eligibility ("your CA decides") |
| Polite about suppliers ("they haven't added it yet") | Accusing ("your supplier is cheating") |
| Honest about limits ("sample data", "machine-translated: please check") | Pretending to be live or official |
| Quiet when nothing is wrong | A daily digest |
| A little warm at month-end ("Accounts closed. Have a good Sunday.") | Jokey about money or penalties |

**Look and feel (for the mock):**
- A **khata page**: ruled paper, ₹ in a handwritten-style numeral face, and one red-ink line for "stuck".
- A rubber-stamp **"கணக்கு முடிஞ்சது ✓"** ("Accounts closed ✓") when the month closes.
- A small brass-lamp or lock glyph for "Kaaval".
- No mascot face, so it never feels childish to a 50-year-old trader. *(Updated in [S3-mascot](../plans/S3-mascot.md): Owner, Landing, Activity, and system states adopt the 2D checkmark-shield emblem and 7 restrained 3D poses; CA/bookkeeper `DeskShell` and `/s/[token]` keep only the small 2D emblem with no poses.)*

## 2. Voice rules (PROPOSAL)

1. **One line, then a choice.** For example: "₹9,000 is stuck on one bill. [Send] [Why?]".
2. **Say rupees the way the shop says them:** "ஒம்பதாயிரம்" (nine thousand), "ஒரு லட்சத்து இருபதாயிரம்" (one lakh twenty thousand). Show the digits on screen too; never speak an amount without showing it.
3. **Owner vocabulary maps to GST terms underneath:**
   - "your supplier's return" = GSTR-1
   - "the government's credit list" = GSTR-2B
   - "your credit" = ITC
   - "pay" = deposit challan

   The CA sees the real terms. "Why?" shows both.
4. **Dates as weekdays near the date:** "by Friday", not "by 11-12-2026"; both on screen.
5. **Never conclude eligibility.** Blocked categories are always "this may not be allowed. Your CA will check."
6. **Owner input can be Tanglish, Kannada-English or Hinglish.** We answer in the person's chosen language, keeping English nouns where the shop uses them (bill, return, GST, cement).
7. **Voice is two-way only where it earns it.** Voice output for the 3–4 monthly nudges; voice input for capture and one-word decisions. Amounts heard by voice **always** come back as a number to confirm (see §5 on accuracy).

## 3. Each person in their own language (your decision)

| Person | Language | Voice? | What they get from Kaaval |
|---|---|---|---|
| Owner (Ramesh) | Tamil (Tanglish input) | **Yes**: voice notes out; voice capture in | Nudges, khata page, decisions |
| Munim (Lakshmi) | Tamil UI, English GST terms | Optional | Task lists |
| CA (Prakash) | English | No | Passport, case log |
| Supplier | **Their own** (Kannada for the Bengaluru distributor) | No. **Text only, sent by the owner from his WhatsApp** | One message per case |

**Polished languages:** Tamil, Kannada, Hindi, English. Every template is human-checked.

**Best-effort languages:**
- Machine-translated messages carry the visible label **"இயந்திர மொழிபெயர்ப்பு: அனுப்பும் முன் சரிபாருங்க"** ("machine-translated: please check before sending").
- The message always includes the **English fact line**.
- Voice is offered only where a speech service supports the language (§6).

## 4. Message templates (drafts; native check required)

### 4.1 Supplier chase (sent by the owner from his own WhatsApp; click-to-chat, pre-filled)

Every version ends with the same **English fact line**:
`Bill 0457 · 03-11-2026 · ₹59,000 (IGST ₹9,000) · Buyer GSTIN 33XXXXXXXXXXXZX · Please include in your Nov GSTR-1 by Fri 11 Dec.`

| Language | Message |
|---|---|
| **Kannada** (demo) | ನಮಸ್ಕಾರ, ನಾನು ಹೊಸೂರಿನ ಶ್ರೀ ಮುರುಗನ್ ಸ್ಟೋರ್ಸ್‌ನ ರಮೇಶ್. ನಿಮ್ಮ ಬಿಲ್ ನಂ. 0457 (03-11-2026, ₹59,000) ನಿಮ್ಮ GSTR-1 ನಲ್ಲಿ ಇನ್ನೂ ಬಂದಿಲ್ಲ. ದಯವಿಟ್ಟು ಶುಕ್ರವಾರ 11ನೇ ತಾರೀಖಿನೊಳಗೆ ಸೇರಿಸಿ. ಧನ್ಯವಾದಗಳು. |
| **Tamil** | வணக்கம் சார், ஸ்ரீ முருகன் ஸ்டோர்ஸ், ஓசூர். உங்க பில் நம்பர் 0457 (03-11-2026, ₹59,000) உங்க GSTR-1-ல இன்னும் வரல. வெள்ளிக்கிழமை 11-ம் தேதிக்குள்ள சேர்த்துடுங்க. நன்றி. |
| **Hindi** | नमस्ते, मैं होसूर के श्री मुरुगन स्टोर्स से रमेश। आपका बिल नं. 0457 (03-11-2026, ₹59,000) अभी आपके GSTR-1 में नहीं आया है। कृपया शुक्रवार 11 तारीख तक जोड़ दीजिए। धन्यवाद। |
| **English** | Hello, this is Ramesh from Sri Murugan Stores, Hosur. Your bill no. 0457 (03-11-2026, ₹59,000) isn't in your GSTR-1 yet. Please include it by Friday 11th. Thank you. |

**What Ramesh sees before tapping (Tamil gloss):** *"இந்த மெசேஜ் கன்னடத்துல போகும்: 'உங்க பில் 0457 இன்னும் ரிட்டர்ன்ல வரல, வெள்ளிக்குள்ள சேர்த்துடுங்க.' நீங்களே அனுப்புவீங்க."* ("This message goes in Kannada: 'Your bill 0457 isn't in your return yet; please add it by Friday.' You send it yourself.")

**Second chase (9 Jan):** the same message, with "December GSTR-1 by 11 Jan" and "இரண்டாவது நினைவூட்டல்" / "ಎರಡನೇ ನೆನಪು" (second reminder). The tone gets warmer, not sharper.

### 4.2 Owner nudges (Tamil; voice + text)
| Moment | Line |
|---|---|
| 9th chase | ₹9,000 உங்க பணம் ஒரு பில்லுல மாட்டியிருக்கு. பெங்களூரு பெயிண்ட் சப்ளையர் வெள்ளிக்குள்ள சேர்த்தா, இந்த மாசம் ₹9,000 குறைவா கட்டலாம். ("₹9,000 of your money is stuck on one bill. If the Bengaluru paint supplier adds it by Friday, you pay ₹9,000 less this month.") |
| Unknown record | யாரோ உங்க GST நம்பர்ல ₹7,200 வரி பில் போட்டிருக்காங்க. நீங்க வாங்கினீங்களா? ("Someone has put a bill with ₹7,200 tax on your GST number. Did you buy this?") |
| 14th khata | இந்த மாசம்: வரி ₹90,600. கிரெடிட் ₹59,000. மாட்டியது ₹9,000, ஜனவரில திரும்ப வரும். கட்ட வேண்டியது ₹31,600, ஞாயிறுக்குள்ள. ("This month: tax ₹90,600. Credit ₹59,000. Stuck ₹9,000, comes back in January. To pay ₹31,600, by Sunday.") |
| Deposit | ₹31,600 ஞாயிறுக்குள்ள கட்டுங்க. ரிட்டர்ன் லேட் ஆனாலும் வட்டி ₹0. ("Pay ₹31,600 by Sunday. Even if the return is late, interest is ₹0.") |
| Month closed | கணக்கு முடிஞ்சது. இந்த மாசம் உங்க நேரம் 11 நிமிஷம் தான். நல்ல ஞாயிறு! ("Accounts closed. Only 11 minutes of your time this month. Have a good Sunday!") |
| Closure | ₹9,000 கிரெடிட் திரும்ப வந்தது. பெங்களூரு சப்ளையர் சரி பண்ணிட்டாங்க. ("₹9,000 credit is back. The Bengaluru supplier fixed it.") |

### 4.3 Voice input the capture must handle (Tanglish examples; ASSUMED speech patterns)
- *"Krishnagiri dealer-kitta irundhu 120 bag cement vandhuchu, bill 5th date"* ("120 bags of cement came from the Krishnagiri dealer, bill dated the 5th") → supplier, item, quantity, date. The **amount comes from the bill photo**, not from voice.
- *"Andha hotel bill-la 64 illa, 46 thousand"* ("On that hotel bill it's not 64, it's 46 thousand") → a correction to the last sale, read back as "₹46,000 (not ₹64,000)? ✓".
- *"Send pannu"* / *"Venaam"* / *"CA-kitta kelu"* ("Send it" / "Don't" / "Ask the CA") → decisions.

## 5. Signature moments (3–5 for the mock brief)

1. **The 9th: "₹9,000, one bill, one tap."** The chase card leads into Ramesh's own WhatsApp, which opens with the Kannada message already typed. *This is the differentiator: nobody else times the chase to the 11th or writes in the supplier's language.*
2. **"Someone used your number."** A record Ramesh never bought is caught before the 14th, when silence would mean acceptance.
3. **The khata page on the 14th.** Four numbers in his language; the red line for "stuck" says *when* it comes back.
4. **The stamp: "கணக்கு முடிஞ்சது ✓, 11 minutes this month."** The relief moment.
5. **14 Jan: "₹9,000 கிரெடிட் திரும்ப வந்தது ✓" ("₹9,000 credit is back ✓"; subline "You pay ₹9,000 less in January").** The closure, proved from the government's record, with one line of history.

## 6. Speech services: Indian-language support (FACT unless marked)

This is what current services state for **speech-to-text (STT)**, **text-to-speech (TTS)** and **code-mixed speech**. This is a data-source survey, not a vendor choice.

| Service | STT languages | TTS languages | Code-mixed speech | Source |
|---|---|---|---|---|
| **Sarvam AI: Saaras (STT), Bulbul (TTS)** | **22 Indian languages + English** (Saaras v3; docs now point to v4 with the same 22), with automatic language detection. The older Saarika model (11 languages) is deprecated | Bulbul v3: **11**, i.e. Hindi, Bengali, **Tamil**, Telugu, Gujarati, **Kannada**, Malayalam, Marathi, Punjabi, Odia, English (Indian). The v4-flash page lists fewer voices (UNVERIFIED which) | **Yes, explicitly.** A "codemix" output mode keeps English words in Latin script and Indic words in native script; it is said to handle mid-sentence switches. ~19% WER on IndicVoices (**VENDOR CLAIM**) | [Saaras docs](https://docs.sarvam.ai/api/getting-started/models/saaras), [Saaras v3 blog](https://sarvam.ai/blogs/asr), [Saarika docs](https://docs.sarvam.ai/api/getting-started/models/saarika), [Bulbul docs](https://docs.sarvam.ai/api/getting-started/models/bulbul), [Business Standard](https://business-standard.com/technology/tech-news/saaras-v3-beats-gemini-gpt-4o-on-indian-speech-benchmarks-says-sarvam-ai-126021200384_1.html) |
| **Bhashini (Govt of India)** | "Supports **voice in 22 languages** and text services in 36" (PIB, Feb 2026). Per-language ASR/TTS quality not published (UNVERIFIED) | Same 22 claimed | Not stated (UNVERIFIED) | [PIB, Feb 2026](https://static.pib.gov.in/WriteReadData/specificdocs/documents/2026/feb/doc202629784101.pdf); [Lok Sabha answer](https://eparlib.sansad.in/bitstream/123456789/3021754/1/AU1604_j6HJy8.pdf) |
| **AI4Bharat (open models)** | IndicASR/IndicConformer: "first ASR model to support all the **22** languages" of the 8th Schedule (ACL 2024) | Indic Parler-TTS: ~20 Indic + English, incl. Tamil, Kannada, Hindi (model cards conflict on the count). IndicF5: **11** incl. Tamil, Kannada, Hindi | Not stated (UNVERIFIED) | [ACL 2024](https://aclanthology.org/2024.findings-acl.639.pdf), [Indic Parler-TTS](https://huggingface.co/ai4bharat/indic-parler-tts), [IndicF5](https://huggingface.co/ai4bharat/IndicF5) |
| **Google Cloud** | Chirp 3 lists **ta-IN and kn-IN** (marked Preview in some doc versions) and hi-IN | Chirp 3 HD voices list **ta-IN, kn-IN** | Not stated for Indic (UNVERIFIED) | [Chirp 3 STT](https://docs.cloud.google.com/speech-to-text/docs/models/chirp-3), [STT languages](https://docs.cloud.google.com/speech-to-text/docs/languages), [Chirp 3 HD TTS](https://docs.cloud.google.com/text-to-speech/docs/chirp3-hd) |
| **Microsoft Azure Speech** | ta-IN and kn-IN rows not confirmed in what we could read (UNVERIFIED) | Neural voices ta-IN (Pallavi, Valluvar) and kn-IN (Sapna, Gagan) announced 2020–22; current availability UNVERIFIED | Not stated (UNVERIFIED) | [Language support](https://learn.microsoft.com/azure/ai-services/speech-service/language-support), [2020 post](https://techcommunity.microsoft.com/t5/azure-ai/azure-neural-text-to-speech-updates-51-new-voices-added-to-the/ba-p/1988418), [2022 post](https://techcommunity.microsoft.com/t5/azure-ai-blog/azure-cognitive-services-releases-new-languages-and-voices-for/ba-p/3177458) |
| **Amazon** | Transcribe lists **ta-IN and kn-IN, batch only** (no streaming), per the docs table | Polly: Hindi and Indian English only; **no Tamil or Kannada voice** (third-party post: UNVERIFIED) | Not stated | [Transcribe languages](https://docs.aws.amazon.com/transcribe/latest/dg/supported-languages.html), [AWS Builder post](https://builder.aws.com/content/3LlHcs5V2wrtKu7qoCy6JN4UPIL/indian-language-ai-on-aws-in-what-works-whats-not) |

**Code-mixed (Tanglish) accuracy: the honest picture.**
- **No public 2025–26 Tanglish benchmark was found.**
- A 2020 study reports **56–68% WER** on Tamil–English code-switched test sets ([arXiv 2006.05257](https://arxiv.org/pdf/2006.05257)).
- A 2025 Hinglish corpus paper cites a **30–50% relative WER increase** on code-switched vs monolingual speech ([HiACC](https://www.ncbi.nlm.nih.gov/pmc/articles/PMC12329218/)).
- Only Sarvam *claims* explicit code-mix handling, and its accuracy figure is vendor-reported on a general benchmark, not a Tanglish one.

**What this means for the product (PROPOSAL):**
1. **Tamil, Kannada, Hindi and English are covered for both STT and TTS by at least three services each** (Sarvam, Google, the AI4Bharat models, and Bhashini's claim). The polished-four decision is safe.
2. **Best-effort languages:** voice in all 22 Scheduled languages is *claimed* (Sarvam STT, Bhashini, AI4Bharat). TTS coverage is narrower (about 11 on Sarvam and IndicF5). Offer voice output only where TTS exists, and text elsewhere.
3. **Never trust a spoken amount.** Amounts come from the bill photo or are shown back as digits for a tap. Voice is for *who, what and when*, and for one-word decisions.
4. **Test Tanglish on day 1 of the build** with 20 recorded shop phrases (§4.3 style). If the word error rate looks bad, switch to listen-first (we speak, they tap), which call script Q5 may tell us anyway.

## 7. WhatsApp hand-off: what the character can and can't do (FACT → PROPOSAL)
- The click-to-chat link pre-fills the text, but **the owner must press send** ([WhatsApp FAQ](https://faq.whatsapp.com/5913398998672934/)).
- So the character's last words before the hand-off are *"நீங்களே அனுப்புங்க"* ("you send it yourself").
- It never claims "sent". It claims "fixed" only when the government record shows it.
- The owner's own conversation with Kaaval stays **business-specific** (bills and GST), within WhatsApp's ban on general-purpose AI assistants from 15 Jan 2026 (R6).
