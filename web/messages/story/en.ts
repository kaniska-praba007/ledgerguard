/**
 * Story screens' copy, English. This file defines the keys; ta, kn and hi must match it.
 * Amounts, dates and names are passed in as {placeholders}, never written into copy.
 */
const en = {
  common: {
    sample: "sample",
    sampleData: "Sample data",
    illustrative: "Illustrative figure, not measured",
    why: "Why?",
    back: "Back",
    close: "Close",
    forYourCa: "For your CA",
    simulated: "simulated",
  },
  shell: {
    kaavalName: "LedgerGuard",
    personaLabel: "Viewing as",
    persona: { owner: "Owner", munim: "Munim", ca: "CA" },
    navKhata: "Khata",
    navCapture: "Add bill",
    navUploads: "Uploads",
    navPassport: "Exception Passport",
    navBills: "Bills",
    mockOnlyTitle: "This screen runs on sample data for now",
    mockOnlyBody: "Start the web app with NEXT_PUBLIC_USE_MOCK=true to see it. It will read from the API once it is wired.",
  },
  demo: {
    toggle: "Demo",
    title: "Story date",
    hint: "Steps Ramesh's November through December and January. Demo only.",
    reset: "Clear taps",
    previous: "Earlier date",
    next: "Later date",
    captions: {
      d20261209: "Chase day",
      d20261210: "Unknown bill",
      d20261211: "Cut-off",
      d20261214: "Credit list out",
      d20261220: "Pay and close",
      d20270114: "Money back",
    },
  },
};

export default en;
