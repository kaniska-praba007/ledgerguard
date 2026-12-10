"use client";

/**
 * Who is signed in (simulated until sign-in lands in P5), and each person's remembered
 * language. One language per person: it follows them across screens, reloads and roles.
 * Their explicit choice always wins over the default for their role.
 */
import { createBrowserStore } from "@/lib/browser-store";
import type { Lang, PersonId, Role } from "@/lib/story/types";

export interface SessionState {
  personId: PersonId | null;
}

export const sessionStore = createBrowserStore<SessionState>("lg.session.v1", { personId: null });
export const useSessionState = sessionStore.use;

export function signInAs(personId: PersonId) {
  sessionStore.set({ personId });
}

export function signOut() {
  sessionStore.set({ personId: null });
}

export interface LangPrefs {
  /** Explicit choices, per person. */
  byPerson: Record<PersonId, Lang>;
  /** Chosen before anyone signed in (the start screen); applied to whoever signs in next. */
  device?: Lang;
}

export const langPrefsStore = createBrowserStore<LangPrefs>("lg.lang.v1", { byPerson: {} }, {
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
}

/** On sign-in, a language picked on the start screen becomes that person's choice. */
export function adoptDeviceLang(personId: PersonId) {
  langPrefsStore.update((p) =>
    p.device ? { byPerson: { ...p.byPerson, [personId]: p.device }, device: undefined } : {}
  );
}

/** Each role's home. */
export const HOME_BY_ROLE: Record<Role, string> = {
  owner: "/khata",
  family: "/capture",
  bookkeeper: "/desk",
  ca: "/ca",
};
