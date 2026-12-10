"use client";

/**
 * Demo state kept in the browser: the story date chosen with the Demo stepper, and
 * what people tapped (owner choices, the CA's decisions and sign-off). Each action
 * records who and when (autonomy L2). Nothing leaves the browser.
 */
import { useSyncExternalStore } from "react";
import type { OwnerImsChoice, Person } from "@/lib/story/types";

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
  by: Person["id"];
  /** The story date the action happened on, plus the wall-clock time. */
  on: string;
  time: string;
}

export interface StoryState {
  date: StoryDate;
  demoOpen: boolean;
  chaseOpened?: Stamp & { lang: string };
  rechaseOpened?: Stamp & { lang: string };
  callChosen?: Stamp;
  unknownChoice?: Stamp & { choice: OwnerImsChoice };
  captureConfirmed?: Stamp;
  /** The owner said by voice that the deposit is paid (confirmed as digits). */
  depositConfirmed?: Stamp;
  /** Lakshmi marked the owner's IMS choice as done on the GST portal. */
  imsActedOnPortal?: Stamp;
  caDecisions: Record<string, Stamp & { option: string; note: string }>;
  signedOff?: Stamp & { note: string };
  /** The closed stamp has landed once; later views show it still. */
  stampSeen?: boolean;
  /** The stuck line has settled once after the money came back. */
  settleSeen?: boolean;
}

const KEY = "lg.story.v1";
const INITIAL: StoryState = { date: DEFAULT_STORY_DATE, demoOpen: false, caDecisions: {} };

let cachedRaw: string | null | undefined;
let cachedState: StoryState = INITIAL;
const listeners = new Set<() => void>();

function read(): StoryState {
  const raw = typeof window === "undefined" ? null : window.localStorage.getItem(KEY);
  if (raw === cachedRaw) return cachedState;
  cachedRaw = raw;
  try {
    const parsed = raw ? (JSON.parse(raw) as Partial<StoryState>) : {};
    const date = STORY_DATES.includes(parsed.date as StoryDate)
      ? (parsed.date as StoryDate)
      : DEFAULT_STORY_DATE;
    cachedState = { ...INITIAL, ...parsed, date, caDecisions: parsed.caDecisions ?? {} };
  } catch {
    cachedState = INITIAL;
  }
  return cachedState;
}

function write(next: StoryState) {
  window.localStorage.setItem(KEY, JSON.stringify(next));
  listeners.forEach((l) => l());
}

let urlDateApplied = false;

/** A demo link can carry the story date: `?d=2026-12-14`. It is applied once per page load. */
function applyUrlDate() {
  if (urlDateApplied) return;
  urlDateApplied = true;
  const d = new URLSearchParams(window.location.search).get("d");
  if (d && STORY_DATES.includes(d as StoryDate) && read().date !== d) {
    write({ ...read(), date: d as StoryDate });
  }
}

function subscribe(listener: () => void) {
  listeners.add(listener);
  applyUrlDate();
  const onStorage = (e: StorageEvent) => {
    if (e.key === KEY) listener();
  };
  window.addEventListener("storage", onStorage);
  return () => {
    listeners.delete(listener);
    window.removeEventListener("storage", onStorage);
  };
}

export function useStoryState(): StoryState {
  return useSyncExternalStore(subscribe, read, () => INITIAL);
}

export function updateStoryState(patch: (s: StoryState) => Partial<StoryState>) {
  const current = read();
  write({ ...current, ...patch(current) });
}

export function setStoryDate(date: StoryDate) {
  updateStoryState(() => ({ date }));
}

/** Clears every recorded tap but keeps the chosen date and the demo panel open. */
export function resetStory() {
  updateStoryState((s) => ({ ...INITIAL, date: s.date, demoOpen: s.demoOpen }));
}

export function stampNow(by: Person["id"], storyDate: StoryDate): Stamp {
  const now = new Date();
  const time = `${String(now.getHours()).padStart(2, "0")}:${String(now.getMinutes()).padStart(2, "0")}`;
  return { by, on: storyDate, time };
}
