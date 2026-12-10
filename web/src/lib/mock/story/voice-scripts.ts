/**
 * Simulated voice input (no speech service yet). Each script is what the owner might say on a
 * screen, in code-mixed speech, and what Kaaval reads back. Amounts heard by voice are ALWAYS
 * read back as digits for a tap (R9 §2 rule 7, §6 point 3); bill amounts come from the photo.
 *
 * Transcripts follow R9 §4.3 patterns (ASSUMED speech). NEEDS NATIVE REVIEW for every
 * non-English line.
 */
import { caseById, stuckCase } from "@/lib/story/repo";
import type { Lang, StorySnapshot } from "@/lib/story/types";

export type VoiceAction = "capture" | "paid" | "send" | "reject";

export interface VoiceScript {
  action: VoiceAction;
  transcript: Record<Lang, string>;
  /** Digits shown back for confirmation (a spoken amount or quantity). */
  digits?: string;
}

const CAPTURE: VoiceScript = {
  action: "capture",
  transcript: {
    // NEEDS NATIVE REVIEW: Tanglish, adapted from R9 §4.3 to match hosur-004
    ta: "Bengaluru Kaveri Agencies-kitta irundhu 69 bag cement vandhuchu, bill 6th date",
    // NEEDS NATIVE REVIEW: Kannada-English
    kn: "Bengaluru Kaveri Agencies-inda 69 bag cement bantu, bill 6th date",
    // NEEDS NATIVE REVIEW: Hinglish
    hi: "Bengaluru Kaveri Agencies se 69 bag cement aaya, bill 6 tareekh ka",
    en: "69 bags of cement came from Kaveri Agencies, Bengaluru, bill dated the 6th",
  },
  digits: "69",
};

const PAID: VoiceScript = {
  action: "paid",
  transcript: {
    // NEEDS NATIVE REVIEW: Tamil amount said the way the shop says it (R9 §2 rule 2)
    ta: "Muppathi oraayirathu aaru nooru katti-ten",
    // NEEDS NATIVE REVIEW
    kn: "Moovattondu saavirada aaru nooru kattide",
    // NEEDS NATIVE REVIEW
    hi: "Ikattis hazaar chhe sau bhar diya",
    en: "I've paid thirty-one thousand six hundred",
  },
  digits: "31600.00",
};

const SEND: VoiceScript = {
  action: "send",
  transcript: {
    // NEEDS NATIVE REVIEW: R9 §4.3 one-word decision
    ta: "Send pannu",
    kn: "Kalisu",
    hi: "Bhej do",
    en: "Send it",
  },
};

const REJECT: VoiceScript = {
  action: "reject",
  transcript: {
    // NEEDS NATIVE REVIEW
    ta: "Naan vaangala",
    kn: "Naanu tagondilla",
    hi: "Maine nahi kharida",
    en: "I didn't buy it",
  },
};

/** Which script the mic plays on this screen, at this point in the month. */
export function voiceScriptFor(pathname: string, story: StorySnapshot): VoiceScript | null {
  if (pathname.startsWith("/capture")) return CAPTURE;
  const caseId = pathname.match(/^\/case\/([^/]+)/)?.[1];
  if (caseId) {
    const c = caseById(story, caseId);
    if (c?.kind === "unknown_record") return c.status === "owner_decided" ? null : REJECT;
    if (c?.kind === "supplier_chase") return c.stage === "chase_now" ? SEND : null;
    return null;
  }
  if (pathname.startsWith("/khata")) {
    if (stuckCase(story)?.stage === "chase_now") return SEND;
    if (story.month.basis === "final_2b" && !story.close) return PAID;
  }
  return null;
}
