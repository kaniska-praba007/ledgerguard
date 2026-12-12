"use client";

import { useEffect, ViewTransition } from "react";
import { useLocale, useTranslations } from "next-intl";
import { ChevronRight } from "lucide-react";
import { Link } from "@/i18n/navigation";
import { GovListIcon, StatusIcon, SupplierIcon, type StatusState } from "@/components/icons/vocab";
import { updateStoryState } from "@/lib/mock/story/store";
import {
  billById,
  caseHref,
  isChaseClosed,
  liveMessageStatus,
  personByRole,
  rateCases,
  stuckCase,
  supplierById,
  unknownCases,
  useStory,
} from "@/lib/story/repo";
import { calendarDate } from "@/lib/story/calendar";
import { formatStoryDate, pct, rupees } from "@/lib/story/format";
import { cn } from "cn";
import { ActivityEntry, ActivityPanel } from "./ActivityScreen";
import { ClosedStamp } from "./ClosedStamp";
import { Figure } from "./Figure";
import { FigureWhyButton } from "./FigureTraceSheet";
import { KaavalSays } from "./KaavalSays";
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
  alert?: boolean;
}

/**
 * O1: the owner's month as one khata page: four numbers and the cash to pay, nothing else
 * (signature moments 3 and 4). Each open case is a chip below the page that opens its own flow.
 */
export function KhataScreen() {
  const t = useTranslations("story.khata");
  const locale = useLocale();
  const { story, state } = useStory();
  const { month, close } = story;
  const chase = stuckCase(story) ?? null;
  const unknown = unknownCases(story)[0] ?? null;
  const rate = rateCases(story)[0] ?? null;
  const supplier = chase ? supplierById(story, chase.supplierId) : null;
  const bill = chase ? billById(story, chase.billId) : null;
  const d = (iso: string, style: "weekday" | "day" = "weekday") => formatStoryDate(iso, locale, style);

  const closed = !!chase && isChaseClosed(chase);
  const animateStamp = !!close && !state.stampSeen;
  const animateSettle = closed && !state.settleSeen;

  // Each landing plays once; afterwards the stamp and the settled line simply sit there.
  useEffect(() => {
    if (!animateStamp && !animateSettle) return;
    const id = window.setTimeout(
      () => updateStoryState(() => ({ stampSeen: animateStamp ? true : state.stampSeen, settleSeen: animateSettle ? true : state.settleSeen })),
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

  return (
    <div className="flex flex-col gap-3 @3xl/app:grid @3xl/app:grid-cols-[minmax(0,1fr)_minmax(0,1.2fr)] @6xl/app:grid-cols-[minmax(0,1fr)_minmax(0,1.15fr)_minmax(0,0.95fr)] @3xl/app:grid-rows-[auto_1fr] @3xl/app:items-start @3xl/app:gap-x-8 @3xl/app:gap-y-4 @3xl/app:pt-6">
      <div className="@3xl/app:col-start-1 @3xl/app:row-start-1">{kaavalLine()}</div>

      <div className="space-y-3 @3xl/app:col-start-2 @3xl/app:row-span-2 @3xl/app:row-start-1">
        {/* After 14 Jan the new month has begun: its first line is the credit that came back. */}
        {closed && chase && bill && (
          <article className="khata-paper relative pr-4 pb-[var(--rule-pitch)] pl-14 leading-[var(--rule-pitch)] @3xl/app:rounded-sm @3xl/app:shadow-[0_1px_0_var(--paper-edge),0_10px_30px_-20px_rgb(31_42_68/0.5)]">
            <h2 className="hand text-xl leading-[var(--rule-pitch)] text-ink">
              {t("decTitle", { month: formatStoryDate(`${nextPeriod(month.period)}-01`, locale, "month") })}
            </h2>
            <Link href={caseHref.closed(chase.id)} className="flex items-center justify-between gap-3 text-settled">
              <span className="flex items-center gap-2">
                <StatusIcon state="done" />
                {t("decLine", { billNo: bill.invoiceNumber })}
              </span>
              <span className="figures text-2xl leading-[var(--rule-pitch)]">+{rupees(chase.amountAtStake)}</span>
            </Link>
          </article>
        )}

        <article
          className={cn(
            "khata-paper relative pr-4 pl-14 leading-[var(--rule-pitch)] @3xl/app:rounded-sm @3xl/app:shadow-[0_1px_0_var(--paper-edge),0_10px_30px_-20px_rgb(31_42_68/0.5)]",
            // A closed month keeps three blank lines at the foot of the page for the stamp.
            close ? "pb-[calc(var(--rule-pitch)*3)]" : "pb-[var(--rule-pitch)]"
          )}
        >
          <header className="flex items-start justify-between gap-2">
            <h1 className="hand text-2xl leading-[var(--rule-pitch)] text-ink">
              {t("title", { month: formatStoryDate(`${month.period}-01`, locale, "month") })}
            </h1>
            {story.business.sample && <SampleMark className="mt-2.5 shrink-0" />}
          </header>

          <LedgerRow
            label={
              <span className="flex items-center gap-1">
                {t("taxCollected")}
                <FigureWhyButton figureKey="taxCollected" title={t("taxCollected")} />
              </span>
            }
          >
            <Figure id="khata-tax" value={month.taxCollected} />
          </LedgerRow>
          <LedgerRow
            label={
              <span className="flex items-center gap-1">
                {t("creditConfirmed")}
                <FigureWhyButton figureKey="creditConfirmed" title={t("creditConfirmed")} />
              </span>
            }
          >
            <Figure id="khata-credit" value={month.creditConfirmed} />
          </LedgerRow>

          {/* The one red-ink line: what's stuck. It settles to green when the credit comes back. */}
          <LedgerRow
            className={cn(closed ? "text-settled" : "text-red-ink", animateSettle && "ink-settle")}
            label={
              <span className="flex items-center gap-1">
                {t("stuck")}
                <FigureWhyButton figureKey="stuck" title={t("stuck")} chaseCaseId={chase?.id} className="text-current" />
                {!closed && chase && (
                  <Link href={caseHref.open(chase.id)} className="text-xs underline decoration-current/40 underline-offset-4">
                    {t("status.back", { date: d(chase.checkOn, "day") })}
                  </Link>
                )}
              </span>
            }
          >
            <Figure id="khata-stuck" value={month.stuck} className={cn(closed && "line-through decoration-2")} />
          </LedgerRow>

          {/* The total, under a double rule drawn inside the line so the page keeps its pitch. */}
          <LedgerRow
            strong
            className="before:absolute before:inset-x-0 before:-top-[3px] before:h-[5px] before:border-y before:border-ink/70"
            label={
              <span className="flex items-center gap-1">
                {t("toPay")}
                <FigureWhyButton figureKey="toPay" title={t("toPay")} />
              </span>
            }
          >
            <Figure id="khata-topay" value={month.toPay} />
          </LedgerRow>

          {close && (
            <ClosedStamp
              minutes={close.ownerMinutes.value}
              illustrative={!!close.ownerMinutes.illustrative}
              animate={animateStamp}
              className="absolute right-4 bottom-3"
            />
          )}
        </article>

        {/* Once the stamp is down it says the month is final; the basis line only matters while it is open. */}
        {!close && (
          <p className="flex items-center gap-2 px-4 text-sm text-ink-soft @3xl/app:px-0">
            <StatusIcon state={month.basis === "final_2b" ? "done" : "waiting"} className="size-4" />
            {month.basis === "final_2b"
              ? t("basisFinal", { date: d(calendarDate(story, "gov_list"), "day") })
              : t("basisEstimate")}
          </p>
        )}
        {state.depositConfirmed && (
          <p className="flex items-center gap-2 px-4 text-sm text-settled @3xl/app:px-0">
            <StatusIcon state="done" className="size-4" />
            {t("paid", { date: d(state.depositConfirmed.on, "day"), time: state.depositConfirmed.time })}
          </p>
        )}

      </div>

      <div className="@3xl/app:col-start-1 @3xl/app:row-start-2">
        <NeedsBlock limit={3} className="mb-4 px-4 @3xl/app:px-0" />
        {chipList()}
        <ActivityEntry className="@6xl/app:hidden" />
      </div>

      <ActivityPanel className="hidden @6xl/app:col-start-3 @6xl/app:row-span-2 @6xl/app:row-start-1 @6xl/app:block" />
    </div>
  );

  function chipList() {
    if (chips.length === 0) return null;
    return (
      <nav aria-label={t("openItems")} className="px-4 @3xl/app:px-0">
        <ul className="divide-y divide-ink/10 border-y border-ink/10">
          {chips.map((c) => {
            const Icon = c.icon === "gov" ? GovListIcon : SupplierIcon;
            return (
              <li key={c.id}>
                <ViewTransition name={`case-${c.id}`} share="morph" default="none">
                  <Link
                    href={c.href}
                    className="flex min-h-16 items-center gap-3 py-2.5 outline-none focus-visible:bg-white/60 focus-visible:ring-2 focus-visible:ring-brass active:bg-white/60"
                  >
                    <span
                      className={cn(
                        "flex size-10 shrink-0 items-center justify-center rounded-full",
                        c.alert ? "bg-red-ink/10 text-red-ink" : "bg-ink/5 text-ink"
                      )}
                    >
                      <Icon className="size-5" />
                    </span>
                    <span className="min-w-0 flex-1">
                      <span className="block truncate font-medium">{c.title}</span>
                      <span className="mt-0.5 flex items-center gap-1.5 text-sm text-ink-soft">
                        <StatusIcon state={c.state} className="size-4" />
                        {c.status}
                      </span>
                    </span>
                    <ChevronRight className="size-5 shrink-0 text-ink-soft" aria-hidden="true" />
                  </Link>
                </ViewTransition>
              </li>
            );
          })}
        </ul>
      </nav>
    );
  }

  function buildChips(): Chip[] {
    const list: Chip[] = [];
    // A record that is off the list stays visible until the month closes, then leaves the page.
    const tilesSettled = !!unknown?.portalDone && unknown.decision === "reject" && !!close;
    if (unknown && !tilesSettled) {
      const bookkeeper = personByRole(story, "bookkeeper");
      const ca = personByRole(story, "ca");
      const status =
        unknown.status === "awaiting_owner"
          ? { text: t("status.answerBy", { date: d(unknown.deemedAcceptOn) }), state: "waiting" as const, alert: true }
          : unknown.decision === "mine"
            ? { text: t("status.photo"), state: "waiting" as const }
            : unknown.portalDone
              ? unknown.decision === "pending"
                ? { text: t("status.pending"), state: "done" as const }
                : { text: t("status.rejected", { date: d(unknown.portalDone.on, "day") }), state: "done" as const }
              : {
                  text: t("status.withName", { name: (unknown.decision === "pending" ? ca : bookkeeper)?.name ?? "" }),
                  state: "waiting" as const,
                };
      list.push({
        id: unknown.id,
        href: caseHref.open(unknown.id),
        icon: "gov",
        title: t("chips.tiles"),
        status: status.text,
        state: status.state,
        alert: status.alert,
      });
    }
    if (!closed && chase && bill && supplier) {
      list.push({
        id: chase.id,
        href: caseHref.open(chase.id),
        icon: "supplier",
        title: t("chips.bill", { billNo: bill.invoiceNumber, supplier: supplier.name }),
        status: chase.stage === "chase_now" ? t("status.by", { date: d(chase.fixBy) }) : t("status.january"),
        state: "waiting",
        alert: chase.stage === "chase_now",
      });
    }
    if (rate) {
      const rateSupplier = supplierById(story, billById(story, rate.billId).supplierId);
      const asked = liveMessageStatus(story, state, rate.id, 1);
      list.push({
        id: rate.id,
        href: caseHref.open(rate.id),
        icon: "supplier",
        title: t("chips.cement", { supplier: rateSupplier.name }),
        status: asked.sent || asked.opened ? t("status.asked") : t("status.held", { printed: pct(rate.printedRate), rule: pct(rate.ruleRate) }),
        state: "waiting",
      });
    }
    return list;
  }

  /** Kaaval's one line for today, and the one action it needs. */
  function kaavalLine() {
    const amount = rupees(chase?.amountAtStake ?? month.stuck);
    if (closed && chase && supplier) {
      return (
        <KaavalSays tone="good" actions={<StoryLink href={caseHref.closed(chase.id)} variant="secondary">{t("act.seeHow")}</StoryLink>}>
          {t("say.back", { amount, supplier: supplier.name })}
        </KaavalSays>
      );
    }
    if (close) {
      return (
        <KaavalSays tone="good">
          {t("say.closed", { minutes: close.ownerMinutes.value })}{" "}
          {close.ownerMinutes.illustrative && story.business.sample && <SampleMark kind="illustrative" />}
        </KaavalSays>
      );
    }
    if (unknown?.status === "awaiting_owner") {
      return (
        <KaavalSays tone="alert" actions={<StoryLink href={caseHref.open(unknown.id)}>{t("act.look")}</StoryLink>}>
          {t("say.unknown", { amount: rupees(unknown.tax) })}
        </KaavalSays>
      );
    }
    if (chase && supplier && chase.stage === "chase_now") {
      return (
        <KaavalSays tone="alert" actions={<StoryLink href={caseHref.open(chase.id)}>{t("act.remind")}</StoryLink>}>
          {t("say.chase", { amount, supplier: supplier.name })}
        </KaavalSays>
      );
    }
    if (month.basis === "final_2b") {
      return <KaavalSays>{t("say.khata", { toPay: rupees(month.toPay), date: d(month.payBy), amount })}</KaavalSays>;
    }
    if (chase && supplier) {
      return (
        <KaavalSays actions={<StoryLink href={caseHref.open(chase.id)} variant="secondary">{t("act.look")}</StoryLink>}>
          {t("say.missed", { supplier: supplier.name, amount })}
        </KaavalSays>
      );
    }
    return <KaavalSays>{t("say.khata", { toPay: rupees(month.toPay), date: d(month.payBy), amount })}</KaavalSays>;
  }
}

/** "2026-11" -> "2026-12". */
function nextPeriod(period: string): string {
  const [y, m] = period.split("-").map(Number);
  return m === 12 ? `${y + 1}-01` : `${y}-${String(m + 1).padStart(2, "0")}`;
}

/** One line of the khata: label on the left, amount on the right, exactly one rule high. */
function LedgerRow({
  label,
  children,
  strong,
  className,
}: {
  label: React.ReactNode;
  children: React.ReactNode;
  strong?: boolean;
  className?: string;
}) {
  return (
    <div className={cn("relative flex h-[var(--rule-pitch)] items-end justify-between gap-3 pb-1 text-ink", className)}>
      <span className={cn("min-w-0 truncate text-[0.98rem]", strong && "font-semibold")}>{label}</span>
      <span className={cn("shrink-0 leading-none", strong ? "text-[1.85rem] font-bold" : "text-[1.55rem]")}>{children}</span>
    </div>
  );
}
