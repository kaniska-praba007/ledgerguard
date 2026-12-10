/**
 * Supplier chase messages, sent by the owner from his own WhatsApp (click-to-chat, pre-filled).
 * LedgerGuard never messages suppliers (R8 §4.3).
 *
 * First chase: R9 §4.1 drafts, verbatim. Second reminder: same message, warmer, for the
 * December GSTR-1 by 11 Jan (R9 §4.1 "Second chase"), drafted 10 Dec 2026.
 * When wired, these come from the supplier-chase agent's draft (a Decision Card with
 * DRAFT_SUPPLIER_QUERY), still approved and sent by the owner.
 */
import type { Lang } from "@/lib/story/types";

export type ChaseRound = "first" | "second";

// The English fact line goes on every message, whatever the language, so the supplier's
// accountant can act on it (R8 §4.2). Bill facts from hosur-013; buyer GSTIN from the manifest.
const FACT_LINE: Record<ChaseRound, string> = {
  first:
    "Bill 0457 · 03-11-2026 · ₹59,000 (IGST ₹9,000) · Buyer GSTIN 33EXNLE3604R2ZA · Please include in your Nov GSTR-1 by Fri 11 Dec.",
  second:
    "Bill 0457 · 03-11-2026 · ₹59,000 (IGST ₹9,000) · Buyer GSTIN 33EXNLE3604R2ZA · Please include in your Dec GSTR-1 by Mon 11 Jan.",
};

const BODY: Record<ChaseRound, Record<Lang, string>> = {
  first: {
    // NEEDS NATIVE REVIEW (R9 draft, Kannada)
    kn: "ನಮಸ್ಕಾರ, ನಾನು ಹೊಸೂರಿನ ಶ್ರೀ ಮುರುಗನ್ ಸ್ಟೋರ್ಸ್‌ನ ರಮೇಶ್. ನಿಮ್ಮ ಬಿಲ್ ನಂ. 0457 (03-11-2026, ₹59,000) ನಿಮ್ಮ GSTR-1 ನಲ್ಲಿ ಇನ್ನೂ ಬಂದಿಲ್ಲ. ದಯವಿಟ್ಟು ಶುಕ್ರವಾರ 11ನೇ ತಾರೀಖಿನೊಳಗೆ ಸೇರಿಸಿ. ಧನ್ಯವಾದಗಳು.",
    // NEEDS NATIVE REVIEW (R9 draft, Tamil)
    ta: "வணக்கம் சார், ஸ்ரீ முருகன் ஸ்டோர்ஸ், ஓசூர். உங்க பில் நம்பர் 0457 (03-11-2026, ₹59,000) உங்க GSTR-1-ல இன்னும் வரல. வெள்ளிக்கிழமை 11-ம் தேதிக்குள்ள சேர்த்துடுங்க. நன்றி.",
    // NEEDS NATIVE REVIEW (R9 draft, Hindi)
    hi: "नमस्ते, मैं होसूर के श्री मुरुगन स्टोर्स से रमेश। आपका बिल नं. 0457 (03-11-2026, ₹59,000) अभी आपके GSTR-1 में नहीं आया है। कृपया शुक्रवार 11 तारीख तक जोड़ दीजिए। धन्यवाद।",
    en: "Hello, this is Ramesh from Sri Murugan Stores, Hosur. Your bill no. 0457 (03-11-2026, ₹59,000) isn't in your GSTR-1 yet. Please include it by Friday 11th. Thank you.",
  },
  second: {
    // NEEDS NATIVE REVIEW (Kannada draft, 10 Dec 2026; "ಎರಡನೇ ನೆನಪು" from R9)
    kn: "ಎರಡನೇ ನೆನಪು. ನಮಸ್ಕಾರ, ನಾನು ಹೊಸೂರಿನ ಶ್ರೀ ಮುರುಗನ್ ಸ್ಟೋರ್ಸ್‌ನ ರಮೇಶ್. ನಿಮ್ಮ ಬಿಲ್ ನಂ. 0457 (03-11-2026, ₹59,000) ನವೆಂಬರ್ GSTR-1 ನಲ್ಲಿ ಬರಲಿಲ್ಲ. ದಯವಿಟ್ಟು ಡಿಸೆಂಬರ್ GSTR-1 ನಲ್ಲಿ ಸೋಮವಾರ ಜನವರಿ 11ರೊಳಗೆ ಸೇರಿಸಿ. ನಿಮ್ಮ ಸಹಾಯಕ್ಕೆ ಧನ್ಯವಾದಗಳು.",
    // NEEDS NATIVE REVIEW (Tamil draft, 10 Dec 2026; "இரண்டாவது நினைவூட்டல்" from R9)
    ta: "இரண்டாவது நினைவூட்டல். வணக்கம் சார், ஸ்ரீ முருகன் ஸ்டோர்ஸ், ஓசூர். உங்க பில் நம்பர் 0457 (03-11-2026, ₹59,000) நவம்பர் GSTR-1-ல வரல. டிசம்பர் GSTR-1-ல திங்கக்கிழமை ஜனவரி 11-க்குள்ள சேர்த்துடுங்க. உங்க உதவிக்கு நன்றி.",
    // NEEDS NATIVE REVIEW (Hindi draft, 10 Dec 2026)
    hi: "दूसरी याद-दहानी। नमस्ते, मैं होसूर के श्री मुरुगन स्टोर्स से रमेश। आपका बिल नं. 0457 (03-11-2026, ₹59,000) नवंबर के GSTR-1 में नहीं आया। कृपया दिसंबर के GSTR-1 में सोमवार 11 जनवरी तक जोड़ दीजिए। आपकी मदद के लिए धन्यवाद।",
    en: "Second reminder. Hello, this is Ramesh from Sri Murugan Stores, Hosur. Your bill no. 0457 (03-11-2026, ₹59,000) didn't make it into your November GSTR-1. Please include it in your December GSTR-1 by Monday 11 January. Thank you for your help.",
  },
};

export function supplierMessage(round: ChaseRound, lang: Lang): { body: string; factLine: string } {
  return { body: BODY[round][lang], factLine: FACT_LINE[round] };
}

/** The whole text that goes into WhatsApp's text box. */
export function supplierMessageText(round: ChaseRound, lang: Lang): string {
  const { body, factLine } = supplierMessage(round, lang);
  return `${body}\n\n${factLine}`;
}

/**
 * WhatsApp click-to-chat with the message pre-filled. No number: WhatsApp asks the owner to
 * pick the contact, so a test click can never reach a real person (decision 3, 10 Dec).
 */
export function whatsappLink(text: string, number: string | null = null): string {
  return `https://wa.me/${number ?? ""}?text=${encodeURIComponent(text)}`;
}
