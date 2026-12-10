import type en from "./en";
import type { DeepStrings } from "./types";

// NEEDS NATIVE REVIEW: every string in this file is a Tamil draft (Claude, 10 Dec 2026),
// following the R9 drafts and voice rules. Not yet checked by a native speaker.
const ta: DeepStrings<typeof en> = {
  common: {
    sample: "மாதிரி",
    sampleData: "மாதிரி தரவு",
    illustrative: "விளக்கத்துக்கான எண், அளந்தது இல்ல",
    why: "ஏன்?",
    back: "பின்னால",
    close: "மூடு",
    forYourCa: "உங்க ஆடிட்டருக்கு (CA)",
    simulated: "மாதிரி ஓட்டம்",
  },
  shell: {
    kaavalName: "கணக்கு காவல்",
    personaLabel: "யாரா பார்க்கிறீங்க",
    persona: { owner: "முதலாளி", munim: "கணக்கு எழுதுபவர்", ca: "ஆடிட்டர் (CA)" },
    navKhata: "கணக்கு",
    navCapture: "பில் சேர்க்க",
    navUploads: "ஏற்றியவை",
    navPassport: "Exception Passport",
    navBills: "பில்கள்",
    mockOnlyTitle: "இந்தத் திரை இப்போதைக்கு மாதிரி தரவுல மட்டும் ஓடுது",
    mockOnlyBody: "பார்க்க, NEXT_PUBLIC_USE_MOCK=true வெச்சு ஆப்பை தொடங்குங்க. API இணைச்ச பிறகு அதுல இருந்து படிக்கும்.",
  },
  demo: {
    toggle: "டெமோ",
    title: "கதை தேதி",
    hint: "ரமேஷோட நவம்பர் கணக்கை டிசம்பர், ஜனவரி வழியா நகர்த்துது. டெமோவுக்கு மட்டும்.",
    reset: "தட்டியதை அழி",
    previous: "முந்தைய தேதி",
    next: "அடுத்த தேதி",
    captions: {
      d20261209: "சப்ளையருக்கு நினைவூட்டும் நாள்",
      d20261210: "தெரியாத பில்",
      d20261211: "கடைசி நாள்",
      d20261214: "கிரெடிட் லிஸ்ட் வந்தது",
      d20261220: "கட்டி முடிக்கும் நாள்",
      d20270114: "பணம் திரும்ப",
    },
  },
};

export default ta;
