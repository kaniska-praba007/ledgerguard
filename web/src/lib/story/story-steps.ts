import type { StoryState } from "../mock/story/store";
import type {
  Action,
  CalendarMarkKind,
  ChaseCase,
  Lang,
  PersonId,
  RateCase,
  StorySnapshot,
  UnknownRecordCase,
} from "./types";

export const TOTAL_STORY_CHAPTERS = 7;

export type StoryStepPose = "wave" | "analyze" | "watch" | "needs-you" | "audit" | "review" | "verified";

export interface StoryStepConfig {
  id: string;
  chapter: number;
  demoDate: "2026-12-09" | "2026-12-10" | "2026-12-11" | "2026-12-14" | "2026-12-20" | "2027-01-14";
  personId: PersonId;
  route: string;
  anchor: string;
  pose: StoryStepPose;
  titleKey: string;
  bodyKey: string;
  action?: {
    id: string;
    labelKey: string;
    doneKey: string;
    waitingHintKey: string;
    isDone: (story: StorySnapshot, state: StoryState) => boolean;
    run: (story: StorySnapshot, act: (action: Action) => Promise<boolean>) => Promise<boolean>;
  };
}

export const STORY_STEPS: StoryStepConfig[] = [
  {
    id: "ch1-ramesh",
    chapter: 1,
    demoDate: "2026-12-09",
    personId: "ramesh",
    route: "/khata",
    anchor: "khata-payable",
    pose: "wave",
    titleKey: "steps.ch1Title",
    bodyKey: "steps.ch1Body",
  },
  {
    id: "ch2-bills",
    chapter: 2,
    demoDate: "2026-12-09",
    personId: "ramesh",
    route: "/activity",
    anchor: "activity-feed",
    pose: "analyze",
    titleKey: "steps.ch2Title",
    bodyKey: "steps.ch2Body",
  },
  {
    id: "ch3-dates",
    chapter: 3,
    demoDate: "2026-12-09",
    personId: "ramesh",
    route: "/khata",
    anchor: "month-strip",
    pose: "watch",
    titleKey: "steps.ch3Title",
    bodyKey: "steps.ch3Body",
  },
  {
    id: "ch4-found",
    chapter: 4,
    demoDate: "2026-12-09",
    personId: "ramesh",
    route: "/khata",
    anchor: "open-items",
    pose: "audit",
    titleKey: "steps.ch4FoundTitle",
    bodyKey: "steps.ch4FoundBody",
  },
  {
    id: "ch4-trace",
    chapter: 4,
    demoDate: "2026-12-09",
    personId: "ramesh",
    route: "/case/case-0457?trace=1",
    anchor: "agent-trace",
    pose: "audit",
    titleKey: "steps.ch4TraceTitle",
    bodyKey: "steps.ch4TraceBody",
  },
  {
    id: "ch5-approve",
    chapter: 5,
    demoDate: "2026-12-09",
    personId: "ramesh",
    route: "/case/case-0457/send?round=1",
    anchor: "approve-chase",
    pose: "needs-you",
    titleKey: "steps.ch5ApproveTitle",
    bodyKey: "steps.ch5ApproveBody",
    action: {
      id: "approve-0457",
      labelKey: "actions.doApprove",
      doneKey: "actions.approvedDone",
      waitingHintKey: "actions.waitApprove",
      isDone: (story, state) =>
        Boolean(
          state.opened["case-0457#1"] ||
            story.proposals?.some((p) => p.id === "prop-0457-1" && p.status === "approved")
        ),
      run: async (story, act) => {
        const chase = story.cases.find((c): c is ChaseCase => c.kind === "supplier_chase");
        const supplier = chase ? story.suppliers.find((s) => s.id === chase.supplierId) : undefined;
        return act({
          type: "message_opened",
          caseId: chase?.id ?? "case-0457",
          round: 1,
          lang: supplier?.lang ?? "kn",
        });
      },
    },
  },
  {
    id: "ch5-supplier-wait",
    chapter: 5,
    demoDate: "2026-12-09",
    personId: "ramesh",
    route: "/case/case-0457",
    anchor: "chase-card",
    pose: "watch",
    titleKey: "steps.ch5SupplierTitle",
    bodyKey: "steps.ch5SupplierBody",
  },
  {
    id: "ch5-tiles-ims",
    chapter: 5,
    demoDate: "2026-12-10",
    personId: "ramesh",
    route: "/case/ims-tiles",
    anchor: "reject-ims",
    pose: "needs-you",
    titleKey: "steps.ch5TilesTitle",
    bodyKey: "steps.ch5TilesBody",
    action: {
      id: "reject-tiles-ims",
      labelKey: "actions.doRejectIms",
      doneKey: "actions.rejectedImsDone",
      waitingHintKey: "actions.waitRejectIms",
      isDone: (story, state) => {
        const rec = story.cases.find((c): c is UnknownRecordCase => c.kind === "unknown_record");
        return Boolean(state.unknownChoice || rec?.decided);
      },
      run: async (_story, act) =>
        act({ type: "unknown_decided", caseId: "ims-tiles", choice: "reject" }),
    },
  },
  {
    id: "ch5-tiles-portal",
    chapter: 5,
    demoDate: "2026-12-11",
    personId: "lakshmi",
    route: "/desk",
    anchor: "portal-action",
    pose: "review",
    titleKey: "steps.ch5PortalTitle",
    bodyKey: "steps.ch5PortalBody",
    action: {
      id: "portal-tiles-reject",
      labelKey: "actions.doPortalReject",
      doneKey: "actions.portalDone",
      waitingHintKey: "actions.waitPortal",
      isDone: (story, state) => {
        const rec = story.cases.find((c): c is UnknownRecordCase => c.kind === "unknown_record");
        return Boolean(state.imsActedOnPortal || rec?.portalDone);
      },
      run: async (_story, act) => act({ type: "portal_action_recorded", caseId: "ims-tiles" }),
    },
  },
  {
    id: "ch5-ca-decide",
    chapter: 5,
    demoDate: "2026-12-14",
    personId: "prakash",
    route: "/ca",
    anchor: "ca-workspace",
    pose: "audit",
    titleKey: "steps.ch5CaDecideTitle",
    bodyKey: "steps.ch5CaDecideBody",
    action: {
      id: "ca-decide-tiles-and-rate",
      labelKey: "actions.doCaDecide",
      doneKey: "actions.caDecidedDone",
      waitingHintKey: "actions.waitCaDecide",
      isDone: (story, state) => {
        const rate = story.cases.find((c): c is RateCase => c.kind === "rate_mismatch");
        const tilesDecided = Boolean(state.caDecisions["p5-own-shop-tiles"]);
        const rateClosed = Boolean(
          rate && (state.caseClosed?.[rate.id] || rate.status === "closed")
        );
        return tilesDecided && rateClosed;
      },
      run: async (story, act) => {
        const ok1 = await act({
          type: "ca_decided",
          flagId: "p5-own-shop-tiles",
          option: "not_blocked",
          note: "Tiles replaced as shop repairs, expensed and not capitalised, so s.17(5)(d) doesn't apply. Credit kept.",
        });
        const rate = story.cases.find((c): c is RateCase => c.kind === "rate_mismatch");
        const ok2 = rate
          ? await act({
              type: "case_closed",
              caseId: rate.id,
              note: "Accepted printed rate; supplier credit note followed separately.",
            })
          : true;
        return ok1 && ok2;
      },
    },
  },
  {
    id: "ch5-ca-signoff",
    chapter: 5,
    demoDate: "2026-12-14",
    personId: "prakash",
    route: "/ca",
    anchor: "ca-workspace",
    pose: "verified",
    titleKey: "steps.ch5CaSignoffTitle",
    bodyKey: "steps.ch5CaSignoffBody",
    action: {
      id: "ca-signoff-nov",
      labelKey: "actions.doSignOff",
      doneKey: "actions.signedOffDone",
      waitingHintKey: "actions.waitSignOff",
      isDone: (_story, state) => Boolean(state.signedOff),
      run: async (story, act) =>
        act({
          type: "signed_off",
          period: story.month.period,
          note: "All November exception items reviewed and recorded.",
        }),
    },
  },
  {
    id: "ch6-0457-verified",
    chapter: 6,
    demoDate: "2027-01-14",
    personId: "ramesh",
    route: "/case/case-0457/closed",
    anchor: "closed-headline",
    pose: "verified",
    titleKey: "steps.ch6VerifiedTitle",
    bodyKey: "steps.ch6VerifiedBody",
  },
  {
    id: "ch6-learned",
    chapter: 6,
    demoDate: "2027-01-14",
    personId: "ramesh",
    route: "/activity",
    anchor: "learned-rules",
    pose: "review",
    titleKey: "steps.ch6LearnedTitle",
    bodyKey: "steps.ch6LearnedBody",
  },
  {
    id: "ch7-pack",
    chapter: 7,
    demoDate: "2027-01-14",
    personId: "ramesh",
    route: "/pack",
    anchor: "ca-pack-actions",
    pose: "verified",
    titleKey: "steps.ch7PackTitle",
    bodyKey: "steps.ch7PackBody",
  },
];

const INTL_LOCALES: Record<string, string> = {
  en: "en-IN",
  ta: "ta-IN",
  kn: "kn-IN",
  hi: "hi-IN",
};

function formatDate(iso: string, locale: string, style: "weekday" | "day" | "month" = "day"): string {
  const date = new Date(`${iso}T00:00:00Z`);
  if (Number.isNaN(date.getTime())) return iso;
  const base: Intl.DateTimeFormatOptions =
    style === "month"
      ? { month: "long", year: "numeric", timeZone: "UTC" }
      : style === "weekday"
        ? { weekday: locale === "en" ? "short" : "long", day: "numeric", month: "short", timeZone: "UTC" }
        : { day: "numeric", month: "short", timeZone: "UTC" };
  return new Intl.DateTimeFormat(INTL_LOCALES[locale] ?? "en-IN", base).format(date);
}

function formatRupees(value: string): string {
  const num = Number(value);
  if (!Number.isFinite(num)) return `₹${value}`;
  return new Intl.NumberFormat("en-IN", {
    style: "currency",
    currency: "INR",
    maximumFractionDigits: value.includes(".") && !value.endsWith(".00") ? 2 : 0,
  }).format(num);
}

function formatPct(raw: string): string {
  return `${raw.replace(/\.0+$/, "")}%`;
}

function markDate(story: StorySnapshot, kind: CalendarMarkKind): string {
  return story.calendar.marks.find((m) => m.kind === kind)?.date ?? "";
}

export interface StoryStepParamExtras {
  novToPay?: string;
  novIfFixed?: string;
  portalExpectedOn?: string;
  /** Credit and payable the month moves to if the CA keeps the tiles credit (shown before the tap). */
  creditIfTilesKept?: string;
  toPayIfTilesKept?: string;
}

export function storyStepParams(
  story: StorySnapshot,
  locale: Lang | string,
  extras: StoryStepParamExtras = {}
): Record<string, string | number> {
  const d = (iso: string, style: "weekday" | "day" | "month" = "day") =>
    formatDate(iso, locale, style);

  const owner = story.people.find((p) => p.role === "owner");
  const bookkeeper = story.people.find((p) => p.role === "bookkeeper");
  const ca = story.people.find((p) => p.role === "ca");
  const chase = story.cases.find((c): c is ChaseCase => c.kind === "supplier_chase");
  const rate = story.cases.find((c): c is RateCase => c.kind === "rate_mismatch");
  const unknown = story.cases.find((c): c is UnknownRecordCase => c.kind === "unknown_record");

  const chaseBill = chase ? story.bills.find((b) => b.id === chase.billId) : undefined;
  const chaseSupplier = chase ? story.suppliers.find((s) => s.id === chase.supplierId) : undefined;
  const rateBill = rate ? story.bills.find((b) => b.id === rate.billId) : undefined;
  const gstinBill = story.bills.find((b) => b.id === "hosur-007" || b.invoiceNumber === "A-117");
  const learnedRule = story.learnedRules?.[0];

  const cutoffIso = markDate(story, "supplier_cutoff");
  const govListIso = markDate(story, "gov_list");
  const payByIso = markDate(story, "pay_by");
  const nextGovIso = markDate(story, "next_gov_list");

  return {
    ownerName: owner?.name ?? "",
    bookkeeperName: bookkeeper?.name ?? "",
    caName: ca?.name ?? "",
    businessName: story.business.name,
    town: story.business.town,
    month: formatDate(`${story.month.period}-01`, locale, "month"),
    asOf: d(story.asOf),
    toPay: formatRupees(story.month.toPay),
    toPayIfFixed: formatRupees(story.month.toPayIfFixed),
    creditConfirmed: formatRupees(story.month.creditConfirmed),
    stuck: formatRupees(story.month.stuck),
    novToPay: formatRupees(extras.novToPay ?? story.month.toPay),
    novIfFixed: formatRupees(extras.novIfFixed ?? story.month.toPayIfFixed),
    billCount: story.bills.length,
    bill0457: chaseBill?.invoiceNumber ?? "0457",
    supplier0457: chaseSupplier?.name ?? "",
    billA045: rateBill?.invoiceNumber ?? "A-045",
    billA117: gstinBill?.invoiceNumber ?? "A-117",
    printedRate: rate ? formatPct(rate.printedRate) : "",
    ruleRate: rate ? formatPct(rate.ruleRate) : "",
    cutoffDate: d(cutoffIso),
    govListDate: d(govListIso),
    payByDate: d(payByIso),
    verifiedDate: d(chase?.verifiedOn ?? nextGovIso),
    unknownTax: unknown ? formatRupees(unknown.tax) : "",
    seenOn: unknown ? d(unknown.seenOn) : "",
    deemedAcceptOn: unknown ? d(unknown.deemedAcceptOn) : "",
    decidedOn: unknown?.decided ? d(unknown.decided.on) : unknown ? d(unknown.seenOn) : "",
    portalOn: unknown?.portalDone
      ? d(unknown.portalDone.on)
      : extras.portalExpectedOn
        ? d(extras.portalExpectedOn)
        : "",
    tilesRuleTitle: learnedRule?.title ?? "",
    creditIfTilesKept: formatRupees(extras.creditIfTilesKept ?? story.month.creditConfirmed),
    toPayIfTilesKept: formatRupees(extras.toPayIfTilesKept ?? story.month.toPay),
  };
}
