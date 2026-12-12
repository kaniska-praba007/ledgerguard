"use client";

/**
 * The repository: the only way screens read and write business data.
 *
 * - `useStory()` returns the snapshot for the signed-in person's business, as of today
 *   (or the Demo menu's date in demo mode).
 * - `act()` records what a person did, with who and when.
 *
 * Mock mode fills both from the sample business in `src/lib/mock/`. When the API is wired,
 * `useStory()` fetches the same `StorySnapshot` (and gains a loading state) and `act()` posts
 * the same `Action` (see docs/plans/S1-mock-v3.md, "Data contract").
 */
import { useEffect, useMemo } from "react";
import { useLiveStoryContext } from "@/components/story/StoryProvider";
import type { Me, StoryApiError } from "@/lib/api/story";
import { useDemo, demoStore } from "@/lib/demo/demo";
import { isMockActive } from "@/lib/env";
import { DECISIONS } from "@/lib/mock/sample/sri-murugan-agent";
import { applyAction } from "@/lib/mock/story/actions";
import { buildSnapshot, clampToWindow } from "@/lib/mock/story/snapshot";
import { messageKey, storyStore, useStoryState, type Stamp, type StoryDate, type StoryState } from "@/lib/mock/story/store";
import { sessionStore, useSessionState } from "@/lib/session/session";
import type {
  Action,
  Bill,
  Case,
  ChaseCase,
  DecisionView,
  FeedItem,
  IsoDate,
  LearnedRule,
  Person,
  Proposal,
  RateCase,
  StorySnapshot,
  Supplier,
  UnknownRecordCase,
} from "./types";

/** Today's date where the person is, as yyyy-mm-dd. */
export function todayIso(): IsoDate {
  const now = new Date();
  return `${now.getFullYear()}-${String(now.getMonth() + 1).padStart(2, "0")}-${String(now.getDate()).padStart(2, "0")}`;
}

function requestedDate(demoOn: boolean, state: StoryState): IsoDate {
  return demoOn ? state.date : todayIso();
}

function emptyStoryState(date: StoryDate): StoryState {
  return {
    date,
    opened: {},
    sent: {},
    caDecisions: {},
    proposals: {},
    rules: {},
    corrections: {},
    undone: {},
  };
}

export interface StoryStatusView {
  story: StorySnapshot | null;
  state: StoryState;
  /** The signed-in person, or null before sign-in. */
  me: Person | null;
  /** Full profile from GET /api/me in live mode, or null in mock / before load. */
  meProfile: Me | null;
  /** The real date fell outside the sample's dates, so the nearest end is shown. */
  outsideWindow: boolean;
  loading: boolean;
  waking: boolean;
  error: StoryApiError | Error | null;
  lastLoadedAt: Date | null;
  killSwitch: boolean;
  businessId: string;
  effectivePersonId: string;
  setBusinessId: (id: string) => void;
  retry: () => void;
  canWrite: boolean;
}

export interface StoryView extends StoryStatusView {
  story: StorySnapshot;
}

const NOOP = () => {};

/** Safe status hook for shells, routers, and gates where `story` may still be loading. */
export function useStoryStatus(): StoryStatusView {
  const mockActive = isMockActive();
  const state = useStoryState();
  const demo = useDemo();
  const { personId } = useSessionState();
  const live = useLiveStoryContext();

  useEffect(() => {
    if (!mockActive && !live.activated) {
      live.activate();
    }
  }, [mockActive, live]);

  const requested = requestedDate(demo.on, state);
  const mockStory = useMemo(
    () => (mockActive ? buildSnapshot(state, requested) : null),
    [mockActive, state, requested]
  );
  const emptyState = useMemo(() => emptyStoryState(state.date), [state.date]);

  if (mockActive) {
    const story = mockStory!;
    const me = story.people.find((p) => p.id === personId) ?? null;
    return {
      story,
      state,
      me,
      meProfile: null,
      outsideWindow: clampToWindow(requested) !== requested,
      loading: false,
      waking: false,
      error: null,
      lastLoadedAt: null,
      killSwitch: false,
      businessId: story.business.id,
      effectivePersonId: personId ?? "ramesh",
      setBusinessId: NOOP,
      retry: NOOP,
      canWrite: true,
    };
  }

  const liveStory = live.story;
  const me =
    live.meProfile?.person ??
    (liveStory ? liveStory.people.find((p) => p.id === live.effectivePersonId) ?? null : null);
  const outsideWindow = liveStory
    ? live.requestedAsOf < liveStory.dataWindow.from || live.requestedAsOf > liveStory.dataWindow.to
    : false;

  return {
    story: liveStory,
    state: emptyState,
    me,
    meProfile: live.meProfile,
    outsideWindow,
    loading: live.loading,
    waking: live.waking,
    error: live.error,
    lastLoadedAt: live.lastLoadedAt,
    killSwitch: live.killSwitch,
    businessId: live.businessId,
    effectivePersonId: live.effectivePersonId,
    setBusinessId: live.setBusinessId,
    retry: live.retry,
    canWrite: false,
  };
}

export function useStory(): StoryView {
  const status = useStoryStatus();
  if (!status.story) {
    throw new Error("useStory() called before story snapshot finished loading; render inside MockGate or use useStoryStatus().");
  }
  return status as StoryView;
}

/** Records an action by the signed-in person, on today's (or the demo's) date. */
export function act(action: Action) {
  if (!isMockActive()) {
    throw new Error("Writes are disabled in live mode until F-04.");
  }
  const state = storyStore.get();
  const on = clampToWindow(requestedDate(demoStore.get().on, state));
  const by = sessionStore.get().personId ?? "unknown";
  applyAction(action, { by, on });
}

// ---------- Selectors ----------

export function billById(story: StorySnapshot, id: string): Bill {
  const bill = story.bills.find((b) => b.id === id);
  if (!bill) throw new Error(`Unknown bill ${id}`);
  return bill;
}

export function supplierById(story: StorySnapshot, id: string): Supplier {
  const supplier = story.suppliers.find((s) => s.id === id);
  if (!supplier) throw new Error(`Unknown supplier ${id}`);
  return supplier;
}

export function personById(story: StorySnapshot, id?: string): Person | undefined {
  return story.people.find((p) => p.id === id);
}

/** The first person with a role, e.g. the business's bookkeeper. */
export function personByRole(story: StorySnapshot, role: Person["role"]): Person | undefined {
  return story.people.find((p) => p.role === role);
}

export function caseById(story: StorySnapshot, id: string): Case | undefined {
  return story.cases.find((c) => c.id === id);
}

export function chaseCases(story: StorySnapshot): ChaseCase[] {
  return story.cases.filter((c): c is ChaseCase => c.kind === "supplier_chase");
}

export function unknownCases(story: StorySnapshot): UnknownRecordCase[] {
  return story.cases.filter((c): c is UnknownRecordCase => c.kind === "unknown_record");
}

export function rateCases(story: StorySnapshot): RateCase[] {
  return story.cases.filter((c): c is RateCase => c.kind === "rate_mismatch");
}

/** The case behind this month's "stuck" figure (the khata page's red line). */
export function stuckCase(story: StorySnapshot): ChaseCase | undefined {
  const id = story.month.stuckCaseIds[0];
  const c = id ? caseById(story, id) : undefined;
  return c?.kind === "supplier_chase" ? c : undefined;
}

/** The supplier a case is about (a chase or a rate mismatch); unknown records have none on file. */
export function supplierOfCase(story: StorySnapshot, c: Case): Supplier | undefined {
  if (c.kind === "supplier_chase") return supplierById(story, c.supplierId);
  if (c.kind === "rate_mismatch") return supplierById(story, billById(story, c.billId).supplierId);
  return undefined;
}

/** The owner's own steps with one supplier message: WhatsApp opened, then "Yes, sent". */
export function messageStatus(state: StoryState, caseId: string, round: 1 | 2): { opened?: Stamp; sent?: Stamp } {
  const key = messageKey(caseId, round);
  return { opened: state.opened[key], sent: state.sent[key] };
}

// ---------- The agentic layer (P3) ----------

/**
 * The Decision Card behind a step, as "Why did you do this?" shows it. Mock: a fixture table.
 * API: `GET /api/decisions/{id}` (see the data contract).
 */
export function decisionById(id: string | undefined): DecisionView | undefined {
  return id ? DECISIONS[id] : undefined;
}

export function pendingProposals(story: StorySnapshot): Proposal[] {
  return (story.proposals ?? []).filter((p) => p.status === "pending");
}

export function ruleById(story: StorySnapshot, id: string | undefined): LearnedRule | undefined {
  return id ? story.learnedRules?.find((r) => r.id === id) : undefined;
}

/** Newest first, for the "What Kaaval did" feed. */
export function feedNewestFirst(story: StorySnapshot): FeedItem[] {
  return [...(story.feed ?? [])].reverse();
}

/** Owner routes for a case. Every case flow is reachable from its id alone. */
export const caseHref = {
  open: (id: string) => `/case/${id}`,
  send: (id: string, round: 1 | 2 = 1, edit = false) =>
    `/case/${id}/send${round === 2 || edit ? "?" : ""}${round === 2 ? "round=2" : ""}${round === 2 && edit ? "&" : ""}${edit ? "edit=1" : ""}`,
  why: (id: string) => `/case/${id}/why`,
  closed: (id: string) => `/case/${id}/closed`,
};

/** The owner's "What Kaaval did" screen. */
export const ACTIVITY_HREF = "/activity";
