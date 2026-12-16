/**
 * Text for the landing page's simulated Telegram chat.
 *
 * Copied from the bot's own templates (backend/app/channels/texts.py) and the web's
 * "why" lines, so the preview says what the real bot says. The chat keeps its own
 * language (switched with /lang), separate from the page's locale.
 */
export type ChatLang = "en" | "ta" | "kn" | "hi";

export const CHAT_LANGS: { code: ChatLang; label: string }[] = [
  { code: "en", label: "English" },
  { code: "ta", label: "தமிழ்" },
  { code: "kn", label: "ಕನ್ನಡ" },
  { code: "hi", label: "हिन्दी" },
];

export const BOT_NAME = "LedgerGuard AI";
export const BOT_URL = "https://t.me/LedgerGuardAI_bot";

export interface ChatTexts {
  help: string;
  header: string;
  numbers: string;
  basis_estimate: string;
  send_chase: string;
  approve: string;
  skip: string;
  why: string;
  recorded: string;
  choose_lang: string;
  lang_set: string;
  nothing_needed: string;
  whyLines: string[];
}

export const CHAT_TEXTS: Record<ChatLang, ChatTexts> = {
  "en": {
    "help": "/numbers – this month's four numbers\n/needs – what needs you\n/bills – latest bills\n/why 0457 – why, for a bill (or /why 1 after /needs)\n/ask – ask about your records\n/lang – language\n/day 14 Dec – look at another date (this chat only)\n/stop – disconnect\n\nSend a voice note to ask Kaaval, or send a photo or PDF of a bill to add it. Sending it as a file reads better.",
    "header": "{business} · as of {date} · sample data",
    "numbers": "Month {period}\nTax collected on sales: {collected}\nCredit confirmed: {credit}\nCredit waiting: {stuck}\nTo pay by {pay_by}: {to_pay}\n{basis}",
    "basis_estimate": "Estimate: the final government list (GSTR-2B) is not in yet.",
    "send_chase": "A reminder to the supplier is ready. Approve it?",
    "approve": "Approve",
    "skip": "Skip",
    "why": "Why?",
    "recorded": "Recorded: {name}, {date} at {time}.",
    "choose_lang": "Choose a language:",
    "lang_set": "I will reply in English.",
    "nothing_needed": "Nothing needs you right now.",
    "whyLines": [
      "Bill {billNo} from {supplier} is not in GSTR-2B yet",
      "So it isn't on your government list yet",
      "Your {amount} credit waits"
    ]
  },
  "ta": {
    "help": "/numbers – இந்த மாதத்தின் நான்கு எண்கள்\n/needs – உங்கள் கவனம் தேவை\n/bills – சமீபத்திய பில்கள்\n/why 0457 – ஒரு பில் பற்றி ஏன் (அல்லது /needs பிறகு /why 1)\n/ask – உங்கள் பதிவுகள் பற்றிக் கேளுங்கள்\n/lang – மொழி\n/day 14 Dec – வேறு தேதியைப் பார்க்க (இந்த உரையாடலில் மட்டும்)\n/stop – துண்டிக்க\n\nகாவலிடம் கேட்க குரல் செய்தி அனுப்பவும், அல்லது பில்லைச் சேர்க்க அதன் புகைப்படம் அல்லது PDF அனுப்பவும். கோப்பாக அனுப்பினால் நன்றாகப் படிக்க முடியும்.",
    "header": "{business} · {date} நிலவரம் · மாதிரித் தரவு",
    "numbers": "மாதம் {period}\nவிற்பனையில் வசூலித்த வரி: {collected}\nஉறுதியான கிரெடிட்: {credit}\nகாத்திருக்கும் கிரெடிட்: {stuck}\n{pay_by}-க்குள் செலுத்த வேண்டியது: {to_pay}\n{basis}",
    "basis_estimate": "மதிப்பீடு: இறுதி அரசுப் பட்டியல் (GSTR-2B) இன்னும் வரவில்லை.",
    "send_chase": "சப்ளையருக்கு நினைவூட்டல் தயார். ஒப்புதல் அளிக்கவா?",
    "approve": "ஒப்புதல்",
    "skip": "தவிர்",
    "why": "ஏன்?",
    "recorded": "பதிவானது: {name}, {date}, {time}.",
    "choose_lang": "மொழியைத் தேர்ந்தெடுக்கவும்:",
    "lang_set": "இனி தமிழில் பதிலளிப்பேன்.",
    "nothing_needed": "இப்போது உங்கள் கவனம் தேவைப்படுவது எதுவும் இல்லை.",
    "whyLines": [
      "{supplier}-ன் பில் {billNo} இன்னும் GSTR-2B-ல் இல்லை",
      "அதனால இன்னும் உங்க அரசாங்க லிஸ்ட்ல இல்ல",
      "உங்க {amount} கிரெடிட் காத்திருக்கு"
    ]
  },
  "kn": {
    "help": "/numbers – ಈ ತಿಂಗಳ ನಾಲ್ಕು ಸಂಖ್ಯೆಗಳು\n/needs – ನೀವು ನೋಡಬೇಕಾದವು\n/bills – ಇತ್ತೀಚಿನ ಬಿಲ್‌ಗಳು\n/why 0457 – ಒಂದು ಬಿಲ್ ಬಗ್ಗೆ ಏಕೆ (ಅಥವಾ /needs ನಂತರ /why 1)\n/ask – ನಿಮ್ಮ ದಾಖಲೆಗಳ ಬಗ್ಗೆ ಕೇಳಿ\n/lang – ಭಾಷೆ\n/day 14 Dec – ಬೇರೆ ದಿನಾಂಕ ನೋಡಿ (ಈ ಚಾಟ್‌ಗೆ ಮಾತ್ರ)\n/stop – ಸಂಪರ್ಕ ಕಡಿತ\n\nಕಾವಲನ್ನು ಕೇಳಲು ಧ್ವನಿ ಸಂದೇಶ ಕಳುಹಿಸಿ, ಅಥವಾ ಬಿಲ್ ಸೇರಿಸಲು ಅದರ ಫೋಟೋ ಅಥವಾ PDF ಕಳುಹಿಸಿ. ಫೈಲ್ ಆಗಿ ಕಳುಹಿಸಿದರೆ ಚೆನ್ನಾಗಿ ಓದಬಹುದು.",
    "header": "{business} · {date} ರಂತೆ · ಮಾದರಿ ದತ್ತಾಂಶ",
    "numbers": "ತಿಂಗಳು {period}\nಮಾರಾಟದಲ್ಲಿ ಸಂಗ್ರಹಿಸಿದ ತೆರಿಗೆ: {collected}\nದೃಢಪಟ್ಟ ಕ್ರೆಡಿಟ್: {credit}\nಕಾಯುತ್ತಿರುವ ಕ್ರೆಡಿಟ್: {stuck}\n{pay_by} ಒಳಗೆ ಪಾವತಿಸಬೇಕಾದದ್ದು: {to_pay}\n{basis}",
    "basis_estimate": "ಅಂದಾಜು: ಅಂತಿಮ ಸರ್ಕಾರಿ ಪಟ್ಟಿ (GSTR-2B) ಇನ್ನೂ ಬಂದಿಲ್ಲ.",
    "send_chase": "ಪೂರೈಕೆದಾರರಿಗೆ ನೆನಪೋಲೆ ಸಿದ್ಧವಾಗಿದೆ. ಒಪ್ಪುತ್ತೀರಾ?",
    "approve": "ಒಪ್ಪಿಗೆ",
    "skip": "ಬಿಡಿ",
    "why": "ಏಕೆ?",
    "recorded": "ದಾಖಲಾಗಿದೆ: {name}, {date}, {time}.",
    "choose_lang": "ಭಾಷೆ ಆಯ್ಕೆಮಾಡಿ:",
    "lang_set": "ಇನ್ನು ಕನ್ನಡದಲ್ಲಿ ಉತ್ತರಿಸುತ್ತೇನೆ.",
    "nothing_needed": "ಈಗ ನೀವು ಮಾಡಬೇಕಾದದ್ದು ಏನೂ ಇಲ್ಲ.",
    "whyLines": [
      "{supplier} ಅವರ ಬಿಲ್ {billNo} ಇನ್ನೂ GSTR-2B ನಲ್ಲಿ ಇಲ್ಲ",
      "ಹಾಗಾಗಿ ಇನ್ನೂ ನಿಮ್ಮ ಸರ್ಕಾರಿ ಪಟ್ಟಿಯಲ್ಲಿ ಇಲ್ಲ",
      "ನಿಮ್ಮ {amount} ಕ್ರೆಡಿಟ್ ಕಾಯುತ್ತಿದೆ"
    ]
  },
  "hi": {
    "help": "/numbers – इस महीने की चार संख्याएँ\n/needs – आपके लिए काम\n/bills – हाल के बिल\n/why 0457 – किसी बिल का कारण (या /needs के बाद /why 1)\n/ask – अपने रिकॉर्ड के बारे में पूछें\n/lang – भाषा\n/day 14 Dec – दूसरी तारीख देखें (सिर्फ़ इस चैट में)\n/stop – अलग करें\n\nकावल से पूछने के लिए वॉइस संदेश भेजें, या बिल जोड़ने के लिए उसकी फ़ोटो या PDF भेजें। फ़ाइल के रूप में भेजें तो बेहतर पढ़ा जाता है।",
    "header": "{business} · {date} तक · नमूना डेटा",
    "numbers": "महीना {period}\nबिक्री पर लिया गया टैक्स: {collected}\nपक्का क्रेडिट: {credit}\nप्रतीक्षारत क्रेडिट: {stuck}\n{pay_by} तक देना है: {to_pay}\n{basis}",
    "basis_estimate": "अनुमान: अंतिम सरकारी सूची (GSTR-2B) अभी नहीं आई है।",
    "send_chase": "सप्लायर को याद दिलाने का संदेश तैयार है। मंज़ूर करें?",
    "approve": "मंज़ूर",
    "skip": "छोड़ें",
    "why": "क्यों?",
    "recorded": "दर्ज हुआ: {name}, {date}, {time}।",
    "choose_lang": "भाषा चुनें:",
    "lang_set": "अब मैं हिन्दी में जवाब दूँगा।",
    "nothing_needed": "अभी आपके लिए कोई काम नहीं है।",
    "whyLines": [
      "{supplier} का बिल {billNo} अभी GSTR-2B में नहीं",
      "इसलिए यह अभी आपकी सरकारी सूची में नहीं है",
      "आपका {amount} क्रेडिट रुका है"
    ]
  }
};

/** The sample shop on 9 Dec, as the live demo shows it after a reset. Synthetic. */
export const SAMPLE_DAY = {
  business: "Sri Murugan Stores & Hardwares",
  date: "9 Dec",
  period: "2026-11",
  collected: "₹90,600",
  credit: "₹59,000",
  stuck: "₹9,000",
  payBy: "20 Dec",
  toPay: "₹31,600",
  supplier: "Nandi Paint Distributors",
  billNo: "0457",
  owner: "Ramesh",
  time: "08:50",
  /** The reminder is written in the supplier's language (Kannada), whatever the chat language. */
  draft:
    "ನಮಸ್ಕಾರ, Sri Murugan Stores & Hardwares, Hosur ಇಂದ Ramesh. ನಿಮ್ಮ ಬಿಲ್ ನಂ. 0457 (3 Nov 2026, ₹59,000) ನಿಮ್ಮ GSTR-1 ನಲ್ಲಿ ಇನ್ನೂ ಬಂದಿಲ್ಲ. ದಯವಿಟ್ಟು 11 Dec 2026 ರೊಳಗೆ ಸೇರಿಸಿ. ಧನ್ಯವಾದಗಳು.",
} as const;

/** Fill {name} placeholders. */
export function fill(template: string, values: Record<string, string>): string {
  return template.replace(/\{(\w+)\}/g, (all, key: string) => values[key] ?? all);
}
