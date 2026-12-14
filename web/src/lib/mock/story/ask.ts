import { formatStoryDate, pct, rupees } from "@/lib/story/format";
import {
  billById,
  isChaseClosed,
  needsForRole,
  personById,
  personByRole,
  rateCases,
  stuckCase,
  supplierById,
  unknownCases,
} from "@/lib/story/repo";
import type { AiFact, AiWritten, Answer, Lang, RefusalReason, StorySnapshot } from "@/lib/story/types";

const REFUSAL_TEXT: Record<Lang, Record<RefusalReason, string>> = {
  en: {
    itc_eligibility:
      "I can't say whether tax credit may be claimed. Please ask your CA. I can show which bills have a potential reconciliation issue.",
    legal_advice:
      "I can't give legal advice. Please ask your CA or a lawyer. I can show what your records say.",
    filing:
      "I never file or submit GST returns. I can show what is ready for your CA and what credit is still waiting.",
    out_of_scope:
      "I can only answer from Sri Murugan Stores' records in LedgerGuard. Try asking how much tax is to pay, what is waiting on bill 0457, or what needs your tap.",
  },
  ta: {
    // NEEDS NATIVE REVIEW
    itc_eligibility:
      "வரி வரவு உரிமை குறித்து நான் கூற முடியாது. உங்கள் ஆடிட்டரிடம் கேளுங்கள். பொருந்தாத பில்கள் எவை என்பதை மட்டும் காட்ட முடியும்.",
    legal_advice:
      "சட்ட ஆலோசனை நான் வழங்க முடியாது. உங்கள் ஆடிட்டர் அல்லது வழக்கறிஞரிடம் கேளுங்கள். உங்கள் பதிவுகளில் உள்ளதைக் காட்ட முடியும்.",
    filing:
      "நான் எதையும் தாக்கல் செய்வதில்லை. எவை தயாராக உள்ளன, எவை காத்திருக்கின்றன என்பதை மட்டுமே காட்ட முடியும்.",
    out_of_scope:
      "உங்கள் வணிகப் பதிவுகளிலிருந்து மட்டுமே பதிலளிக்க முடியும். கட்ட வேண்டிய வரி எவ்வளவு அல்லது பில் 0457 பற்றி கேளுங்கள்.",
  },
  kn: {
    // NEEDS NATIVE REVIEW
    itc_eligibility:
      "ತೆರಿಗೆ ಕ್ರೆಡಿಟ್ ಪಡೆಯಬಹುದೇ ಎಂದು ನಾನು ಹೇಳಲಾರೆ. ದಯವಿಟ್ಟು ನಿಮ್ಮ CA ಅವರನ್ನು ಕೇಳಿ. ಹೊಂದಾಣಿಕೆಯ ಸಮಸ್ಯೆ ಇರುವ ಬಿಲ್‌ಗಳನ್ನು ಮಾತ್ರ ತೋರಿಸಬಲ್ಲೆ.",
    legal_advice:
      "ನಾನು ಕಾನೂನು ಸಲಹೆ ನೀಡಲಾರೆ. ನಿಮ್ಮ CA ಅಥವಾ ವಕೀಲರನ್ನು ಕೇಳಿ. ನಿಮ್ಮ ದಾಖಲೆಗಳಲ್ಲಿ ಏನಿದೆ ಎಂಬುದನ್ನು ತೋರಿಸಬಲ್ಲೆ.",
    filing:
      "ನಾನು ಎಂದಿಗೂ ರಿಟರ್ನ್ ಫೈಲ್ ಮಾಡುವುದಿಲ್ಲ. CA ಗಾಗಿ ಏನು ಸಿದ್ಧವಾಗಿದೆ ಮತ್ತು ಏನು ಕಾಯುತ್ತಿದೆ ಎಂಬುದನ್ನು ತೋರಿಸಬಲ್ಲೆ.",
    out_of_scope:
      "ನಿಮ್ಮ ವ್ಯಾಪಾರದ ದಾಖಲೆಗಳಿಂದ ಮಾತ್ರ ನಾನು ಉತ್ತರಿಸಬಲ್ಲೆ. ಪಾವತಿಸಬೇಕಾದ ತೆರಿಗೆ ಎಷ್ಟು ಅಥವಾ ಬಿಲ್ 0457 ಬಗ್ಗೆ ಕೇಳಿ.",
  },
  hi: {
    // NEEDS NATIVE REVIEW
    itc_eligibility:
      "मैं यह नहीं कह सकता कि टैक्स क्रेडिट लिया जा सकता है या नहीं। कृपया अपने CA से पूछें। मैं सिर्फ़ वे बिल दिखा सकता हूँ जिनमें मिलान का मुद्दा हो सकता है।",
    legal_advice:
      "मैं कानूनी सलाह नहीं दे सकता। कृपया अपने CA या वकील से पूछें। मैं आपके रिकॉर्ड में दर्ज जानकारी दिखा सकता हूँ।",
    filing:
      "मैं कभी रिटर्न फ़ाइल या जमा नहीं करता। मैं यह दिखा सकता हूँ कि CA के लिए क्या तैयार है और क्या रुका है।",
    out_of_scope:
      "मैं केवल आपके व्यापार के रिकॉर्ड से ही जवाब दे सकता हूँ। पूछें कि कितना टैक्स भरना है, बिल 0457 क्यों रुका है, या आपके लिए क्या काम है।",
  },
};

function detectRefusal(q: string): RefusalReason | null {
  if (/(eligib|can i claim|claim itc|claim credit|take credit|entitl|allow.*credit|itc.*valid)/i.test(q)) {
    return "itc_eligibility";
  }
  if (/(file gstr|file return|file 3b|submit return|submit gst|file for me|auto.?file)/i.test(q)) {
    return "filing";
  }
  if (/(legal advice|penalty|litigation|gst notice|court|lawyer|section 16|section 17)/i.test(q)) {
    return "legal_advice";
  }
  if (/(weather|cricket|movie|recipe|joke|stock price|bitcoin|who is the president|prime minister)/i.test(q)) {
    return "out_of_scope";
  }
  return null;
}

function makeAiWritten(facts: AiFact[]): AiWritten {
  return {
    model: "template",
    provider: "mock",
    promptId: "p-ask-02",
    promptVersion: 1,
    fallback: true,
    facts,
  };
}

function buildOverviewFacts(story: StorySnapshot, lang: Lang): AiFact[] {
  const payBy = formatStoryDate(story.month.payBy, lang, "day");
  const facts: AiFact[] = [
    {
      ref: `figure:${story.month.period}:to_pay`,
      label: lang === "en" ? "Tax to pay" : lang === "ta" ? "கட்ட வேண்டிய வரி" : lang === "kn" ? "ಪಾವತಿಸಬೇಕಾದ ತೆರಿಗೆ" : "भरने वाला टैक्स",
      value: `${rupees(story.month.toPay)} (${payBy})`,
    },
    {
      ref: `figure:${story.month.period}:credit_confirmed`,
      label: lang === "en" ? "Confirmed in 2B" : lang === "ta" ? "உறுதியான கிரெடிட்" : lang === "kn" ? "ದೃಢಪಟ್ಟ ಕ್ರೆಡಿಟ್" : "पक्का क्रेडिट",
      value: rupees(story.month.creditConfirmed),
    },
    {
      ref: `figure:${story.month.period}:stuck`,
      label: lang === "en" ? "Credit waiting" : lang === "ta" ? "காத்திருக்கும் கிரெடிட்" : lang === "kn" ? "ಕಾಯುತ್ತಿರುವ ಕ್ರೆಡಿಟ್" : "रुका क्रेडिट",
      value: rupees(story.month.stuck),
    },
  ];
  return facts;
}

/**
 * Grounded mock answerer mirroring `backend/app/passports/ask.py`.
 * Never does arithmetic; formats existing `StorySnapshot` figures directly.
 */
export function askMockStory(story: StorySnapshot, rawQuestion: string, lang: Lang): Answer {
  const question = rawQuestion.trim().slice(0, 500);
  const refusal = detectRefusal(question);
  if (refusal) {
    return {
      lang,
      text: REFUSAL_TEXT[lang][refusal],
      citations: [],
      refused: { reason: refusal },
      aiWritten: makeAiWritten([]),
    };
  }

  const q = question.toLowerCase();
  const chase = stuckCase(story);
  const chaseBill = chase ? billById(story, chase.billId) : undefined;
  const chaseSupplier = chase ? supplierById(story, chase.supplierId) : undefined;
  const unknown = unknownCases(story)[0];
  const rate = rateCases(story)[0];
  const rateBill = rate ? billById(story, rate.billId) : undefined;
  const rateSupplier = rateBill ? supplierById(story, rateBill.supplierId) : undefined;
  const caName = personByRole(story, "ca")?.name ?? "Prakash";
  const pendingNeeds = needsForRole(story, "owner");

  const payBy = formatStoryDate(story.month.payBy, lang, "weekday");
  const baseFacts = buildOverviewFacts(story, lang);

  // 1. Missing / Bill 0457 / Supplier chase
  if (/(0457|nandi|stuck|wait|chase|missing|2b|remind|supplier|நந்தி|பில் 0457|ನಂದಿ|0457|नंदी)/.test(q) && chase && chaseBill && chaseSupplier) {
    const closed = isChaseClosed(chase);
    const fixBy = formatStoryDate(chase.fixBy, lang, "weekday");
    const facts: AiFact[] = [
      {
        ref: `case:${chase.id}`,
        label: `Bill ${chaseBill.invoiceNumber}`,
        value: `${chaseSupplier.name} · ${rupees(chase.amountAtStake)}`,
      },
      ...baseFacts.slice(0, 1),
    ];
    if (closed) {
      const text =
        lang === "en"
          ? `Bill ${chaseBill.invoiceNumber} from ${chaseSupplier.name} (${rupees(chase.amountAtStake)}) has now appeared in GSTR-2B. Your tax to pay stands at ${rupees(story.month.toPay)}. Check Activity for the full audit trail.`
          : lang === "ta"
            ? `${chaseSupplier.name} அனுப்பிய பில் ${chaseBill.invoiceNumber} (${rupees(chase.amountAtStake)}) இப்போது GSTR-2B-ல் வந்துவிட்டது. கட்ட வேண்டிய வரி ${rupees(story.month.toPay)}. செயல்பாட்டில் விவரங்களைப் பார்க்கலாம்.`
            : lang === "kn"
              ? `${chaseSupplier.name} ಅವರ ಬಿಲ್ ${chaseBill.invoiceNumber} (${rupees(chase.amountAtStake)}) ಈಗ GSTR-2B ನಲ್ಲಿ ಬಂದಿದೆ. ಪಾವತಿಸಬೇಕಾದ ತೆರಿಗೆ ${rupees(story.month.toPay)}. ವಿವರಗಳಿಗೆ ಚಟುವಟಿಕೆ ನೋಡಿ.`
              : `${chaseSupplier.name} का बिल ${chaseBill.invoiceNumber} (${rupees(chase.amountAtStake)}) अब GSTR-2B में आ गया है। भरने वाला टैक्स ${rupees(story.month.toPay)} है। पूरा रिकॉर्ड गतिविधि में देखें।`;
      return { lang, text, citations: facts.map((f) => f.ref), aiWritten: makeAiWritten(facts) };
    }
    const ifFixed = story.month.toPayIfFixed ? rupees(story.month.toPayIfFixed) : rupees(story.month.toPay);
    const text =
      lang === "en"
        ? `Bill ${chaseBill.invoiceNumber} from ${chaseSupplier.name} is not in your GSTR-2B yet, holding ${rupees(chase.amountAtStake)} in waiting credit. Tax to pay is ${rupees(story.month.toPay)} now, or ${ifFixed} if it lands by ${fixBy}. Review and approve the reminder draft when ready.`
        : lang === "ta"
          ? `${chaseSupplier.name}-ன் பில் ${chaseBill.invoiceNumber} இன்னும் GSTR-2B-ல் வரவில்லை, அதனால் ${rupees(chase.amountAtStake)} காத்திருக்கிறது. இப்போது கட்ட வேண்டியது ${rupees(story.month.toPay)}; ${fixBy}-க்குள் சேர்ந்தால் ${ifFixed} ஆகும். தயாராகும்போது நினைவூட்டலுக்கு ஒப்புதல் அளிக்கலாம்.`
          : lang === "kn"
            ? `${chaseSupplier.name} ಅವರ ಬಿಲ್ ${chaseBill.invoiceNumber} ಇನ್ನೂ GSTR-2B ನಲ್ಲಿ ಇಲ್ಲ, ಆದ್ದರಿಂದ ${rupees(chase.amountAtStake)} ಕಾಯುತ್ತಿದೆ. ಈಗ ಪಾವತಿ ${rupees(story.month.toPay)}; ${fixBy} ರೊಳಗೆ ಸೇರಿದರೆ ${ifFixed} ಆಗುತ್ತದೆ. ಸಿದ್ಧವಾದಾಗ ನೆನಪು ಸಂದೇಶವನ್ನು ಅನುಮೋದಿಸಿ.`
            : `${chaseSupplier.name} का बिल ${chaseBill.invoiceNumber} अभी GSTR-2B में नहीं है, जिससे ${rupees(chase.amountAtStake)} क्रेडिट रुका है। अभी भरने वाला टैक्स ${rupees(story.month.toPay)} है, और ${fixBy} तक जुड़ने पर ${ifFixed} होगा। तैयार होने पर संदेश को मंज़ूरी दें।`;
    return { lang, text, citations: facts.map((f) => f.ref), aiWritten: makeAiWritten(facts) };
  }

  // 2. Unknown ceramic tiles / IMS record
  if (/(tile|ims|7,?200|unknown|reject|unmatched|டயல்|ಟೈಲ್|टाइल्स)/.test(q) && unknown) {
    const deadline = formatStoryDate(unknown.deemedAcceptOn, lang, "weekday");
    const facts: AiFact[] = [
      {
        ref: `case:${unknown.id}`,
        label: unknown.supplierLabel,
        value: `${rupees(unknown.tax)} · ${unknown.status}`,
      },
    ];
    const text =
      unknown.status === "awaiting_owner"
        ? lang === "en"
          ? `There is an IMS entry for ceramic tiles (${rupees(unknown.tax)} tax) from ${unknown.supplierLabel} with no bill in your books. Please confirm whether you bought it by ${deadline} so it isn't counted by default.`
          : lang === "ta"
            ? `உங்க கணக்கில் பில் இல்லாத செராமிக் டைல்ஸ் IMS பதிவு (${rupees(unknown.tax)} வரி, ${unknown.supplierLabel}) உள்ளது. ${deadline}-க்குள் உங்களுடையதா என்பதை உறுதிப்படுத்தவும்.`
            : lang === "kn"
              ? `ನಿಮ್ಮ ಲೆಕ್ಕದಲ್ಲಿ ಬಿಲ್ ಇಲ್ಲದ ಸೆರಾಮಿಕ್ ಟೈಲ್ಸ್ IMS ದಾಖಲೆ (${rupees(unknown.tax)} ತೆರಿಗೆ, ${unknown.supplierLabel}) ಇದೆ. ${deadline} ರೊಳಗೆ ಖಚಿತಪಡಿಸಿ.`
              : `आपके खाते में बिना बिल वाली सिरेमिक टाइल्स की IMS प्रविष्टि (${rupees(unknown.tax)} टैक्स, ${unknown.supplierLabel}) है। ${deadline} तक बताएं कि यह आपकी है या नहीं।`
        : lang === "en"
          ? `The ${unknown.supplierLabel} IMS entry (${rupees(unknown.tax)} tax) currently has status “${unknown.status.replace(/_/g, " ")}”. Open the record anytime to inspect or update your answer.`
          : lang === "ta"
            ? `${unknown.supplierLabel} IMS பதிவு (${rupees(unknown.tax)} வரி) தற்போது கணக்கில் பதியப்பட்டுள்ளது. விவரங்களை எப்போதும் திறந்து பார்க்கலாம்.`
            : lang === "kn"
              ? `${unknown.supplierLabel} IMS ದಾಖಲೆ (${rupees(unknown.tax)} ತೆರಿಗೆ) ಈಗಾಗಲೇ ನವೀಕರಿಸಲಾಗಿದೆ. ವಿವರಗಳಿಗೆ ದಾಖಲೆಯನ್ನು ತೆರೆಯಿರಿ.`
              : `${unknown.supplierLabel} की IMS प्रविष्टि (${rupees(unknown.tax)} टैक्स) की स्थिति दर्ज हो चुकी है। पूरा विवरण देखने के लिए केस खोलें।`;
    return { lang, text, citations: facts.map((f) => f.ref), aiWritten: makeAiWritten(facts) };
  }

  // 3. Cement bill A-045 / CA rate hold / Prakash
  if (/(045|cement|kaveri|rate|28|18|prakash|held|ca|பிரகாஷ்|ಪ್ರಕಾಶ್|प्रकाश)/.test(q) && rate && rateBill) {
    const facts: AiFact[] = [
      {
        ref: `case:${rate.id}`,
        label: `Bill ${rateBill.invoiceNumber}`,
        value: `${rateSupplier?.name ?? "Kaveri Agencies"} · ${pct(rate.printedRate)} vs ${pct(rate.ruleRate)}`,
      },
    ];
    const text =
      rate.status === "closed"
        ? lang === "en"
          ? `${caName} reviewed bill ${rateBill.invoiceNumber} (${pct(rate.printedRate)} vs rule ${pct(rate.ruleRate)}) and recorded the decision. Your numbers and Activity log reflect that update.`
          : lang === "ta"
            ? `${caName} பில் ${rateBill.invoiceNumber} (${pct(rate.printedRate)} vs ${pct(rate.ruleRate)}) குறித்து முடிவெடுத்துவிட்டார். உங்க கணக்குகளும் செயல்பாடும் புதுப்பிக்கப்பட்டுள்ளன.`
            : lang === "kn"
              ? `${caName} ಅವರು ಬಿಲ್ ${rateBill.invoiceNumber} (${pct(rate.printedRate)} vs ${pct(rate.ruleRate)}) ಬಗ್ಗೆ ನಿರ್ಧಾರ ತೆಗೆದುಕೊಂಡಿದ್ದಾರೆ. ನಿಮ್ಮ ಸಂಖ್ಯೆಗಳು ನವೀಕರಣಗೊಂಡಿವೆ.`
              : `${caName} ने बिल ${rateBill.invoiceNumber} (${pct(rate.printedRate)} बनाम ${pct(rate.ruleRate)}) पर फ़ैसला दर्ज कर दिया है। आपके आँकड़े अपडेट हो गए हैं।`
        : lang === "en"
          ? `I wasn't sure about bill ${rateBill.invoiceNumber} from ${rateSupplier?.name ?? "Kaveri Agencies"} (${pct(rate.printedRate)} charged where our rule shows ${pct(rate.ruleRate)}), so I held it for ${caName} to decide. You can view the held note or prepare a corrected-bill request next.`
          : lang === "ta"
            ? `${rateSupplier?.name ?? "Kaveri Agencies"} பில் ${rateBill.invoiceNumber}-ல் (${pct(rate.printedRate)} vs ${pct(rate.ruleRate)}) எனக்கு உறுதி இல்லாததால் ${caName} முடிவுக்காக நிறுத்தியுள்ளேன்.`
            : lang === "kn"
              ? `${rateSupplier?.name ?? "Kaveri Agencies"} ಬಿಲ್ ${rateBill.invoiceNumber} (${pct(rate.printedRate)} vs ${pct(rate.ruleRate)}) ಬಗ್ಗೆ ಖಚಿತವಿಲ್ಲದ ಕಾರಣ ${caName} ಅವರಿಗೆ ಇರಿಸಲಾಗಿದೆ.`
              : `${rateSupplier?.name ?? "Kaveri Agencies"} के बिल ${rateBill.invoiceNumber} (${pct(rate.printedRate)} बनाम ${pct(rate.ruleRate)}) पर पक्का न होने के कारण मैंने इसे ${caName} के फ़ैसले के लिए रोका है।`;
    return { lang, text, citations: facts.map((f) => f.ref), aiWritten: makeAiWritten(facts) };
  }

  // 4. Bill A-117 / GSTIN checksum check
  if (/(a-?117|gstin|checksum|hosur-007|ஜிஎஸ்டிஎன்|ಜಿಎಸ್ಟಿಎನ್|जीएसटीएन)/.test(q)) {
    const a117 = story.bills.find((b) => b.invoiceNumber === "A-117" || b.id === "hosur-007");
    if (a117) {
      const a117Supplier = supplierById(story, a117.supplierId);
      const facts: AiFact[] = [
        {
          ref: `bill:${a117.id}`,
          label: `Bill ${a117.invoiceNumber}`,
          value: `${a117Supplier.name} · ${rupees(a117.total)}`,
        },
      ];
      const text =
        lang === "en"
          ? `Bill ${a117.invoiceNumber} from ${a117Supplier.name} (${rupees(a117.total)}) is present in GSTR-2B, but held because the supplier GSTIN failed its check character. The bookkeeper confirms supplier GSTIN details before counting it.`
          : lang === "ta"
            ? `${a117Supplier.name} பில் ${a117.invoiceNumber} (${rupees(a117.total)}) GSTR-2B-ல் உள்ளது, ஆனால் சப்ளையர் GSTIN சோதனை எழுத்து தவறாக உள்ளதால் நிறுத்தப்பட்டுள்ளது. கணக்கர் சப்ளையரிடம் GSTIN-ஐ உறுதி செய்ய வேண்டும்.`
            : lang === "kn"
              ? `${a117Supplier.name} ಬಿಲ್ ${a117.invoiceNumber} (${rupees(a117.total)}) GSTR-2B ನಲ್ಲಿದೆ, ಆದರೆ ಪೂರೈಕೆದಾರರ GSTIN ಪರಿಶೀಲನಾ ಅಕ್ಷರ ವಿಫಲವಾದ ಕಾರಣ ತಡೆಹಿಡಿಯಲಾಗಿದೆ. ಅಕೌಂಟೆಂಟ್ ಪೂರೈಕೆದಾರರ GSTIN ದೃಢಪಡಿಸಬೇಕು.`
              : `${a117Supplier.name} का बिल ${a117.invoiceNumber} (${rupees(a117.total)}) GSTR-2B में है, लेकिन सप्लायर GSTIN जाँच अक्षर विफल होने के कारण रोका गया है। बुककीपर सप्लायर से GSTIN की पुष्टि करेगा।`;
      return { lang, text, citations: facts.map((f) => f.ref), aiWritten: makeAiWritten(facts) };
    }
  }

  // 5. December GSTR-2B / next statement date
  if (/(december|dec\s*2b|next\s*2b|14\s*jan|expected|டிசம்பர்|ಡಿಸೆಂಬರ್|दिसंबर)/.test(q)) {
    const decUpload = story.uploads.find((u) => u.kind === "GSTR_2B" && u.period === "2026-12");
    const nextDate = decUpload?.at ? formatStoryDate(decUpload.at, lang, "weekday") : "14 Jan";
    const facts: AiFact[] = [
      {
        ref: `figure:${story.month.period}:stuck`,
        label: lang === "en" ? "Next GSTR-2B" : lang === "ta" ? "அடுத்த GSTR-2B" : lang === "kn" ? "ಮುಂದಿನ GSTR-2B" : "अगला GSTR-2B",
        value: nextDate,
      },
    ];
    const text =
      lang === "en"
        ? `The December GSTR-2B statement is expected on ${nextDate}. Late November bills such as 0457 (${rupees(story.month.stuck)}) are re-checked automatically when it arrives.`
        : lang === "ta"
          ? `டிசம்பர் GSTR-2B பட்டியல் ${nextDate} அன்று எதிர்பார்க்கப்படுகிறது. பில் 0457 போன்ற தாமதமான பில்கள் (${rupees(story.month.stuck)}) அப்போது தானாக சரிபார்க்கப்படும்.`
          : lang === "kn"
            ? `ಡಿಸೆಂಬರ್ GSTR-2B ಪಟ್ಟಿ ${nextDate} ರಂದು ನಿರೀಕ್ಷಿಸಲಾಗಿದೆ. ಬಿಲ್ 0457 (${rupees(story.month.stuck)}) ನಂತಹ ತಡವಾದ ಬಿಲ್‌ಗಳನ್ನು ಆಗ ಮರುಪರಿಶೀಲಿಸಲಾಗುತ್ತದೆ.`
            : `दिसंबर GSTR-2B सूची ${nextDate} को अपेक्षित है। बिल 0457 (${rupees(story.month.stuck)}) जैसे देरी वाले बिल तब अपने आप फिर से जाँचे जाएँगे।`;
    return { lang, text, citations: facts.map((f) => f.ref), aiWritten: makeAiWritten(facts) };
  }

  // 6. What needs my attention / action?
  if (/(need|next|todo|pending|tap|approv|what should i do|செய்ய|ಮಾಡ|क्या कर)/.test(q)) {
    const facts: AiFact[] = [
      ...baseFacts.slice(0, 1),
      ...(chase && chaseBill && !isChaseClosed(chase)
        ? [{ ref: `case:${chase.id}`, label: `Bill ${chaseBill.invoiceNumber}`, value: rupees(chase.amountAtStake) }]
        : []),
      ...(unknown && unknown.status === "awaiting_owner"
        ? [{ ref: `case:${unknown.id}`, label: unknown.supplierLabel, value: rupees(unknown.tax) }]
        : []),
    ];
    const count = pendingNeeds.length;
    const text =
      count === 0
        ? lang === "en"
          ? `Nothing needs your tap right now. Your tax to pay is ${rupees(story.month.toPay)} by ${payBy}. I'll tell you if any GSTR-2B change arrives.`
          : lang === "ta"
            ? `இப்போ உங்க தட்டல் எதற்கும் தேவையில்லை. கட்ட வேண்டிய வரி ${rupees(story.month.toPay)}. மாற்றம் வந்தால் சொல்கிறேன்.`
            : lang === "kn"
              ? `ಈಗ ನಿಮ್ಮ ತಟ್ಟುವಿಕೆಗೆ ಏನೂ ಬಾಕಿ ಇಲ್ಲ. ಪಾವತಿಸಬೇಕಾದ ತೆರಿಗೆ ${rupees(story.month.toPay)}. ಬದಲಾವಣೆ ಬಂದರೆ ತಿಳಿಸುತ್ತೇನೆ.`
              : `अभी आपके लिए कोई काम बाकी नहीं है। भरने वाला टैक्स ${rupees(story.month.toPay)} है। कोई बदलाव आने पर मैं बताऊँगा।`
        : lang === "en"
          ? `You have ${count} item${count === 1 ? "" : "s"} waiting for your OK. Nothing is sent or answered until you tap approve on the card or in Needs.`
          : lang === "ta"
            ? `உங்க ஒப்புதலுக்காக ${count} செயல் காத்திருக்கிறது. நீங்க ஒப்புதல் அளிக்கும் வரை எதுவும் அனுப்பப்படாது.`
            : lang === "kn"
              ? `ನಿಮ್ಮ ಒಪ್ಪಿಗೆಗಾಗಿ ${count} ಕೆಲಸ ಕಾಯುತ್ತಿದೆ. ನೀವು ಅನುಮೋದಿಸುವವರೆಗೆ ಏನೂ ಕಳುಹಿಸಲಾಗುವುದಿಲ್ಲ.`
              : `आपकी हाँ के लिए ${count} काम प्रतीक्षा में हैं। आपकी मंज़ूरी के बिना कुछ भी भेजा नहीं जाएगा।`;
    return { lang, text, citations: facts.map((f) => f.ref), aiWritten: makeAiWritten(facts) };
  }

  // 5. Pack / close / sign-off / numbers overview (default grounded business answer)
  const monthLabel = formatStoryDate(`${story.month.period}-01`, lang, "month");
  const signedBy = story.close?.caSignedOff ? personById(story, story.close.caSignedOff.by)?.name : undefined;
  const closedNote = story.close
    ? lang === "en"
      ? `${monthLabel} is closed${signedBy ? ` and signed off by ${signedBy}` : ""}.`
      : ""
    : "";
  const text =
    lang === "en"
      ? `${closedNote ? `${closedNote} ` : ""}For ${monthLabel}, tax to pay is ${rupees(story.month.toPay)} (due ${payBy}), confirmed credit is ${rupees(story.month.creditConfirmed)}, and ${rupees(story.month.stuck)} credit is waiting. Ask about bill 0457, the tiles entry, or open your CA pack next.`
      : lang === "ta"
        ? `${monthLabel}-க்கு கட்ட வேண்டிய வரி ${rupees(story.month.toPay)} (${payBy}), உறுதியான கிரெடிட் ${rupees(story.month.creditConfirmed)}, காத்திருப்பது ${rupees(story.month.stuck)}. பில் 0457 அல்லது CA தொகுப்பைத் திறந்து பார்க்கலாம்.`
        : lang === "kn"
          ? `${monthLabel} ಕ್ಕೆ ಪಾವತಿಸಬೇಕಾದ ತೆರಿಗೆ ${rupees(story.month.toPay)} (${payBy}), ದೃಢಪಟ್ಟ ಕ್ರೆಡಿಟ್ ${rupees(story.month.creditConfirmed)}, ಕಾಯುತ್ತಿರುವುದು ${rupees(story.month.stuck)}. ಬಿಲ್ 0457 ಅಥವಾ CA ಪ್ಯಾಕ್ ನೋಡಿ.`
          : `${monthLabel} के लिए भरने वाला टैक्स ${rupees(story.month.toPay)} (${payBy}), पक्का क्रेडिट ${rupees(story.month.creditConfirmed)}, और रुका क्रेडिट ${rupees(story.month.stuck)} है। आगे बिल 0457 या CA पैक खोलकर देखें।`;

  return {
    lang,
    text,
    citations: baseFacts.map((f) => f.ref),
    aiWritten: makeAiWritten(baseFacts),
  };
}
