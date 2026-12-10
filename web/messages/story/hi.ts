import type en from "./en";
import type { DeepStrings } from "./types";

// NEEDS NATIVE REVIEW: every string in this file is a Hindi draft (Claude, 10 Dec 2026),
// following the R9 drafts and voice rules. Not yet checked by a native speaker.
const hi: DeepStrings<typeof en> = {
  common: {
    sample: "नमूना",
    sampleData: "नमूना डेटा",
    illustrative: "समझाने के लिए आँकड़ा, मापा हुआ नहीं",
    why: "क्यों?",
    back: "वापस",
    close: "बंद करें",
    forYourCa: "आपके CA के लिए",
    simulated: "नकली चलन",
  },
  shell: {
    kaavalName: "हिसाब पहरेदार",
    personaLabel: "किस रूप में देख रहे हैं",
    persona: { owner: "मालिक", munim: "मुनीम", ca: "CA" },
    navKhata: "खाता",
    navCapture: "बिल जोड़ें",
    navUploads: "अपलोड",
    navPassport: "Exception Passport",
    navBills: "बिल",
    mockOnlyTitle: "यह स्क्रीन अभी सिर्फ़ नमूना डेटा पर चलती है",
    mockOnlyBody: "देखने के लिए NEXT_PUBLIC_USE_MOCK=true के साथ ऐप शुरू करें। API जुड़ने के बाद यह उसी से पढ़ेगी।",
  },
  demo: {
    toggle: "डेमो",
    title: "कहानी की तारीख",
    hint: "रमेश का नवंबर दिसंबर और जनवरी तक आगे बढ़ाता है। सिर्फ़ डेमो के लिए।",
    reset: "टैप मिटाएँ",
    previous: "पिछली तारीख",
    next: "अगली तारीख",
    captions: {
      d20261209: "सप्लायर को याद दिलाने का दिन",
      d20261210: "अनजान बिल",
      d20261211: "आख़िरी तारीख",
      d20261214: "क्रेडिट सूची आई",
      d20261220: "भुगतान और बंद",
      d20270114: "पैसा वापस",
    },
  },
};

export default hi;
