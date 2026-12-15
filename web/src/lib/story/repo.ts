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
import { useSession } from "@/components/session/SessionProvider";
import { dispatchLiveAction, useLiveStoryContext } from "@/components/story/StoryProvider";
import type { Me, StoryApiError } from "@/lib/api/story";
import { useDemo, demoStore } from "@/lib/demo/demo";
import { isMockActive } from "@/lib/env";
import { DECISIONS } from "@/lib/mock/sample/sri-murugan-agent";
import { applyAction } from "@/lib/mock/story/actions";
import { buildSnapshot, clampToWindow } from "@/lib/mock/story/snapshot";
import { DEFAULT_STORY_DATE, messageKey, storyStore, useStoryState, type Stamp, type StoryDate, type StoryState } from "@/lib/mock/story/store";
import { sessionStore } from "@/lib/session/session";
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
  ProposalKind,
  RateCase,
  Role,
  StorySnapshot,
  Supplier,
  UnknownRecordCase,
} from "./types";

/** Today's date where the person is, as yyyy-mm-dd. */
export function todayIso(): IsoDate {
  const now = new Date();
  return `${now.getFullYear()}-${String(now.getMonth() + 1).padStart(2, "0")}-${String(now.getDate()).padStart(2, "0")}`;
}

function requestedDate(
  demoOn: boolean,
  state: StoryState,
  sessionDemoDate: StoryDate | null,
  mode: "mock" | "sample" | "own"
): IsoDate {
  if (demoOn) return state.date;
  if (sessionDemoDate) return sessionDemoDate;
  return mode === "own" ? todayIso() : DEFAULT_STORY_DATE;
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
  acting: boolean;
  actionError: StoryApiError | Error | null;
  clearActionError: () => void;
  lastLoadedAt: Date | null;
  killSwitch: boolean;
  businessId: string;
  effectivePersonId: string;
  setBusinessId: (id: string) => void;
  resetGeneration: number;
  applyDemoReset: (newBusinessId: string) => void;
  retry: () => void;
  act: (action: Action) => Promise<boolean>;
  canWrite: boolean;
  /** Hydration-safe Prototype ("mock") mode flag backed by SessionProvider. */
  mockActive: boolean;
}

export interface StoryView extends StoryStatusView {
  story: StorySnapshot;
}

const NOOP = () => {};

/** Safe status hook for shells, routers, and gates where `story` may still be loading. */
export function useStoryStatus(): StoryStatusView {
  const { mode, session } = useSession();
  const mockActive = mode === "mock";
  const state = useStoryState();
  const demo = useDemo();
  const personId = session.personId;
  const live = useLiveStoryContext();

  useEffect(() => {
    if (!mockActive && !live.activated) {
      live.activate();
    }
  }, [mockActive, live]);

  const requested = mockActive
    ? (demo.on ? state.date : (session.demoDate ?? state.date))
    : requestedDate(demo.on, state, session.demoDate, mode);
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
      acting: false,
      actionError: null,
      clearActionError: NOOP,
      lastLoadedAt: null,
      killSwitch: false,
      businessId: story.business.id,
      effectivePersonId: personId ?? "ramesh",
      setBusinessId: NOOP,
      resetGeneration: 0,
      applyDemoReset: NOOP,
      retry: NOOP,
      act,
      canWrite: true,
      mockActive: true,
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
    acting: live.acting,
    actionError: live.actionError,
    clearActionError: live.clearActionError,
    lastLoadedAt: live.lastLoadedAt,
    killSwitch: live.killSwitch,
    businessId: live.businessId,
    effectivePersonId: live.effectivePersonId,
    setBusinessId: live.setBusinessId,
    resetGeneration: live.resetGeneration,
    applyDemoReset: live.applyDemoReset,
    retry: live.retry,
    act: live.performAction,
    canWrite: true,
    mockActive: false,
  };
}

export function useStory(): StoryView {
  const status = useStoryStatus();
  if (!status.story) {
    throw new Error("useStory() called before story snapshot finished loading; render inside LiveSnapshotBoundary or use useStoryStatus().");
  }
  return status as StoryView;
}

/** Records an action by the signed-in person, on today's (or the demo's) date. */
export function act(action: Action): Promise<boolean> {
  if (!isMockActive()) {
    return dispatchLiveAction(action);
  }
  const state = storyStore.get();
  const s = sessionStore.get();
  const on = clampToWindow(requestedDate(demoStore.get().on, state, s.demoDate, s.mode ?? "sample"));
  const by = s.personId ?? "unknown";
  applyAction(action, { by, on });
  return Promise.resolve(true);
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

export function caseRefOfProposal(p: Proposal): string | undefined {
  if (p.caseId) return p.caseId;
  if (p.params?.billId) return `gstin-${p.params.billId}`;
  return undefined;
}

export function findSendProposal(story: StorySnapshot, caseId: string, round: 1 | 2): Proposal | undefined {
  return (story.proposals ?? []).find(
    (p) => p.kind === "send_chase" && caseRefOfProposal(p) === caseId && (p.params?.round ?? 1) === round
  );
}

/**
 * Approval, WhatsApp-opened, and sent stamps for a chase/rate message.
 * Reads mock `StoryState` in mock mode and live `StorySnapshot` (`proposals`, `events`, `feed`) in live mode.
 */
export function liveMessageStatus(
  story: StorySnapshot,
  state: StoryState,
  caseId: string,
  round: 1 | 2,
  mockActive?: boolean
): { approved?: Stamp; opened?: Stamp; sent?: Stamp } {
  if (mockActive ?? isMockActive()) {
    return messageStatus(state, caseId, round);
  }
  const proposal = findSendProposal(story, caseId, round);
  const approved: Stamp | undefined =
    proposal?.status === "approved" && proposal.decided ? proposal.decided : undefined;

  const foundCase = caseById(story, caseId);
  let opened: Stamp | undefined;
  if (foundCase && (foundCase.kind === "supplier_chase" || foundCase.kind === "rate_mismatch")) {
    const events = "events" in foundCase ? (foundCase as ChaseCase).events ?? [] : [];
    const wantKind = foundCase.kind === "supplier_chase" && round === 2 ? "rechase_opened" : "chase_opened";
    const ev = [...events].reverse().find((e) => e.kind === wantKind);
    if (ev) {
      opened = { by: ev.by ?? "owner", on: ev.at, time: ev.time ?? "" };
    }
  } else if (caseId.startsWith("gstin-")) {
    const ev = [...(story.feed ?? [])]
      .reverse()
      .find((f) => f.kind === "person_acted" && !f.caseId && f.evidenceRefs[0] === "message_opened");
    if (ev) {
      opened = { by: ev.actor.id, on: ev.at, time: ev.time ?? "" };
    }
  }

  const sentFeed = [...(story.feed ?? [])]
    .reverse()
    .find(
      (f) =>
        f.kind === "person_acted" &&
        f.evidenceRefs[0] === "message_sent" &&
        (caseId.startsWith("gstin-") ? !f.caseId : f.caseId === caseId) &&
        (round === 1 || !opened || f.at >= opened.on)
    );
  const sent: Stamp | undefined = sentFeed
    ? { by: sentFeed.actor.id, on: sentFeed.at, time: sentFeed.time ?? "" }
    : undefined;

  return { approved, opened, sent };
}

export function liveCallChosen(
  story: StorySnapshot,
  state: StoryState,
  caseId: string,
  mockActive?: boolean
): Stamp | undefined {
  if (mockActive ?? isMockActive()) return state.callChosen;
  const ev = [...(story.feed ?? [])]
    .reverse()
    .find((f) => f.kind === "person_acted" && f.caseId === caseId && f.evidenceRefs[0] === "call_chosen");
  return ev ? { by: ev.actor.id, on: ev.at, time: ev.time ?? "" } : undefined;
}

export function liveCaptureSaved(
  story: StorySnapshot,
  state: StoryState,
  mockActive?: boolean
): Stamp | undefined {
  if (mockActive ?? isMockActive()) return state.captureConfirmed;
  const ev = [...(story.feed ?? [])]
    .reverse()
    .find((f) => f.kind === "person_acted" && f.evidenceRefs[0] === "capture_confirmed");
  return ev ? { by: ev.actor.id, on: ev.at, time: ev.time ?? "" } : undefined;
}

export function liveDepositConfirmed(
  story: StorySnapshot,
  state: StoryState,
  mockActive?: boolean
): Stamp | undefined {
  if (mockActive ?? isMockActive()) return state.depositConfirmed;
  const ev = [...(story.feed ?? [])]
    .reverse()
    .find((f) => f.kind === "person_acted" && f.evidenceRefs[0] === "deposit_confirmed");
  return ev ? { by: ev.actor.id, on: ev.at, time: ev.time ?? "" } : undefined;
}

export function isChaseClosed(chase: ChaseCase): boolean {
  return !!chase.verifiedOn;
}

export function supplierSaidEvent(chase: ChaseCase) {
  return [...(chase.events ?? [])].reverse().find((e) => e.kind === "supplier_said") ?? null;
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

const PROPOSAL_URGENCY: Record<ProposalKind, number> = {
  send_chase: 0,
  ims_action: 1,
  confirm_reading: 2,
  confirm_match: 3,
  remember_rule: 4,
  close_case: 5,
  upload_needed: 6,
};

function proposalDeadline(story: StorySnapshot, p: Proposal): IsoDate | null {
  if (p.params?.date) return p.params.date;
  if (!p.caseId) return null;
  const c = caseById(story, p.caseId);
  if (!c) return null;
  if (c.kind === "supplier_chase") return c.fixBy;
  if (c.kind === "unknown_record") return c.deemedAcceptOn;
  return null;
}

/**
 * Pending proposals and questions for `role`, matching Telegram's `/needs` filter,
 * sorted by earliest deadline (proposal date or linked case cut-off), then kind, then `at`.
 * Returns `[]` if `role` is not yet known.
 */
export function needsForRole(story: StorySnapshot, role: Role | undefined): Proposal[] {
  if (!role) return [];
  const items = (story.proposals ?? []).filter(
    (p) => p.status === "pending" && p.approverRoles.includes(role)
  );
  return [...items].sort((a, b) => {
    const da = proposalDeadline(story, a);
    const db = proposalDeadline(story, b);
    if (da && db) {
      const cmp = da.localeCompare(db);
      if (cmp !== 0) return cmp;
    } else if (da || db) {
      return da ? -1 : 1;
    }
    const ka = PROPOSAL_URGENCY[a.kind] ?? 99;
    const kb = PROPOSAL_URGENCY[b.kind] ?? 99;
    if (ka !== kb) return ka - kb;
    return a.at.localeCompare(b.at);
  });
}

/** Earliest upcoming check date from `snapshot.plan`, for the empty state on `/needs`. */
export function nextCheckDate(story: StorySnapshot): IsoDate | undefined {
  const upcoming = (story.plan ?? [])
    .filter((item) => item.status !== "done" && item.status !== "skipped")
    .sort((a, b) => a.dueOn.localeCompare(b.dueOn));
  return upcoming[0]?.dueOn;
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
