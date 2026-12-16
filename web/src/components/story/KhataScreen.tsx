"use client";

import { useEffect, useState, ViewTransition } from "react";
import { useLocale, useTranslations } from "next-intl";
import {
  Activity,
  Camera,
  CheckCircle2,
  ChevronRight,
  Clock,
  FileText,
  Send,
  ShieldCheck,
  Users,
} from "lucide-react";
import { Link } from "@/i18n/navigation";
import { GovListIcon, StatusIcon, SupplierIcon, type StatusState } from "@/components/icons/vocab";
import { LOCALE_NAMES } from "@/components/LanguageSwitcher";
import type { LiveCaFlag } from "@/lib/api/story";
import { ENV } from "@/lib/env";
import { updateStoryState } from "@/lib/mock/story/store";
import { messageIdFor, supplierMessage } from "@/lib/mock/story/supplier-messages";
import { calendarDate } from "@/lib/story/calendar";
import { formatStoryDate, pct, rupees } from "@/lib/story/format";
import {
  billById,
  caseHref,
  findSendProposal,
  isChaseClosed,
  liveDepositConfirmed,
  liveMessageStatus,
  needsForRole,
  nextCheckDate,
  personById,
  personByRole,
  rateCases,
  stuckCase,
  supplierById,
  unknownCases,
  useStory,
} from "@/lib/story/repo";
import type { Lang } from "@/lib/story/types";
import { cn } from "cn";
import { ClosedStamp } from "./ClosedStamp";
import { Figure } from "./Figure";
import { FigureWhyButton } from "./FigureTraceSheet";
import { CleanBooksCard } from "./CleanBooksCard";
import { KaavalAssistant } from "./KaavalAssistant";
import { KaavalMascot } from "./KaavalMascot";
import { KaavalSays } from "./KaavalSays";
import { MicButton } from "./MicButton";
import { NeedsBlock } from "./NeedsScreen";
import { SampleMark } from "./SampleMark";
import { StoryLink } from "./StoryButton";
import { StoryEmpty } from "./StoryStates";

interface Chip {
  id: string;
  href: string;
  icon: "supplier" | "gov";
  title: string;
  status: string;
  state: StatusState;
}

/**
 * O1: Action-first Owner Home.
 * Leads with the payable anchor, spotlights Kaaval's primary pending approval with
 * a visible work summary and supplier message preview, and provides one-tap access
 * to Bills, Agent Activity, Needs, and Channels.
 */
export function KhataScreen() {
  const t = useTranslations("story.khata");
  const tNeeds = useTranslations("story.needs");
  const tShell = useTranslations("story.shell");
  const tSend = useTranslations("story.send");
  const locale = useLocale() as Lang;
  const { story, state, me, mockActive } = useStory();
  const { month, close } = story;
  const chase = stuckCase(story) ?? null;
  const unknown = unknownCases(story)[0] ?? null;
  const rate = rateCases(story)[0] ?? null;
  const supplier = chase ? supplierById(story, chase.supplierId) : null;
  const bill = chase ? billById(story, chase.billId) : null;
  const caPerson = personByRole(story, "ca");
  const [draftExpanded, setDraftExpanded] = useState(false);
  const d = (iso: string, style: "weekday" | "day" = "weekday") => formatStoryDate(iso, locale, style);

  const closed = !!chase && isChaseClosed(chase);
  const animateStamp = !!close && !state.stampSeen;
  const animateSettle = closed && !state.settleSeen;

  useEffect(() => {
    if (!animateStamp && !animateSettle) return;
    const id = window.setTimeout(
      () =>
        updateStoryState(() => ({
          stampSeen: animateStamp ? true : state.stampSeen,
          settleSeen: animateSettle ? true : state.settleSeen,
        })),
      1600
    );
    return () => window.clearTimeout(id);
  }, [animateStamp, animateSettle, state.stampSeen, state.settleSeen]);

  if (story.bills.length === 0 && !chase) {
    return (
      <div className="mx-auto max-w-xl px-4 py-8">
        <StoryEmpty message={t("emptyBills")} />
      </div>
    );
  }

  const chips = buildChips();
  const pendingNeeds = needsForRole(story, me?.role);
  const nextCheck = nextCheckDate(story);
  const ownerApprovalsCount = (story.proposals ?? []).filter((p) => p.status === "approved").length;
  const caSigner = close?.caSignedOff ? personById(story, close.caSignedOff.by)?.name : undefined;
  const depositConfirmed = liveDepositConfirmed(story, state, mockActive);

  // Bar segment widths strictly for proportional bar illustration (values remain exact API strings).
  const totalOut = Math.max(Number(month.taxCollected) || 1, 1);
  const confirmedPct = Math.min(100, Math.max(0, Math.round((Number(month.creditConfirmed) / totalOut) * 100)));
  const stuckPct = !closed ? Math.min(100 - confirmedPct, Math.max(0, Math.round((Number(month.stuck) / totalOut) * 100))) : 0;

  const showChaseSpotlight = !!chase && !!supplier && !!bill && !closed && chase.stage === "chase_now";
  const showUnknownSpotlight = !showChaseSpotlight && unknown?.status === "awaiting_owner";
  const remainingNeeds = pendingNeeds.filter((p) => !(showChaseSpotlight && p.kind === "send_chase" && p.caseId === chase?.id));

  // Live and mock: once the owner approved the reminder, the hero card says so instead of "Needs your approval".
  const heroMsg = chase ? liveMessageStatus(story, state, chase.id, 1, mockActive) : {};
  const heroApprovedLabel = heroMsg.approved
    ? tSend("approvedBy", {
        name: personById(story, heroMsg.approved.by)?.name ?? heroMsg.approved.by,
        date: formatStoryDate(heroMsg.approved.on, locale, "day"),
        time: heroMsg.approved.time ?? "",
      }).replace(/,\s*$/, "")
    : null;
  const msgId = chase ? messageIdFor(chase, 1) : null;
  const sendProposal = chase ? findSendProposal(story, chase.id, 1) : undefined;
  const draftLang: Lang = sendProposal?.draft?.lang ?? supplier?.lang ?? "kn";
  const draftText =
    sendProposal?.draft?.text ?? (msgId ? supplierMessage(msgId, draftLang).body : "");
  const draftTranslation =
    locale !== draftLang && msgId ? supplierMessage(msgId, locale).body : null;
  const draftFactLine = sendProposal?.draft?.factLine ?? (msgId ? supplierMessage(msgId, draftLang).factLine : "");

  return (
    <div className="mx-auto max-w-6xl space-y-4 px-3 pt-3 pb-4 @3xl/app:grid @3xl/app:grid-cols-[minmax(0,1.05fr)_minmax(0,0.95fr)] @3xl/app:items-start @3xl/app:gap-6 @3xl/app:space-y-0 @3xl/app:px-0 @3xl/app:pt-6">
      {/* Left column on mobile + desktop: Greeting & Payable Anchor + Bills Summary */}
      <div className="space-y-4">
        {/* Recovery banner after 14 Jan close */}
        {closed && chase && bill && (
          <article className="rounded-xl border border-settled/35 bg-settled/8 px-4 py-3 text-settled">
            <div className="flex items-center justify-between gap-2 text-xs font-medium">
              <span>{t("decTitle", { month: formatStoryDate(`${nextPeriod(month.period)}-01`, locale, "month") })}</span>
              <StatusIcon state="done" className="size-4" />
            </div>
            <Link href={caseHref.closed(chase.id)} className="mt-1 flex items-center justify-between gap-3">
              <span className="font-medium underline-offset-4 hover:underline">
                {t("decLine", { billNo: bill.invoiceNumber })}
              </span>
              <span className="figures text-2xl font-bold leading-none">+{rupees(chase.amountAtStake)}</span>
            </Link>
          </article>
        )}

        {/* Payable Anchor Card */}
        <section
          aria-labelledby="payable-anchor-heading"
          data-tour="khata-payable"
          className="relative overflow-hidden rounded-2xl border border-paper-edge bg-surface shadow-[0_2px_12px_-4px_rgb(15_30_54/0.07)]"
        >
          <div className="h-1 w-full bg-bahi" aria-hidden="true" />
          <div className="space-y-3 p-4 sm:p-5">
            <div className="flex items-start justify-between gap-2">
              <div className="min-w-0">
                <p className="text-sm font-medium text-ink-soft">
                  {me?.name ? t("greeting", { name: me.name }) : formatStoryDate(`${month.period}-01`, locale, "month")}
                </p>
                <h1 id="payable-anchor-heading" className="font-display text-lg font-semibold leading-snug text-ink sm:text-xl">
                  {formatStoryDate(`${month.period}-01`, locale, "month")} · {t("cadenceMonthly")}
                </h1>
              </div>
              {story.business.sample && <SampleMark className="shrink-0" />}
            </div>

            <div className="rounded-xl border border-paper-edge bg-paper/75 p-3.5">
              <div className="flex flex-wrap items-baseline justify-between gap-2">
                <span className="text-xs font-semibold tracking-wide text-ink-soft uppercase">
                  {month.basis === "final_2b" ? t("gstPayableFinal") : t("estGstPayable")}
                </span>
                <span className="inline-flex items-center gap-1 rounded-full border border-paper-edge bg-surface px-2 py-0.5 text-[0.72rem] font-medium text-ink-soft">
                  <Clock className="size-3" aria-hidden="true" />
                  {t("dueBy", { date: d(month.payBy, "day") })}
                </span>
              </div>

              <div className="mt-1 flex flex-wrap items-baseline justify-between gap-2">
                <Figure id="khata-topay" value={month.toPay} className="text-[2.15rem] leading-tight text-ink sm:text-4xl" />
                <span className="text-xs text-ink-soft">
                  {month.basis === "final_2b"
                    ? t("basisFinalShort", { date: d(calendarDate(story, "gov_list"), "day") })
                    : t("estimateShort")}
                </span>
              </div>

              {/* Output tax visual bar: confirms relationship without adding noise */}
              <div className="mt-3 space-y-1.5">
                <div className="flex items-center justify-between text-xs text-ink-soft">
                  <span>{t("taxCollected")}</span>
                  <span className="figures font-medium text-ink">{rupees(month.taxCollected)}</span>
                </div>
                <div className="flex h-2.5 w-full overflow-hidden rounded-full bg-paper-edge" aria-hidden="true">
                  <div className="bg-settled transition-all" style={{ width: `${confirmedPct}%` }} />
                  {stuckPct > 0 && <div className="bg-amber transition-all" style={{ width: `${stuckPct}%` }} />}
                </div>
                <div className="flex flex-wrap items-center justify-between gap-x-3 gap-y-1 text-xs">
                  <span className="inline-flex items-center gap-1.5 text-settled">
                    <span className="size-2 rounded-full bg-settled" aria-hidden="true" />
                    <span id="khata-credit">{t("matchedIn2b")} {rupees(month.creditConfirmed)}</span>
                  </span>
                  {!closed && month.stuck !== "0.00" && month.stuck !== "0" ? (
                    <span className={cn("inline-flex items-center gap-1.5 font-medium text-amber", animateSettle && "ink-settle")}>
                      <span className="size-2 rounded-full bg-amber" aria-hidden="true" />
                      <span id="khata-stuck">{t("missingFrom2b")} {rupees(month.stuck)}</span>
                    </span>
                  ) : (
                    <span className="inline-flex items-center gap-1.5 text-settled">
                      <CheckCircle2 className="size-3.5" aria-hidden="true" />
                      <span id="khata-stuck">{t("settledLine")}</span>
                    </span>
                  )}
                </div>
                {!closed && chase && bill && month.toPayIfFixed && month.toPayIfFixed !== month.toPay && (
                  <p className="text-xs font-medium text-ink">
                    {t("payBarSummary", {
                      toPay: rupees(month.toPay),
                      ifFixed: rupees(month.toPayIfFixed),
                      billNo: bill.invoiceNumber,
                    })}
                  </p>
                )}
              </div>

              <div className="mt-2.5 flex flex-wrap items-center justify-between gap-2 border-t border-paper-edge pt-2">
                <p className="text-[0.72rem] leading-snug text-ink-soft">{t("matchingNotEligibility")}</p>
                <FigureWhyButton
                  figureKey="toPay"
                  title={t("howCalculatedTitle")}
                  chaseCaseId={chase?.id}
                  label={t("howCalculated")}
                />
              </div>
            </div>

            {depositConfirmed && (
              <p className="flex items-center gap-2 rounded-lg bg-settled/10 px-3 py-2 text-sm text-settled">
                <StatusIcon state="done" className="size-4" />
                {t("paid", { date: d(depositConfirmed.on, "day"), time: depositConfirmed.time })}
              </p>
            )}

            {close && (
              <div className="flex flex-wrap items-center justify-between gap-x-6 gap-y-3 rounded-xl border border-stamp/25 bg-stamp/5 px-3.5 py-2.5">
                {/* wraps under the text when narrow (Tamil/Kannada run longer), so the tilted stamp never covers it */}
                <div className="min-w-[11rem] flex-1 space-y-0.5 text-xs text-ink-soft">
                  <p className="font-medium text-ink">{t("monthFinalNote")}</p>
                  <p>{t("matchingNotEligibility")}</p>
                </div>
                <ClosedStamp
                  closedOnLabel={d(close.closedOn, "day")}
                  caSignedLabel={caSigner ? t("signedByLabel", { name: caSigner }) : undefined}
                  approvalsCount={ownerApprovalsCount}
                  animate={animateStamp}
                  className="shrink-0"
                />
              </div>
            )}
          </div>
        </section>

        {/* Talk to Kaaval unified bar */}
        {ENV.voiceEnabled && mockActive && <MicButton variant="bar" />}

        {/* Compact Bills Summary & Quick Navigation Tiles (Desktop shows beside; Mobile stacks calmly) */}
        <section className="rounded-2xl border border-paper-edge bg-surface p-4" aria-labelledby="bills-summary-title">
          <div className="flex items-center justify-between gap-2">
            <div>
              <h2 id="bills-summary-title" className="text-sm font-semibold text-ink">
                {t("billsSummaryTitle")}
              </h2>
              <p className="mt-0.5 text-xs text-ink-soft">
                {t("billsSummaryLine", {
                  count: story.bills.length,
                  heldCount: (unknown && !unknown.portalDone ? 1 : 0) + (chase && !closed ? 1 : 0) + (rate && rate.status === "held" ? 1 : 0),
                })}
              </p>
            </div>
            <Link
              href="/capture"
              className="inline-flex min-h-9 items-center gap-1 rounded-lg border border-paper-edge bg-paper px-3 text-xs font-medium text-ink hover:bg-paper-edge/60"
            >
              {t("viewAllBills")}
              <ChevronRight className="size-3.5" aria-hidden="true" />
            </Link>
          </div>

          <div className="mt-3 grid grid-cols-2 gap-2 sm:grid-cols-4">
            <Link
              href="/capture"
              className="flex min-h-11 flex-col items-center justify-center gap-1 rounded-xl border border-paper-edge bg-paper/60 px-2 py-2 text-center text-xs font-medium text-ink hover:border-ink/30"
            >
              <Camera className="size-4 text-bahi" aria-hidden="true" />
              <span>{tShell("navCapture")}</span>
            </Link>
            <Link
              href="/activity"
              className="flex min-h-11 flex-col items-center justify-center gap-1 rounded-xl border border-paper-edge bg-paper/60 px-2 py-2 text-center text-xs font-medium text-ink hover:border-ink/30"
            >
              <Activity className="size-4 text-navy" aria-hidden="true" />
              <span>{tShell("navActivity")}</span>
            </Link>
            <Link
              href="/pack"
              className="flex min-h-11 flex-col items-center justify-center gap-1 rounded-xl border border-paper-edge bg-paper/60 px-2 py-2 text-center text-xs font-medium text-ink hover:border-ink/30"
            >
              <FileText className="size-4 text-bahi" aria-hidden="true" />
              <span>{t("quickPack", { month: formatStoryDate(`${month.period}-01`, locale, "shortMonth") })}</span>
            </Link>
            <Link
              href="/connections"
              className="flex min-h-11 flex-col items-center justify-center gap-1 rounded-xl border border-paper-edge bg-paper/60 px-2 py-2 text-center text-xs font-medium text-ink hover:border-ink/30"
            >
              <Send className="size-4 text-settled" aria-hidden="true" />
              <span>{tShell("navConnections")}</span>
            </Link>
          </div>
        </section>

        {/* Prototype: what the month's compliance work protected (the growth beat) */}
        <CleanBooksCard />

        {/* Second-skin Ask Kaaval dashboard assistant */}
        <KaavalAssistant />

        {/* Problem statement: an assisted path wherever a person needs help (JanAI Café) */}
        <p className="flex items-start gap-2 rounded-xl border border-dashed border-paper-edge px-3 py-2.5 text-sm text-ink-soft">
          <Users className="mt-0.5 size-4 shrink-0 text-navy" aria-hidden="true" />
          <span>{t("assistedPath")}</span>
        </p>
      </div>

      {/* Right column: Primary Kaaval Action Card + Remaining Needs + Open Items */}
      <div data-tour="open-items" className="space-y-4">
        {showChaseSpotlight && chase && supplier && bill ? (
          <section
            aria-labelledby="kaaval-action-title"
            className="overflow-hidden rounded-2xl border border-brass/50 bg-surface shadow-[0_2px_14px_-4px_rgb(15_30_54/0.1)]"
          >
            {/* Kaaval header band */}
            <div className="flex items-center justify-between gap-2 bg-navy px-4 py-2.5 text-paper">
              <div className="flex items-center gap-2">
                <KaavalMascot variant="head" size="xs" />
                <span className="text-sm font-semibold">{tShell("kaavalName")}</span>
              </div>
              {heroApprovedLabel ? (
                <span className="inline-flex items-center gap-1.5 rounded-full bg-settled/15 px-2.5 py-0.5 text-xs font-semibold text-paper">
                  <StatusIcon state="done" className="size-4" />
                  {heroApprovedLabel}
                </span>
              ) : (
                <span className="inline-flex items-center gap-1.5 rounded-full bg-amber-soft px-2.5 py-0.5 text-xs font-semibold text-amber">
                  <StatusIcon state="approval" className="size-4" />
                  {t("needsApprovalBadge")}
                </span>
              )}
            </div>

            <div className="space-y-2.5 p-3.5 sm:p-4">
              {/* Supplier + Amount + Bill ID */}
              <div className="flex items-start justify-between gap-3">
                <div className="flex min-w-0 items-start gap-3">
                  <KaavalMascot variant="watch" size="md" className="mt-0.5 hidden sm:inline-block" />
                  <div className="min-w-0">
                    <p className="text-xs font-medium text-amber">
                      {t("billMissingTag", { billNo: bill.invoiceNumber })}
                    </p>
                    <h2 id="kaaval-action-title" className="mt-0.5 text-lg font-semibold leading-snug text-ink">
                      {supplier.name}
                    </h2>
                    {month.toPayIfFixed && (
                      <p className="mt-0.5 text-xs text-ink-soft">
                        {t("ifAdded", { amount: rupees(month.toPayIfFixed) })}
                      </p>
                    )}
                  </div>
                </div>
                <div className="shrink-0 text-right">
                  <p className="figures text-2xl font-bold text-amber">{rupees(chase.amountAtStake)}</p>
                  <p className="text-[0.7rem] text-ink-soft">{t("fixByLabel", { date: d(chase.fixBy, "day") })}</p>
                </div>
              </div>

              {/* Plain-language problem explanation */}
              <p className="rounded-lg bg-paper px-3 py-2 text-sm leading-snug text-ink">
                {t("say.chase", { amount: rupees(chase.amountAtStake), supplier: supplier.name })}
              </p>

              {/* Separated "What I've done" operational summary */}
              <div className="rounded-xl border border-paper-edge bg-paper/50 p-3">
                <p className="text-xs font-semibold tracking-wide text-ink-soft uppercase">
                  {t("whatIDidTitle")}
                </p>
                <ol className="mt-2 space-y-1.5 text-xs text-ink">
                  <li className="flex items-center gap-2">
                    <StatusIcon state="done" className="size-4" />
                    <span>
                      {t("stepSavedBill", { billNo: bill.invoiceNumber, date: d(bill.invoiceDate, "day") })}
                    </span>
                  </li>
                  <li className="flex items-center gap-2">
                    <StatusIcon state="done" className="size-4" />
                    <span>{t("stepChecked2b")}</span>
                  </li>
                  <li className="flex items-center gap-2 font-medium text-amber">
                    <StatusIcon state="approval" className="size-4" />
                    <span>{t("stepDraftedWaiting", { lang: LOCALE_NAMES[draftLang] })}</span>
                  </li>
                </ol>
              </div>

              {/* Pre-approval message preview + translation */}
              {draftText && (
                <div className="space-y-1.5 rounded-xl border border-settled/30 bg-[#f0f9f4] p-3">
                  <div className="flex flex-wrap items-center justify-between gap-2 text-[0.72rem] font-medium text-settled">
                    <span>{t("draftPreviewLabel", { supplier: supplier.name, lang: LOCALE_NAMES[draftLang] })}</span>
                    <span>{draftFactLine}</span>
                  </div>
                  <p lang={draftLang} className={cn("text-sm leading-relaxed text-ink", !draftExpanded && "line-clamp-2")}>
                    “{draftText}”
                  </p>
                  {draftText.length > 80 && (
                    <button
                      type="button"
                      onClick={() => setDraftExpanded((v) => !v)}
                      aria-expanded={draftExpanded}
                      className="text-xs font-medium text-settled underline decoration-settled/40 underline-offset-4 hover:decoration-settled"
                    >
                      {draftExpanded ? t("hideFullMessage") : t("showFullMessage")}
                    </button>
                  )}
                  {draftTranslation && (
                    <p className="border-t border-settled/20 pt-1.5 text-xs leading-snug text-ink-soft">
                      <span className="font-medium text-ink">{t("translationLabel")}: </span>
                      {draftTranslation}
                    </p>
                  )}
                </div>
              )}

              <p className="text-[0.72rem] leading-snug text-ink-soft">{t("gstr2bCutoffNote")}</p>

              {/* Explicit Human Approval Actions */}
              <div className="flex flex-wrap items-center gap-2 pt-1">
                <StoryLink href={caseHref.send(chase.id)} className="min-h-11 flex-1 px-4 text-sm sm:flex-none">
                  {t("reviewAndApprove")}
                </StoryLink>
                <StoryLink variant="secondary" href={caseHref.open(chase.id)} className="min-h-11 px-4 text-sm">
                  {t("seeDetails")}
                </StoryLink>
              </div>
              <p className="flex items-center gap-1.5 text-xs font-medium text-settled">
                <ShieldCheck className="size-3.5 shrink-0" aria-hidden="true" />
                {t("noMessageWithoutApproval")}
              </p>
            </div>
          </section>
        ) : showUnknownSpotlight && unknown ? (
          <section
            aria-labelledby="kaaval-unknown-title"
            className="overflow-hidden rounded-2xl border border-brass/50 bg-surface shadow-[0_2px_14px_-4px_rgb(15_30_54/0.1)]"
          >
            <div className="flex items-center justify-between gap-2 bg-navy px-4 py-2.5 text-paper">
              <div className="flex items-center gap-2">
                <KaavalMascot variant="head" size="xs" />
                <span className="text-sm font-semibold">{tShell("kaavalName")}</span>
              </div>
              <span className="inline-flex items-center gap-1.5 rounded-full bg-amber-soft px-2.5 py-0.5 text-xs font-semibold text-amber">
                <StatusIcon state="approval" className="size-4" />
                {t("needsApprovalBadge")}
              </span>
            </div>
            <div className="space-y-3 p-4">
              <div className="flex items-start justify-between gap-3">
                <div className="flex min-w-0 items-start gap-3">
                  <KaavalMascot variant="needs-you" size="md" className="mt-0.5 hidden sm:inline-block" />
                  <div className="min-w-0">
                    <p className="text-xs font-medium text-amber">
                      {unknown.seenIn} · {d(unknown.seenOn, "day")}
                    </p>
                    <h2 id="kaaval-unknown-title" className="mt-0.5 text-lg font-semibold leading-snug text-ink">
                      {t("chips.tiles")}
                    </h2>
                    <p className="mt-0.5 text-xs text-ink-soft">
                      {unknown.supplierLabel} · {unknown.supplierTown}
                    </p>
                  </div>
                </div>
                <div className="shrink-0 text-right">
                  <p className="figures text-2xl font-bold text-amber">{rupees(unknown.tax)}</p>
                  <p className="text-[0.7rem] text-ink-soft">{t("status.answerBy", { date: d(unknown.deemedAcceptOn, "day") })}</p>
                </div>
              </div>
              <p className="rounded-lg bg-paper px-3 py-2 text-sm leading-snug text-ink">
                {t("say.unknown", { amount: rupees(unknown.tax) })}
              </p>
              <div className="flex flex-wrap items-center gap-2 pt-1">
                <StoryLink href={caseHref.open(unknown.id)} className="min-h-11 flex-1 px-4 text-sm sm:flex-none">
                  {t("act.look")}
                </StoryLink>
              </div>
              <p className="flex items-center gap-1.5 text-xs font-medium text-settled">
                <ShieldCheck className="size-3.5 shrink-0" aria-hidden="true" />
                {t("noMessageWithoutApproval")}
              </p>
            </div>
          </section>
        ) : closed || remainingNeeds.length === 0 ? (
          <section className="rounded-2xl border border-settled/30 bg-settled/6 p-4">
            <div className="flex items-start gap-3">
              <KaavalMascot variant={closed ? "verified" : "review"} size="md" className="mt-0.5 shrink-0" />
              <div className="space-y-1">
                <h2 className="font-semibold text-settled">{t("caughtUpTitle")}</h2>
                <p className="text-sm leading-snug text-ink">
                  {closed
                    ? t("say.back", { amount: rupees(chase?.amountAtStake ?? month.stuck), supplier: supplier?.name ?? "" })
                    : t("caughtUpBody")}
                </p>
                {nextCheck && !closed && (
                  <p className="text-xs text-ink-soft">
                    {tNeeds("nextCheck", { date: d(nextCheck, "day") })}
                  </p>
                )}
              </div>
            </div>
          </section>
        ) : null}

        {/* Inline KaavalSays when items are held for CA */}
        {(story.caFlags.some((f) => !(mockActive ? state.caDecisions[f.id] : (f as LiveCaFlag).decision)) ||
          rate?.status === "held" ||
          unknown?.decision === "pending") &&
          caPerson && (
            <KaavalSays tone="alert" pose="watch">
              {t("say.heldForCa", { name: caPerson.name })}
            </KaavalSays>
          )}

        {/* Remaining items needing tap */}
        {remainingNeeds.length > 0 && (
          <div className="rounded-2xl border border-paper-edge bg-surface p-4">
            <NeedsBlock limit={3} />
          </div>
        )}

        {/* Open case navigation chips */}
        {chips.length > 0 && (
          <nav aria-label={t("openItems")} className="rounded-2xl border border-paper-edge bg-surface px-4 py-2">
            <p className="py-1.5 text-xs font-semibold tracking-wide text-ink-soft uppercase">
              {t("openItems")}
            </p>
            <ul className="divide-y divide-paper-edge">
              {chips.map((c) => {
                const Icon = c.icon === "gov" ? GovListIcon : SupplierIcon;
                return (
                  <li key={c.id}>
                    <ViewTransition name={`case-${c.id}`} share="morph" default="none">
                      <Link
                        href={c.href}
                        className="flex min-h-14 items-center gap-3 py-2 outline-none hover:bg-paper/40 focus-visible:ring-2 focus-visible:ring-brass"
                      >
                        <span
                          className={cn(
                            "flex size-9 shrink-0 items-center justify-center rounded-full",
                            c.state === "escalated"
                              ? "bg-stamp/10 text-stamp"
                              : c.state === "done"
                                ? "bg-settled/12 text-settled"
                                : "bg-amber-soft text-amber"
                          )}
                        >
                          <Icon className="size-4" />
                        </span>
                        <span className="min-w-0 flex-1">
                          <span className="block truncate text-sm font-medium text-ink">{c.title}</span>
                          <span className="mt-0.5 flex items-center gap-1.5 text-xs text-ink-soft">
                            <StatusIcon state={c.state} className="size-3.5" />
                            <span>{c.status}</span>
                          </span>
                        </span>
                        <ChevronRight className="size-4 shrink-0 text-ink-soft" aria-hidden="true" />
                      </Link>
                    </ViewTransition>
                  </li>
                );
              })}
            </ul>
          </nav>
        )}
      </div>
    </div>
  );

  function buildChips(): Chip[] {
    const list: Chip[] = [];
    const tilesSettled = !!unknown?.portalDone && unknown.decision === "reject" && !!close;
    if (unknown && !tilesSettled) {
      const bookkeeper = personByRole(story, "bookkeeper");
      const ca = personByRole(story, "ca");
      const status =
        unknown.status === "awaiting_owner"
          ? { text: t("status.answerBy", { date: d(unknown.deemedAcceptOn) }), state: "approval" as const }
          : unknown.decision === "mine"
            ? { text: t("status.photo"), state: "approval" as const }
            : unknown.portalDone
              ? unknown.decision === "pending"
                ? { text: t("status.pending"), state: "escalated" as const }
                : { text: t("status.rejected", { date: d(unknown.portalDone.on, "day") }), state: "done" as const }
              : {
                  text: t("status.withName", { name: (unknown.decision === "pending" ? ca : bookkeeper)?.name ?? "" }),
                  state: unknown.decision === "pending" ? ("escalated" as const) : ("working" as const),
                };
      list.push({
        id: unknown.id,
        href: caseHref.open(unknown.id),
        icon: "gov",
        title: t("chips.tiles"),
        status: status.text,
        state: status.state,
      });
    }
    if (!closed && chase && bill && supplier) {
      list.push({
        id: chase.id,
        href: caseHref.open(chase.id),
        icon: "supplier",
        title: t("chips.bill", { billNo: bill.invoiceNumber, supplier: supplier.name }),
        status: chase.stage === "chase_now" ? t("status.by", { date: d(chase.fixBy) }) : t("status.january"),
        state: "approval",
      });
    }
    if (rate) {
      const rateSupplier = supplierById(story, billById(story, rate.billId).supplierId);
      const asked = liveMessageStatus(story, state, rate.id, 1, mockActive);
      list.push({
        id: rate.id,
        href: caseHref.open(rate.id),
        icon: "supplier",
        title: t("chips.cement", { supplier: rateSupplier.name }),
        status: asked.sent || asked.opened ? t("status.asked") : t("status.held", { printed: pct(rate.printedRate), rule: pct(rate.ruleRate) }),
        state: "escalated",
      });
    }
    return list;
  }
}

function nextPeriod(period: string): string {
  const [y, m] = period.split("-").map(Number);
  return m === 12 ? `${y + 1}-01` : `${y}-${String(m + 1).padStart(2, "0")}`;
}
