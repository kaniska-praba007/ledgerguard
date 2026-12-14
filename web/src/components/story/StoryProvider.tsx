"use client";

import { createContext, useCallback, useContext, useEffect, useMemo, useRef, useState } from "react";
import { useSession } from "@/components/session/SessionProvider";
import { setLiveDocumentContext } from "@/lib/api/documents";
import { clientIdFromSnapshot, fetchDeepHealth, fetchMe, fetchSnapshot, postAction, type Me, StoryApiError } from "@/lib/api/story";
import { clearDemoBusinessId, setDemoBusinessId, useDemo } from "@/lib/demo/demo";
import { ENV } from "@/lib/env";
import { DEFAULT_STORY_DATE, setStoryDate, useStoryState } from "@/lib/mock/story/store";
import type { Action, IsoDate, StorySnapshot } from "@/lib/story/types";
import { clearDecisionCache } from "./AgentParts";
import { clearFigureTraceCache } from "./FigureTraceSheet";

const WAKING_DELAY_MS = 5000;

function todayIso(): IsoDate {
  const now = new Date();
  return `${now.getFullYear()}-${String(now.getMonth() + 1).padStart(2, "0")}-${String(now.getDate()).padStart(2, "0")}`;
}

export interface LiveStoryContextValue {
  activated: boolean;
  activate: () => void;
  businessId: string;
  setBusinessId: (id: string) => void;
  resetGeneration: number;
  applyDemoReset: (newBusinessId: string) => void;
  effectivePersonId: string;
  requestedAsOf: IsoDate;
  story: StorySnapshot | null;
  meProfile: Me | null;
  loading: boolean;
  waking: boolean;
  error: StoryApiError | Error | null;
  lastLoadedAt: Date | null;
  killSwitch: boolean;
  acting: boolean;
  actionError: StoryApiError | Error | null;
  clearActionError: () => void;
  performAction: (action: Action) => Promise<boolean>;
  retry: () => void;
}

const LiveStoryContext = createContext<LiveStoryContextValue | null>(null);

let liveActionDispatcher: ((action: Action) => Promise<boolean>) | null = null;

export function dispatchLiveAction(action: Action): Promise<boolean> {
  if (!liveActionDispatcher) {
    return Promise.reject(new Error("StoryProvider is not mounted."));
  }
  return liveActionDispatcher(action);
}

export function StoryProvider({ children }: { children: React.ReactNode }) {
  const { mode, session, setBusinessId: setSessionBusinessId, setDemoDate } = useSession();
  const mockActive = mode === "mock";
  const demo = useDemo();
  const mockState = useStoryState();
  const personId = session.personId;

  const [activated, setActivated] = useState(false);
  const [businessIdState, setBusinessIdState] = useState<string>(session.businessId || ENV.demoBusinessId);
  const businessId = demo.businessId ?? session.businessId ?? businessIdState;
  const [story, setStory] = useState<StorySnapshot | null>(null);
  const [meProfile, setMeProfile] = useState<Me | null>(null);
  const [settledKey, setSettledKey] = useState<string | null>(null);
  const [wakingKey, setWakingKey] = useState<string | null>(null);
  const [error, setError] = useState<StoryApiError | Error | null>(null);
  const [lastLoadedAt, setLastLoadedAt] = useState<Date | null>(null);
  const [killSwitch, setKillSwitch] = useState(false);
  const [acting, setActing] = useState(false);
  const [actionError, setActionError] = useState<StoryApiError | Error | null>(null);
  const [reloadNonce, setReloadNonce] = useState(0);
  const [resetGeneration, setResetGeneration] = useState(0);

  const healthFetchedRef = useRef(false);
  const actingRef = useRef(false);

  const fallbackPersonId = ENV.demoPersonId && ENV.demoPersonId !== "demo-owner" ? ENV.demoPersonId : "ramesh";
  const effectivePersonId = personId ?? fallbackPersonId;
  const fallbackAsOf: IsoDate = mode === "own" ? todayIso() : DEFAULT_STORY_DATE;
  const requestedAsOf: IsoDate = demo.on ? mockState.date : (session.demoDate ?? fallbackAsOf);
  const requestKey = `${mode}|${businessId}|${effectivePersonId}|${requestedAsOf}|${reloadNonce}`;

  const setBusinessId = useCallback(
    (id: string) => {
      setDemoBusinessId(id);
      setSessionBusinessId(id);
      setBusinessIdState(id);
    },
    [setSessionBusinessId]
  );

  const activate = useCallback(() => {
    setActivated(true);
  }, []);

  const retry = useCallback(() => {
    setActionError(null);
    setReloadNonce((n) => n + 1);
  }, []);

  const applyDemoReset = useCallback(
    (newBusinessId: string) => {
      clearFigureTraceCache();
      clearDecisionCache();
      setDemoBusinessId(newBusinessId);
      setSessionBusinessId(newBusinessId);
      setBusinessIdState(newBusinessId);
      setStoryDate(DEFAULT_STORY_DATE);
      setDemoDate(DEFAULT_STORY_DATE);
      setLiveDocumentContext({ clientId: null, personId: effectivePersonId });
      setStory(null);
      setError(null);
      setActionError(null);
      setLastLoadedAt(null);
      setSettledKey(null);
      setWakingKey(null);
      setResetGeneration((g) => g + 1);
      setReloadNonce((n) => n + 1);
    },
    [effectivePersonId, setDemoDate, setSessionBusinessId]
  );

  const clearActionError = useCallback(() => {
    setActionError(null);
  }, []);

  const performAction = useCallback(
    async (action: Action): Promise<boolean> => {
      if (mockActive || actingRef.current) return false;
      actingRef.current = true;
      setActing(true);
      setActionError(null);
      try {
        const result = await postAction(businessId, effectivePersonId, action, requestedAsOf);
        clearFigureTraceCache();
        setLiveDocumentContext({
          clientId: clientIdFromSnapshot(result.snapshot),
          personId: effectivePersonId,
        });
        setResetGeneration((g) => g + 1);
        setStory(result.snapshot);
        setLastLoadedAt(new Date());
        setError(null);
        return true;
      } catch (err: unknown) {
        if (err instanceof StoryApiError && err.status === 410) {
          clearDemoBusinessId();
        }
        setActionError(err instanceof Error ? err : new Error(String(err)));
        return false;
      } finally {
        actingRef.current = false;
        setActing(false);
      }
    },
    [mockActive, businessId, effectivePersonId, requestedAsOf]
  );

  useEffect(() => {
    if (mockActive) return;
    liveActionDispatcher = performAction;
    return () => {
      if (liveActionDispatcher === performAction) {
        liveActionDispatcher = null;
      }
    };
  }, [mockActive, performAction]);

  // Check /health/deep once per page load, only after a story consumer mounts.
  useEffect(() => {
    if (mockActive || !activated || healthFetchedRef.current) return;
    healthFetchedRef.current = true;
    let cancelled = false;
    fetchDeepHealth()
      .then((health) => {
        if (!cancelled) setKillSwitch(Boolean(health.killSwitch));
      })
      .catch(() => {
        // Health check failure shouldn't block reading if the snapshot itself succeeds.
      });
    return () => {
      cancelled = true;
      healthFetchedRef.current = false;
    };
  }, [mockActive, activated]);

  // Fetch /api/me and /api/businesses/{id}/snapshot?as_of= in live mode once activated.
  useEffect(() => {
    if (mockActive || !activated) return;
    let cancelled = false;
    const key = requestKey;

    const wakingTimer = window.setTimeout(() => {
      if (!cancelled) setWakingKey(key);
    }, WAKING_DELAY_MS);

    Promise.all([
      fetchMe(effectivePersonId),
      fetchSnapshot(businessId, effectivePersonId, requestedAsOf),
    ])
      .then(([me, snap]) => {
        if (cancelled) return;
        setLiveDocumentContext({
          clientId: clientIdFromSnapshot(snap),
          personId: effectivePersonId,
        });
        setMeProfile(me);
        setStory(snap);
        setLastLoadedAt(new Date());
        setError(null);
      })
      .catch((err: unknown) => {
        if (cancelled) return;
        if (err instanceof StoryApiError && err.status === 410) {
          clearDemoBusinessId();
        }
        setError(err instanceof Error ? err : new Error(String(err)));
      })
      .finally(() => {
        window.clearTimeout(wakingTimer);
        if (!cancelled) {
          setSettledKey(key);
        }
      });

    return () => {
      cancelled = true;
      window.clearTimeout(wakingTimer);
    };
  }, [mockActive, activated, requestKey, businessId, effectivePersonId, requestedAsOf]);

  // Keep /documents API helpers synced to the active live business copy and person.
  useEffect(() => {
    setLiveDocumentContext({
      clientId: !mockActive && story ? clientIdFromSnapshot(story) : null,
      personId: mockActive ? null : effectivePersonId,
    });
  }, [mockActive, story, effectivePersonId]);

  const loading = !mockActive && activated && settledKey !== requestKey;
  const waking = loading && wakingKey === requestKey;

  const value = useMemo<LiveStoryContextValue>(
    () => ({
      activated,
      activate,
      businessId,
      setBusinessId,
      resetGeneration,
      applyDemoReset,
      effectivePersonId,
      requestedAsOf,
      story: mockActive ? null : story,
      meProfile: mockActive ? null : meProfile,
      loading,
      waking,
      error: mockActive ? null : error,
      lastLoadedAt: mockActive ? null : lastLoadedAt,
      killSwitch: mockActive ? false : killSwitch,
      acting,
      actionError: mockActive ? null : actionError,
      clearActionError,
      performAction,
      retry,
    }),
    [
      mockActive,
      activated,
      activate,
      businessId,
      setBusinessId,
      resetGeneration,
      applyDemoReset,
      effectivePersonId,
      requestedAsOf,
      story,
      meProfile,
      loading,
      waking,
      error,
      lastLoadedAt,
      killSwitch,
      acting,
      actionError,
      clearActionError,
      performAction,
      retry,
    ]
  );

  return <LiveStoryContext.Provider value={value}>{children}</LiveStoryContext.Provider>;
}

export function useOptionalLiveStoryContext(): LiveStoryContextValue | null {
  return useContext(LiveStoryContext);
}

export function useLiveStoryContext(): LiveStoryContextValue {
  const ctx = useContext(LiveStoryContext);
  if (!ctx) {
    throw new Error("useStory() must be used inside <StoryProvider>");
  }
  return ctx;
}
