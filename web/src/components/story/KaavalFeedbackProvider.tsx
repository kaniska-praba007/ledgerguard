"use client";

import { createContext, useCallback, useContext, useEffect, useMemo, useRef, useState } from "react";
import { useLocale, useTranslations } from "next-intl";
import { usePathname, useRouter } from "@/i18n/navigation";
import { useSession } from "@/components/session/SessionProvider";
import type { LiveCaFlag } from "@/lib/api/story";
import { useHydrated } from "@/lib/browser-store";
import { isMockActive } from "@/lib/env";
import { resetStory, type StoryState } from "@/lib/mock/story/store";
import { chooseLang, signInAs } from "@/lib/session/session";
import { STORY_STEPS } from "@/lib/story/story-steps";
import { formatStoryDate } from "@/lib/story/format";
import { billById, caseById, personById, personByRole, supplierById, useStoryStatus } from "@/lib/story/repo";
import type { Lang, Proposal, StorySnapshot } from "@/lib/story/types";
import { KaavalToast, type KaavalToastItem } from "./KaavalToast";
import { KaavalTour } from "./KaavalTour";

export const TOUR_SESSION_KEY = "lg.kaaval.tour.v1";
const TOAST_AUTO_DISMISS_MS = 5000;

export interface PracticeActivityItem {
  id: string;
  fileName: string;
  at: string;
}

interface KaavalFeedbackContextValue {
  notifyPracticeUpload: (fileName: string) => void;
  practiceItems: PracticeActivityItem[];
  registerOpenSheet: () => () => void;
  restartStoryTour: () => void;
}

const KaavalFeedbackContext = createContext<KaavalFeedbackContextValue | null>(null);

export function useKaavalFeedback(): KaavalFeedbackContextValue | null {
  return useContext(KaavalFeedbackContext);
}

function isOwnerRoute(pathname: string): boolean {
  return (
    pathname === "/khata" ||
    pathname.startsWith("/khata/") ||
    pathname === "/needs" ||
    pathname.startsWith("/needs/") ||
    pathname === "/activity" ||
    pathname.startsWith("/activity/") ||
    pathname === "/capture" ||
    pathname.startsWith("/capture/") ||
    pathname.startsWith("/case/")
  );
}

function supplierNameForProposal(story: StorySnapshot, p: Proposal): string {
  if (p.params?.supplierId) {
    const sup = story.suppliers.find((s) => s.id === p.params?.supplierId);
    if (sup) return sup.name;
  }
  if (p.caseId) {
    const c = caseById(story, p.caseId);
    if (c && "supplierId" in c) {
      const sup = story.suppliers.find((s) => s.id === c.supplierId);
      if (sup) return sup.name;
    }
    if (c && "billId" in c) {
      const bill = story.bills.find((b) => b.id === c.billId);
      if (bill) {
        const sup = story.suppliers.find((s) => s.id === bill.supplierId);
        if (sup) return sup.name;
      }
    }
  }
  if (p.params?.billId) {
    const bill = story.bills.find((b) => b.id === p.params?.billId);
    if (bill) {
      const sup = story.suppliers.find((s) => s.id === bill.supplierId);
      if (sup) return sup.name;
    }
  }
  return "";
}

interface SnapshotBaseline {
  key: string;
  approvedIds: Set<string>;
  supplierSaidIds: Set<string>;
  caDecidedIds: Set<string>;
  rateClosedIds: Set<string>;
  ruleAppliedIds: Set<string>;
  closedNotified: boolean;
}

function buildBaseline(key: string, story: StorySnapshot, state: StoryState, mockActive: boolean): SnapshotBaseline {
  const approvedIds = new Set(
    (story.proposals ?? []).filter((p) => p.status === "approved").map((p) => p.id)
  );
  const supplierSaidIds = new Set<string>();
  for (const c of story.cases) {
    if (c.kind === "supplier_chase") {
      for (const ev of c.events ?? []) {
        if (ev.kind === "supplier_said") {
          supplierSaidIds.add(`${c.id}:${ev.at}:${ev.time ?? ""}:${ev.note}`);
        }
      }
    }
  }
  const caDecidedIds = new Set(
    story.caFlags
      .filter((f) => Boolean(mockActive ? state.caDecisions[f.id] : (f as LiveCaFlag).decision))
      .map((f) => f.id)
  );
  const rateClosedIds = new Set(
    story.cases
      .filter((c) => c.kind === "rate_mismatch" && (c.status === "closed" || (mockActive && Boolean(state.caseClosed?.[c.id]))))
      .map((c) => c.id)
  );
  const ruleAppliedIds = new Set(
    (story.feed ?? []).filter((f) => f.kind === "rule_applied").map((f) => f.id)
  );
  return {
    key,
    approvedIds,
    supplierSaidIds,
    caDecidedIds,
    rateClosedIds,
    ruleAppliedIds,
    closedNotified: Boolean(story.close),
  };
}

export function clearTourSessionFlag(): void {
  if (typeof window === "undefined") return;
  try {
    window.sessionStorage.removeItem(TOUR_SESSION_KEY);
  } catch {
    // Ignore storage errors in restricted contexts.
  }
}

function readTourDismissed(): boolean {
  if (typeof window === "undefined") return true;
  try {
    return window.sessionStorage.getItem(TOUR_SESSION_KEY) === "1";
  } catch {
    return false;
  }
}

function writeTourDismissed(): void {
  if (typeof window === "undefined") return;
  try {
    window.sessionStorage.setItem(TOUR_SESSION_KEY, "1");
  } catch {
    // Ignore storage errors in restricted contexts.
  }
}

/**
 * Coordinates KaavalToast, KaavalSheet occupancy, and the session-scoped 3-step KaavalTour.
 * Guarantees at most one pop-up surface at any time, driven strictly by real events.
 */
export function KaavalFeedbackProvider({ children }: { children: React.ReactNode }) {
  const tToasts = useTranslations("story.toasts");
  const locale = useLocale();
  const pathname = usePathname();
  const router = useRouter();
  const hydrated = useHydrated();
  const { leaving, setDemoDate } = useSession();
  const { story, state, me, killSwitch, actionError, businessId, resetGeneration } = useStoryStatus();
  const mockActive = isMockActive();

  const [queue, setQueue] = useState<KaavalToastItem[]>([]);
  const [practiceItems, setPracticeItems] = useState<PracticeActivityItem[]>([]);
  const [openSheetCount, setOpenSheetCount] = useState(0);
  const [tourDismissed, setTourDismissed] = useState(false);
  const [tourRunId, setTourRunId] = useState(0);

  const sheetOpen = openSheetCount > 0;
  const registerOpenSheet = useCallback(() => {
    setOpenSheetCount((c) => c + 1);
    return () => setOpenSheetCount((c) => Math.max(0, c - 1));
  }, []);

  const baselineRef = useRef<SnapshotBaseline | null>(null);
  const closedPeriodsNotifiedRef = useRef<Set<string>>(new Set());
  const lastActionErrorRef = useRef<Error | null>(null);

  const ownerScreen = isOwnerRoute(pathname);
  const isStoryRoute = pathname !== "/" && pathname !== "/start";
  const showTour =
    hydrated &&
    !leaving &&
    mockActive &&
    isStoryRoute &&
    Boolean(story) &&
    !killSwitch &&
    !tourDismissed &&
    !readTourDismissed();

  const restartStoryTour = useCallback(() => {
    if (!mockActive) return;
    const first = STORY_STEPS[0];
    clearTourSessionFlag();
    resetStory();
    chooseLang(first.personId, locale as Lang);
    signInAs(first.personId);
    setDemoDate(first.demoDate);
    setTourDismissed(false);
    setTourRunId((n) => n + 1);
    router.push(first.route, { locale });
  }, [locale, mockActive, router, setDemoDate]);

  const enqueueToast = useCallback((item: KaavalToastItem) => {
    setQueue((prev) => {
      const deduped = prev.filter((x) => x.id !== item.id);
      return [...deduped, item];
    });
  }, []);

  const dismissCurrent = useCallback(() => {
    setQueue((prev) => prev.slice(1));
  }, []);

  const notifyPracticeUpload = useCallback(
    (fileName: string) => {
      const now = new Date();
      const at = `${now.getFullYear()}-${String(now.getMonth() + 1).padStart(2, "0")}-${String(now.getDate()).padStart(2, "0")}`;
      const id = `practice-${now.getTime()}-${fileName}`;
      setPracticeItems((prev) => [{ id, fileName, at }, ...prev]);
      enqueueToast({
        id,
        state: "done",
        message: tToasts("practiceUpload"),
        activityHref: "/activity",
      });
    },
    [enqueueToast, tToasts]
  );

  // Observe real snapshot transitions for event toasts.
  useEffect(() => {
    if (!story) return;
    const scopeKey = `${businessId}|${resetGeneration}`;
    const prev = baselineRef.current;

    if (!prev || prev.key !== scopeKey) {
      const init = buildBaseline(scopeKey, story, state, mockActive);
      baselineRef.current = init;
      if (story.close) {
        closedPeriodsNotifiedRef.current.add(`${scopeKey}|${story.month.period}`);
      }
      return;
    }

    const next = buildBaseline(scopeKey, story, state, mockActive);
    const pendingToasts: KaavalToastItem[] = [];

    // 1. Proposal approved (verified)
    for (const p of story.proposals ?? []) {
      if (p.status === "approved" && !prev.approvedIds.has(p.id) && p.decided) {
        const approver = personById(story, p.decided.by)?.name ?? me?.name ?? "";
        const date = formatStoryDate(p.decided.on, locale, "day");
        const supplier = supplierNameForProposal(story, p);
        if (approver && supplier) {
          pendingToasts.push({
            id: `approved:${p.id}`,
            state: "done",
            message: tToasts("approved", { name: approver, date, supplier }),
            activityHref: "/activity",
          });
        }
      }
    }

    // 2. Supplier replied / says added (watch)
    for (const c of story.cases) {
      if (c.kind === "supplier_chase") {
        for (const ev of c.events ?? []) {
          const evKey = `${c.id}:${ev.at}:${ev.time ?? ""}:${ev.note}`;
          if (ev.kind === "supplier_said" && !prev.supplierSaidIds.has(evKey)) {
            const supplier = supplierById(story, c.supplierId)?.name ?? "";
            if (supplier) {
              pendingToasts.push({
                id: `supplier_said:${evKey}`,
                state: "working",
                message: tToasts("supplierAdded", { supplier }),
                activityHref: "/activity",
              });
            }
          }
        }
      }
    }

    // 3. CA decided (review)
    for (const rawFlag of story.caFlags) {
      const flag = rawFlag as LiveCaFlag;
      const decision = mockActive ? state.caDecisions[flag.id] : flag.decision;
      if (decision && !prev.caDecidedIds.has(flag.id)) {
        const caName =
          personById(story, decision.by)?.name ??
          personByRole(story, "ca")?.name ??
          "";
        if (caName) {
          pendingToasts.push({
            id: `ca_decided:${flag.id}`,
            state: "done",
            message: tToasts("caDecided", { caName }),
            activityHref: "/activity",
          });
        }
      }
    }
    for (const c of story.cases) {
      const mockClosed = mockActive ? state.caseClosed?.[c.id] : undefined;
      if (c.kind === "rate_mismatch" && (c.status === "closed" || Boolean(mockClosed)) && !prev.rateClosedIds.has(c.id)) {
        const caName =
          (mockClosed ? personById(story, mockClosed.by)?.name : undefined) ??
          (c.passportClosed ? personById(story, c.passportClosed.by)?.name : undefined) ??
          personByRole(story, "ca")?.name ??
          "";
        if (caName) {
          pendingToasts.push({
            id: `rate_closed:${c.id}`,
            state: "done",
            message: tToasts("caDecided", { caName }),
            activityHref: "/activity",
          });
        }
      }
    }

    // 4. Learned match (verified)
    for (const item of story.feed ?? []) {
      if (item.kind === "rule_applied" && !prev.ruleAppliedIds.has(item.id)) {
        const refBill =
          (item.params?.billId ? billById(story, item.params.billId) : undefined) ??
          story.bills.find((b) => item.evidenceRefs.includes(b.id));
        const billNo = refBill?.invoiceNumber ?? "";
        if (billNo) {
          pendingToasts.push({
            id: `rule_applied:${item.id}`,
            state: "done",
            message: tToasts("learnedMatch", { billNo }),
            activityHref: "/activity",
          });
        }
      }
    }

    // 5. Month closed, once per period (verified)
    const closeKey = `${scopeKey}|${story.month.period}`;
    if (story.close && !prev.closedNotified && !closedPeriodsNotifiedRef.current.has(closeKey)) {
      closedPeriodsNotifiedRef.current.add(closeKey);
      const month = formatStoryDate(`${story.month.period}-01`, locale, "month");
      const caName =
        (story.close.caSignedOff ? personById(story, story.close.caSignedOff.by)?.name : undefined) ??
        personByRole(story, "ca")?.name ??
        "";
      if (month && caName) {
        pendingToasts.push({
          id: `month_closed:${closeKey}`,
          state: "done",
          message: tToasts("monthClosed", { month, caName }),
          activityHref: "/activity",
        });
      }
    }

    baselineRef.current = next;

    if (pendingToasts.length > 0) {
      const id = window.setTimeout(() => {
        for (const item of pendingToasts) enqueueToast(item);
      }, 0);
      return () => window.clearTimeout(id);
    }
  }, [story, state, mockActive, businessId, resetGeneration, me?.name, locale, tToasts, enqueueToast]);

  // Surface persistent assertive error toast when act() fails.
  useEffect(() => {
    if (!actionError) {
      if (lastActionErrorRef.current !== null) {
        lastActionErrorRef.current = null;
        const id = window.setTimeout(() => {
          setQueue((prev) => prev.filter((x) => !x.id.startsWith("action-error:")));
        }, 0);
        return () => window.clearTimeout(id);
      }
      return;
    }
    if (lastActionErrorRef.current === actionError) return;
    lastActionErrorRef.current = actionError;
    const id = window.setTimeout(() => {
      enqueueToast({
        id: `action-error:${Date.now()}`,
        state: "failed",
        isError: true,
        message: tToasts("actionFailed"),
        activityHref: "/activity",
      });
    }, 0);
    return () => window.clearTimeout(id);
  }, [actionError, enqueueToast, tToasts]);

  const activeToast = ownerScreen && !showTour && !sheetOpen && !killSwitch ? (queue[0] ?? null) : null;

  // Auto-dismiss non-error toasts after 5s.
  useEffect(() => {
    if (!activeToast || activeToast.isError) return;
    const id = window.setTimeout(() => {
      dismissCurrent();
    }, TOAST_AUTO_DISMISS_MS);
    return () => window.clearTimeout(id);
  }, [activeToast, dismissCurrent]);

  const value = useMemo<KaavalFeedbackContextValue>(
    () => ({ notifyPracticeUpload, practiceItems, registerOpenSheet, restartStoryTour }),
    [notifyPracticeUpload, practiceItems, registerOpenSheet, restartStoryTour]
  );

  return (
    <KaavalFeedbackContext.Provider value={value}>
      {children}
      <KaavalToast toast={activeToast} onDismiss={dismissCurrent} />
      <KaavalTour
        key={tourRunId}
        open={showTour}
        onDone={() => {
          writeTourDismissed();
          setTourDismissed(true);
        }}
      />
    </KaavalFeedbackContext.Provider>
  );
}
