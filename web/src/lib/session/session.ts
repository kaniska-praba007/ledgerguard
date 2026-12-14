"use client";

/**
 * Runtime session state, persisted in sessionStorage (lg.session.v2).
 * Holds mode ("mock" | "sample" | "own" | null), personId, businessId, locale, and demoDate.
 * Language preferences are remembered per person while respecting landing/explicit selection.
 */
import { createBrowserStore } from "@/lib/browser-store";
import { ENV, SESSION_STORAGE_KEY, type SessionMode } from "@/lib/env";
import {
  DEFAULT_STORY_DATE,
  STORY_DATES,
  type StoryDate,
} from "@/lib/mock/story/store";
import type { Lang, PersonId, Role } from "@/lib/story/types";

export interface SessionState {
  mode: SessionMode | null;
  personId: PersonId | null;
  businessId: string;
  locale: Lang;
  demoDate: StoryDate | null;
}

const VALID_MODES = new Set<SessionMode>(["mock", "sample", "own"]);
const VALID_LANGS = new Set<Lang>(["en", "ta", "kn", "hi"]);

export const INITIAL_SESSION: SessionState = {
  mode: null,
  personId: null,
  businessId: ENV.demoBusinessId,
  locale: "en",
  demoDate: null,
};

export const sessionStore = createBrowserStore<SessionState>(
  SESSION_STORAGE_KEY,
  INITIAL_SESSION,
  {
    storage: "session",
    normalise: (raw) => ({
      mode: raw.mode && VALID_MODES.has(raw.mode) ? raw.mode : null,
      personId: typeof raw.personId === "string" && raw.personId ? raw.personId : null,
      businessId: typeof raw.businessId === "string" && raw.businessId ? raw.businessId : ENV.demoBusinessId,
      locale: raw.locale && VALID_LANGS.has(raw.locale) ? raw.locale : "en",
      demoDate: raw.demoDate && STORY_DATES.includes(raw.demoDate) ? raw.demoDate : null,
    }),
  }
);

export const useSessionState = sessionStore.use;

export function signInAs(personId: PersonId) {
  sessionStore.update(() => ({ personId }));
}

export function signOut() {
  sessionStore.update(() => ({ personId: null }));
}

export function clearSessionStore(preserveLocale?: Lang) {
  sessionStore.set({
    ...INITIAL_SESSION,
    locale: preserveLocale ?? "en",
  });
}

export function enterMockSession(locale: Lang, personId: PersonId = "ramesh") {
  sessionStore.set({
    mode: "mock",
    personId,
    businessId: ENV.demoBusinessId,
    locale,
    demoDate: DEFAULT_STORY_DATE,
  });
}

export function enterSampleSession(locale: Lang, businessId: string = ENV.demoBusinessId) {
  sessionStore.set({
    mode: "sample",
    personId: null,
    businessId,
    locale,
    demoDate: DEFAULT_STORY_DATE,
  });
}

export function updateSessionPatch(patch: Partial<SessionState>) {
  sessionStore.update(() => patch);
}

export interface LangPrefs {
  /** Explicit choices, per person. */
  byPerson: Record<PersonId, Lang>;
  /** Chosen before anyone signed in (the start screen); applied to whoever signs in next. */
  device?: Lang;
}

export const langPrefsStore = createBrowserStore<LangPrefs>("lg.lang.v1", { byPerson: {} }, {
  storage: "session",
  normalise: (raw) => ({ byPerson: raw.byPerson ?? {}, device: raw.device }),
});
export const useLangPrefs = langPrefsStore.use;

/** The language a person sees: their own choice, else their default (from their profile). */
export function langFor(person: { id: PersonId; lang: Lang }, prefs: LangPrefs): Lang {
  return prefs.byPerson[person.id] ?? person.lang;
}

/** Records an explicit choice, for the signed-in person or (before sign-in) for this device. */
export function chooseLang(personId: PersonId | null, lang: Lang) {
  langPrefsStore.update((p) => (personId ? { byPerson: { ...p.byPerson, [personId]: lang } } : { device: lang }));
  sessionStore.update(() => ({ locale: lang }));
}

/** On sign-in, a language picked on the start screen becomes that person's choice. */
export function adoptDeviceLang(personId: PersonId) {
  langPrefsStore.update((p) =>
    p.device ? { byPerson: { ...p.byPerson, [personId]: p.device }, device: undefined } : {}
  );
}

export function clearLangPrefs() {
  langPrefsStore.set({ byPerson: {}, device: undefined });
}

/** Each role's home. */
export const HOME_BY_ROLE: Record<Role, string> = {
  owner: "/khata",
  family: "/capture",
  bookkeeper: "/desk",
  ca: "/ca",
};
