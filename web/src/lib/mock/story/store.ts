"use client";

/**
 * The mock's record of what people did, kept in the browser: owner choices, the bookkeeper's
 * portal note, the CA's decisions and sign-off. Each entry records who and when (autonomy L2).
 * Nothing leaves the browser. Screens never write here directly: they call `act()`.
 *
 * `date` is the Demo menu's story date. Outside demo mode the product uses the real date.
 */
import { createBrowserStore } from "@/lib/browser-store";
import type { Lang, OwnerImsChoice, PersonId } from "@/lib/story/types";

export const STORY_DATES = [
  "2026-12-09",
  "2026-12-10",
  "2026-12-11",
  "2026-12-14",
  "2026-12-20",
  "2027-01-14",
] as const;
export type StoryDate = (typeof STORY_DATES)[number];
export const DEFAULT_STORY_DATE: StoryDate = "2026-12-09";

export interface Stamp {
  by: PersonId;
  /** The date the action happened on (story or real), plus the wall-clock time. */
  on: string;
  time: string;
}

export interface StoryState {
  date: StoryDate;
  /** WhatsApp opened with a supplier message, keyed by messageKey(caseId, round). */
  opened: Record<string, Stamp & { lang: Lang }>;
  /** The owner said "Yes, sent" after opening WhatsApp (we can't see WhatsApp itself). */
  sent: Record<string, Stamp>;
  callChosen?: Stamp;
  unknownChoice?: Stamp & { choice: OwnerImsChoice };
  captureConfirmed?: Stamp;
  /** The owner said by voice that the deposit is paid (confirmed as digits). */
  depositConfirmed?: Stamp;
  /** The bookkeeper marked the owner's IMS choice as done on the GST portal. */
  imsActedOnPortal?: Stamp;
  caDecisions: Record<string, Stamp & { option: string; note: string }>;
  /** P3: proposals a person approved or skipped. */
  proposals: Record<string, Stamp & { status: "approved" | "skipped"; editedText?: string }>;
  /** P3: learned rules accepted or declined by the owner, and the CA's approval. */
  rules: Record<string, Stamp & { status: "active" | "declined"; caApproved?: Stamp & { note: string } }>;
  /** P3: answers to Kaaval's questions, keyed `billId#field`. */
  corrections: Record<string, Stamp & { value: string }>;
  /** P3: reversible steps a person undid, keyed by feed item id. */
  undone: Record<string, Stamp>;
  /** F-10: cases closed by the CA in mock mode, keyed by caseId. */
  caseClosed?: Record<string, Stamp & { note: string }>;
  signedOff?: Stamp & { note: string };
  /** The closed stamp has landed once; later views show it still. */
  stampSeen?: boolean;
  /** The stuck line has settled once after the money came back. */
  settleSeen?: boolean;
}

const INITIAL: StoryState = {
  date: DEFAULT_STORY_DATE,
  caDecisions: {},
  opened: {},
  sent: {},
  proposals: {},
  rules: {},
  corrections: {},
  undone: {},
  caseClosed: {},
};

/** One supplier message: a case and its reminder round. */
export function messageKey(caseId: string, round: 1 | 2): string {
  return `${caseId}#${round}`;
}

export const storyStore = createBrowserStore<StoryState>("lg.story.v3", INITIAL, {
  normalise: (raw) => ({
    ...INITIAL,
    ...raw,
    date: STORY_DATES.includes(raw.date as StoryDate) ? (raw.date as StoryDate) : DEFAULT_STORY_DATE,
    caDecisions: raw.caDecisions ?? {},
    opened: raw.opened ?? {},
    sent: raw.sent ?? {},
    proposals: raw.proposals ?? {},
    rules: raw.rules ?? {},
    corrections: raw.corrections ?? {},
    undone: raw.undone ?? {},
    caseClosed: raw.caseClosed ?? {},
  }),
});

export const useStoryState = storyStore.use;

export function updateStoryState(patch: (s: StoryState) => Partial<StoryState>) {
  storyStore.update(patch);
}

export function setStoryDate(date: StoryDate) {
  storyStore.update(() => ({ date }));
}

/** Clears every recorded tap but keeps the chosen date. */
export function resetStory() {
  storyStore.update((s) => ({ ...INITIAL, date: s.date }));
}

export function stampNow(by: PersonId, on: string): Stamp {
  const now = new Date();
  const time = `${String(now.getHours()).padStart(2, "0")}:${String(now.getMinutes()).padStart(2, "0")}`;
  return { by, on, time };
}
