import type en from "./en";
import type { DeepStrings } from "./types";

// NEEDS NATIVE REVIEW: every string in this file is a Kannada draft (Claude, 10 Dec 2026),
// following the R9 drafts and voice rules. Not yet checked by a native speaker.
const kn: DeepStrings<typeof en> = {
  common: {
    sample: "ಮಾದರಿ",
    sampleData: "ಮಾದರಿ ಡೇಟಾ",
    illustrative: "ವಿವರಣೆಗಾಗಿ ಸಂಖ್ಯೆ, ಅಳೆದದ್ದಲ್ಲ",
    why: "ಏಕೆ?",
    back: "ಹಿಂದೆ",
    close: "ಮುಚ್ಚಿ",
    forYourCa: "ನಿಮ್ಮ CA ಗಾಗಿ",
    simulated: "ಅನುಕರಣೆ",
  },
  shell: {
    kaavalName: "ಲೆಕ್ಕ ಕಾವಲು",
    personaLabel: "ಯಾರಾಗಿ ನೋಡುತ್ತಿದ್ದೀರಿ",
    persona: { owner: "ಮಾಲೀಕರು", munim: "ಲೆಕ್ಕಿಗರು", ca: "CA" },
    navKhata: "ಲೆಕ್ಕ",
    navCapture: "ಬಿಲ್ ಸೇರಿಸಿ",
    navUploads: "ಅಪ್‌ಲೋಡ್‌ಗಳು",
    navPassport: "Exception Passport",
    navBills: "ಬಿಲ್‌ಗಳು",
    mockOnlyTitle: "ಈ ಪರದೆ ಸದ್ಯಕ್ಕೆ ಮಾದರಿ ಡೇಟಾದಲ್ಲಿ ಮಾತ್ರ ನಡೆಯುತ್ತದೆ",
    mockOnlyBody: "ನೋಡಲು NEXT_PUBLIC_USE_MOCK=true ಇಟ್ಟು ಆಪ್ ಆರಂಭಿಸಿ. API ಜೋಡಿಸಿದ ನಂತರ ಅದರಿಂದ ಓದುತ್ತದೆ.",
  },
  demo: {
    toggle: "ಡೆಮೊ",
    title: "ಕಥೆಯ ದಿನಾಂಕ",
    hint: "ರಮೇಶ್ ಅವರ ನವೆಂಬರ್ ಲೆಕ್ಕವನ್ನು ಡಿಸೆಂಬರ್, ಜನವರಿ ಮೂಲಕ ಸಾಗಿಸುತ್ತದೆ. ಡೆಮೊಗೆ ಮಾತ್ರ.",
    reset: "ಒತ್ತಿದ್ದನ್ನು ಅಳಿಸಿ",
    previous: "ಹಿಂದಿನ ದಿನಾಂಕ",
    next: "ಮುಂದಿನ ದಿನಾಂಕ",
    captions: {
      d20261209: "ಪೂರೈಕೆದಾರರಿಗೆ ನೆನಪಿಸುವ ದಿನ",
      d20261210: "ಗೊತ್ತಿಲ್ಲದ ಬಿಲ್",
      d20261211: "ಕೊನೆಯ ದಿನ",
      d20261214: "ಕ್ರೆಡಿಟ್ ಪಟ್ಟಿ ಬಂತು",
      d20261220: "ಪಾವತಿಸಿ ಮುಗಿಸುವ ದಿನ",
      d20270114: "ಹಣ ವಾಪಸ್",
    },
  },
};

export default kn;
