/**
 * Supplier messages, sent by the owner from his own WhatsApp (click-to-chat, pre-filled).
 * LedgerGuard never messages suppliers (R8 §4.3).
 *
 * Chase, first round: R9 §4.1 drafts, verbatim. Chase, second round: same message, warmer,
 * for the December GSTR-1 by 11 Jan (R9 §4.1 "Second chase"), drafted 10 Dec 2026.
 * Rate mismatch: asks Kaveri for a corrected bill, drafted 10 Dec 2026. The 18% comes from a
 * rule pack still marked UNVERIFIED, so the message asks the supplier to check, it doesn't
 * assert the rate.
 * When wired, these come from the agent's draft (a Decision Card with DRAFT_SUPPLIER_QUERY),
 * still approved and sent by the owner.
 */
import type { Case, Lang } from "@/lib/story/types";

export type ChaseRound = 1 | 2;
export type MessageId = "chase-1" | "chase-2" | "rate-1";

/** Which draft a case uses for a round. Unknown records never message anyone. */
export function messageIdFor(c: Case, round: ChaseRound): MessageId | null {
  if (c.kind === "supplier_chase") return round === 1 ? "chase-1" : "chase-2";
  if (c.kind === "rate_mismatch") return "rate-1";
  return null;
}

// The English fact line goes on every message, whatever the language, so the supplier's
// accountant can act on it (R8 §4.2). Bill facts from the manifest (hosur-013, hosur-004).
const FACT_LINE: Record<MessageId, string> = {
  "chase-1":
    "Bill 0457 · 03-11-2026 · ₹59,000 (IGST ₹9,000) · Buyer GSTIN 33EXNLE3604R2ZA · Please include in your Nov GSTR-1 by Fri 11 Dec.",
  "chase-2":
    "Bill 0457 · 03-11-2026 · ₹59,000 (IGST ₹9,000) · Buyer GSTIN 33EXNLE3604R2ZA · Please include in your Dec GSTR-1 by Mon 11 Jan.",
  "rate-1":
    "Bill A-045 · 06-11-2026 · HSN 2523 (cement) · IGST charged at 28% on ₹27,703.50 · Our rate list shows 18% from 22-09-2025 · Buyer GSTIN 33EXNLE3604R2ZA · Please check and issue a corrected invoice or credit note if needed.",
};

const BODY: Record<MessageId, Record<Lang, string>> = {
  "chase-1": {
    // NEEDS NATIVE REVIEW (R9 draft, Kannada)
    kn: "ನಮಸ್ಕಾರ, ನಾನು ಹೊಸೂರಿನ ಶ್ರೀ ಮುರುಗನ್ ಸ್ಟೋರ್ಸ್‌ನ ರಮೇಶ್. ನಿಮ್ಮ ಬಿಲ್ ನಂ. 0457 (03-11-2026, ₹59,000) ನಿಮ್ಮ GSTR-1 ನಲ್ಲಿ ಇನ್ನೂ ಬಂದಿಲ್ಲ. ದಯವಿಟ್ಟು ಶುಕ್ರವಾರ 11ನೇ ತಾರೀಖಿನೊಳಗೆ ಸೇರಿಸಿ. ಧನ್ಯವಾದಗಳು.",
    // NEEDS NATIVE REVIEW (R9 draft, Tamil)
    ta: "வணக்கம் சார், ஸ்ரீ முருகன் ஸ்டோர்ஸ், ஓசூர். உங்க பில் நம்பர் 0457 (03-11-2026, ₹59,000) உங்க GSTR-1-ல இன்னும் வரல. வெள்ளிக்கிழமை 11-ம் தேதிக்குள்ள சேர்த்துடுங்க. நன்றி.",
    // NEEDS NATIVE REVIEW (R9 draft, Hindi)
    hi: "नमस्ते, मैं होसूर के श्री मुरुगन स्टोर्स से रमेश। आपका बिल नं. 0457 (03-11-2026, ₹59,000) अभी आपके GSTR-1 में नहीं आया है। कृपया शुक्रवार 11 तारीख तक जोड़ दीजिए। धन्यवाद।",
    en: "Hello, this is Ramesh from Sri Murugan Stores, Hosur. Your bill no. 0457 (03-11-2026, ₹59,000) isn't in your GSTR-1 yet. Please include it by Friday 11th. Thank you.",
  },
  "chase-2": {
    // NEEDS NATIVE REVIEW (Kannada draft, 10 Dec 2026; "ಎರಡನೇ ನೆನಪು" from R9)
    kn: "ಎರಡನೇ ನೆನಪು. ನಮಸ್ಕಾರ, ನಾನು ಹೊಸೂರಿನ ಶ್ರೀ ಮುರುಗನ್ ಸ್ಟೋರ್ಸ್‌ನ ರಮೇಶ್. ನಿಮ್ಮ ಬಿಲ್ ನಂ. 0457 (03-11-2026, ₹59,000) ನವೆಂಬರ್ GSTR-1 ನಲ್ಲಿ ಬರಲಿಲ್ಲ. ದಯವಿಟ್ಟು ಡಿಸೆಂಬರ್ GSTR-1 ನಲ್ಲಿ ಸೋಮವಾರ ಜನವರಿ 11ರೊಳಗೆ ಸೇರಿಸಿ. ನಿಮ್ಮ ಸಹಾಯಕ್ಕೆ ಧನ್ಯವಾದಗಳು.",
    // NEEDS NATIVE REVIEW (Tamil draft, 10 Dec 2026; "இரண்டாவது நினைவூட்டல்" from R9)
    ta: "இரண்டாவது நினைவூட்டல். வணக்கம் சார், ஸ்ரீ முருகன் ஸ்டோர்ஸ், ஓசூர். உங்க பில் நம்பர் 0457 (03-11-2026, ₹59,000) நவம்பர் GSTR-1-ல வரல. டிசம்பர் GSTR-1-ல திங்கக்கிழமை ஜனவரி 11-க்குள்ள சேர்த்துடுங்க. உங்க உதவிக்கு நன்றி.",
    // NEEDS NATIVE REVIEW (Hindi draft, 10 Dec 2026)
    hi: "दूसरी याद-दहानी। नमस्ते, मैं होसूर के श्री मुरुगन स्टोर्स से रमेश। आपका बिल नं. 0457 (03-11-2026, ₹59,000) नवंबर के GSTR-1 में नहीं आया। कृपया दिसंबर के GSTR-1 में सोमवार 11 जनवरी तक जोड़ दीजिए। आपकी मदद के लिए धन्यवाद।",
    en: "Second reminder. Hello, this is Ramesh from Sri Murugan Stores, Hosur. Your bill no. 0457 (03-11-2026, ₹59,000) didn't make it into your November GSTR-1. Please include it in your December GSTR-1 by Monday 11 January. Thank you for your help.",
  },
  "rate-1": {
    // NEEDS NATIVE REVIEW (Kannada draft, 10 Dec 2026)
    kn: "ನಮಸ್ಕಾರ, ನಾನು ಹೊಸೂರಿನ ಶ್ರೀ ಮುರುಗನ್ ಸ್ಟೋರ್ಸ್‌ನ ರಮೇಶ್. ನಿಮ್ಮ ಬಿಲ್ A-045 (06-11-2026) ನಲ್ಲಿ ಸಿಮೆಂಟ್‌ಗೆ 28% GST ಹಾಕಲಾಗಿದೆ. ನಮ್ಮ ದರ ಪಟ್ಟಿಯಲ್ಲಿ 22 ಸೆಪ್ಟೆಂಬರ್ 2025 ರಿಂದ 18% ಇದೆ. ದಯವಿಟ್ಟು ಪರಿಶೀಲಿಸಿ, ಅಗತ್ಯವಿದ್ದರೆ ಸರಿಪಡಿಸಿದ ಬಿಲ್ ಅಥವಾ ಕ್ರೆಡಿಟ್ ನೋಟ್ ಕಳುಹಿಸಿ. ಧನ್ಯವಾದಗಳು.",
    // NEEDS NATIVE REVIEW (Tamil draft, 10 Dec 2026)
    ta: "வணக்கம் சார், ஸ்ரீ முருகன் ஸ்டோர்ஸ், ஓசூர். உங்க பில் A-045 (06-11-2026)-ல சிமெண்ட்டுக்கு 28% GST போட்டிருக்கீங்க. எங்க ரேட் லிஸ்ட்ல 22 செப்டம்பர் 2025-ல இருந்து 18%. சரிபார்த்து, தேவைன்னா திருத்தின பில் இல்லன்னா கிரெடிட் நோட் அனுப்புங்க. நன்றி.",
    // NEEDS NATIVE REVIEW (Hindi draft, 10 Dec 2026)
    hi: "नमस्ते, मैं होसूर के श्री मुरुगन स्टोर्स से रमेश। आपके बिल A-045 (06-11-2026) में सीमेंट पर 28% GST लगा है। हमारी रेट लिस्ट में 22 सितंबर 2025 से 18% है। कृपया जाँच लें और ज़रूरत हो तो सही बिल या क्रेडिट नोट भेज दें। धन्यवाद।",
    en: "Hello, this is Ramesh from Sri Murugan Stores, Hosur. Your bill A-045 (06-11-2026) charges cement at 28% GST. Our rate list shows 18% from 22 September 2025. Please check, and send a corrected bill or credit note if needed. Thank you.",
  },
};

export function supplierMessage(id: MessageId, lang: Lang): { body: string; factLine: string } {
  return { body: BODY[id][lang], factLine: FACT_LINE[id] };
}

/** The whole text that goes into WhatsApp's text box. */
export function supplierMessageText(id: MessageId, lang: Lang): string {
  const { body, factLine } = supplierMessage(id, lang);
  return `${body}\n\n${factLine}`;
}

/**
 * WhatsApp click-to-chat with the message pre-filled. No number: WhatsApp asks the owner to
 * pick the contact, so a test click can never reach a real person (decision 3, 10 Dec).
 */
export function whatsappLink(text: string, number: string | null = null): string {
  return `https://wa.me/${number ?? ""}?text=${encodeURIComponent(text)}`;
}
