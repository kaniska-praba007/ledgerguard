"use client";

import { createContext, useCallback, useContext, useMemo, useState } from "react";
import { useLocale } from "next-intl";
import { usePathname, useRouter } from "@/i18n/navigation";
import { clearAgentTraceCache } from "@/components/story/AgentTraceSheet";
import { clearDecisionCache } from "@/components/story/AgentParts";
import { clearFigureTraceCache } from "@/components/story/FigureTraceSheet";
import { clearTourSessionFlag } from "@/components/story/KaavalFeedbackProvider";
import { useHydrated } from "@/lib/browser-store";
import { clearDemoBusinessId, setDemo } from "@/lib/demo/demo";
import { ENV, type SessionMode } from "@/lib/env";
import {
  DEFAULT_STORY_DATE,
  resetStory,
  setStoryDate,
  type StoryDate,
} from "@/lib/mock/story/store";
import {
  clearLangPrefs,
  clearSessionStore,
  chooseLang,
  enterMockSession,
  enterSampleSession,
  type SessionState,
  updateSessionPatch,
  useSessionState,
} from "@/lib/session/session";
import type { Lang, PersonId } from "@/lib/story/types";

export interface SessionContextValue {
  hydrated: boolean;
  session: SessionState;
  mode: SessionMode;
  hasExplicitSession: boolean;
  leaving: boolean;
  startPrototype: (localeOverride?: Lang) => void;
  startSampleShop: (localeOverride?: Lang) => void;
  setPersonId: (personId: PersonId | null) => void;
  setBusinessId: (businessId: string) => void;
  setLocale: (locale: Lang) => void;
  setDemoDate: (date: StoryDate | null) => void;
  leaveSession: () => void;
}

const SessionContext = createContext<SessionContextValue | null>(null);

export function SessionProvider({ children }: { children: React.ReactNode }) {
  const session = useSessionState();
  const hydrated = useHydrated();
  const currentLocale = useLocale() as Lang;
  const pathname = usePathname();
  const router = useRouter();
  const [leftAtPath, setLeftAtPath] = useState<string | null>(null);
  const leaving = leftAtPath !== null && pathname !== "/";

  const defaultMode: SessionMode = ENV.useMock === "true" ? "mock" : "sample";
  const mode: SessionMode = session.mode ?? defaultMode;

  const startPrototype = useCallback(
    (localeOverride?: Lang) => {
      const targetLocale = localeOverride ?? currentLocale;
      setLeftAtPath(null);
      clearFigureTraceCache();
      clearDecisionCache();
      clearAgentTraceCache();
      clearDemoBusinessId();
      clearTourSessionFlag();
      setDemo(false);
      resetStory();
      setStoryDate(DEFAULT_STORY_DATE);
      chooseLang("ramesh", targetLocale);
      enterMockSession(targetLocale, "ramesh");
      router.push("/khata", { locale: targetLocale });
    },
    [currentLocale, router]
  );

  const startSampleShop = useCallback(
    (localeOverride?: Lang) => {
      const targetLocale = localeOverride ?? currentLocale;
      setLeftAtPath(null);
      clearFigureTraceCache();
      clearDecisionCache();
      clearAgentTraceCache();
      clearDemoBusinessId();
      setDemo(false);
      setStoryDate(DEFAULT_STORY_DATE);
      clearLangPrefs();
      chooseLang(null, targetLocale);
      enterSampleSession(targetLocale, ENV.demoBusinessId);
      router.push("/start", { locale: targetLocale });
    },
    [currentLocale, router]
  );

  const setPersonId = useCallback((personId: PersonId | null) => {
    updateSessionPatch({ personId });
  }, []);

  const setBusinessId = useCallback((businessId: string) => {
    updateSessionPatch({ businessId });
  }, []);

  const setLocale = useCallback((locale: Lang) => {
    updateSessionPatch({ locale });
  }, []);

  const setDemoDate = useCallback((demoDate: StoryDate | null) => {
    if (demoDate) {
      setStoryDate(demoDate);
    }
    updateSessionPatch({ demoDate });
  }, []);

  const leaveSession = useCallback(() => {
    setLeftAtPath(pathname);
    clearFigureTraceCache();
    clearDecisionCache();
    clearDemoBusinessId();
    setDemo(false);
    resetStory();
    setStoryDate(DEFAULT_STORY_DATE);
    clearLangPrefs();
    clearTourSessionFlag();
    clearSessionStore(currentLocale);
    router.replace("/", { locale: currentLocale });
  }, [currentLocale, pathname, router]);

  const value = useMemo<SessionContextValue>(
    () => ({
      hydrated,
      session,
      mode,
      hasExplicitSession: session.mode !== null,
      leaving,
      startPrototype,
      startSampleShop,
      setPersonId,
      setBusinessId,
      setLocale,
      setDemoDate,
      leaveSession,
    }),
    [
      hydrated,
      session,
      mode,
      leaving,
      startPrototype,
      startSampleShop,
      setPersonId,
      setBusinessId,
      setLocale,
      setDemoDate,
      leaveSession,
    ]
  );

  return <SessionContext.Provider value={value}>{children}</SessionContext.Provider>;
}

export function useSession(): SessionContextValue {
  const ctx = useContext(SessionContext);
  if (!ctx) {
    throw new Error("useSession() must be used inside <SessionProvider>");
  }
  return ctx;
}

/** Hydration-safe check for Prototype ("mock") mode backed by useSyncExternalStore. */
export function useIsMock(): boolean {
  return useSession().mode === "mock";
}
