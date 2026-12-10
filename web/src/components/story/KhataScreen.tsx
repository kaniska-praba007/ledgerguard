"use client";

import { useEffect } from "react";
import { useLocale, useTranslations } from "next-intl";
import { Link } from "@/i18n/navigation";
import { updateStoryState } from "@/lib/mock/story/store";
import { caseHref, stuckCase, supplierById, unknownCases, useStory } from "@/lib/story/repo";
import { calendarDate } from "@/lib/story/calendar";
import { formatStoryDate, rupees } from "@/lib/story/format";
import { cn } from "cn";
import { ClosedStamp } from "./ClosedStamp";
import { KaavalSays } from "./KaavalSays";
import { SampleMark } from "./SampleMark";
import { StoryLink } from "./StoryButton";
import { WhyButton } from "./WhyDrawer";

/** O1: the owner's month as one khata page of four numbers (signature moments 3 and 4). */
export function KhataScreen() {
  const t = useTranslations("story.khata");
  const locale = useLocale();
  const { story, state } = useStory();
  const { month, close } = story;
  const chase = stuckCase(story)!;
  const unknown = unknownCases(story)[0] ?? null;
  const supplier = supplierById(story, chase.supplierId);
  const d = (iso: string, style: "weekday" | "day" = "weekday") => formatStoryDate(iso, locale, style);

  const closed = chase.stage === "closed";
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

  const unknownAwaiting = unknown?.status === "awaiting_owner";

  return (
    <div className="@3xl/app:grid @3xl/app:grid-cols-[minmax(0,1fr)_minmax(0,1.25fr)] @3xl/app:items-start @3xl/app:gap-8 @3xl/app:pt-6">
      <div className="@3xl/app:sticky @3xl/app:top-4">{kaavalLine()}</div>

      {/* The khata page itself. */}
      <article className="khata-paper relative mt-3 pr-4 pb-[var(--rule-pitch)] pl-14 leading-[var(--rule-pitch)] @3xl/app:mt-0 @3xl/app:rounded-sm @3xl/app:shadow-[0_1px_0_var(--paper-edge),0_10px_30px_-20px_rgb(31_42_68/0.5)]">
        <header className="flex items-baseline justify-between gap-2">
          <h1 className="hand text-2xl text-ink">
            {t("title", { month: formatStoryDate(`${month.period}-01`, locale, "month") })}
          </h1>
          <SampleMark />
        </header>
        <p className="text-xs leading-[var(--rule-pitch)] text-ink-soft">
          {month.basis === "final_2b"
            ? t("basisFinal", { date: d(calendarDate(story, "gov_list"), "day") })
            : t("basisEstimate", { date: d(calendarDate(story, "kaaval_check"), "day") })}
        </p>

        <LedgerRow label={t("taxCollected")} amount={rupees(month.taxCollected)} />
        <LedgerRow label={t("creditConfirmed")} amount={rupees(month.creditConfirmed)} />

        {/* The one red-ink line: what's stuck, and when it comes back. */}
        <div className={cn(closed ? "text-settled" : "text-red-ink", animateSettle && "ink-settle")}>
          <LedgerRow
            label={t("stuck")}
            amount={rupees(month.stuck)}
            struck={closed}
            className="text-inherit"
          />
          <p className="-mt-1 text-sm leading-[var(--rule-pitch)]">
            {closed ? (
              <Link href={caseHref.closed(chase.id)} className="underline decoration-current/40 underline-offset-4">
                {t("stuckBack", { date: d(chase.verifiedOn!, "day") })}
              </Link>
            ) : chase.stage === "chase_now" ? (
              t("stuckBefore", { date: d(chase.fixBy) })
            ) : (
              t("stuckAfter", { date: d(chase.fixBy) })
            )}{" "}
            <WhyButton caseId={chase.id} className="-ml-1 text-current" />
          </p>
        </div>

        {/* Ledger total: a double rule, as in a written khata. */}
        <div className="mt-[calc(var(--rule-pitch)/2-3px)] h-[6px] border-y border-ink/70" aria-hidden="true" />
        <LedgerRow label={t("toPay")} amount={rupees(month.toPay)} strong />
        <p className="-mt-1 text-sm leading-[var(--rule-pitch)] text-ink-soft">
          {close ? t("closedOn", { date: d(close.closedOn) }) : t("toPayBy", { date: d(month.payBy) })}
        </p>
        {state.depositConfirmed && (
          <p className="-mt-1 text-sm leading-[var(--rule-pitch)] text-settled">
            {t("depositNote", { date: d(state.depositConfirmed.on, "day"), time: state.depositConfirmed.time })}
          </p>
        )}
        {!closed && (
          <p className="text-sm leading-[var(--rule-pitch)] text-ink-soft">
            {chase.stage === "chase_now"
              ? t("ifFixedBefore", { amount: rupees(month.toPayIfFixed), date: d(month.fixBy) })
              : t("ifFixedAfter", { amount: rupees(month.toPayIfFixed), date: d(month.fixBy) })}
          </p>
        )}

        <p className="mt-[var(--rule-pitch)] text-sm leading-[var(--rule-pitch)] text-ink-soft">
          {t("held")}{" "}
          <Link href={story.latestCapture?.caseId ? caseHref.open(story.latestCapture.caseId) : "/capture"} className="whitespace-nowrap text-ink underline decoration-ink/30 underline-offset-4">
            {t("heldLink")}
          </Link>
        </p>

        {close && (
          <ClosedStamp
            minutes={close.ownerMinutes.value}
            illustrative={!!close.ownerMinutes.illustrative}
            animate={animateStamp}
            className="mt-[calc(var(--rule-pitch)/2)] flex justify-end pr-2"
          />
        )}
      </article>

    </div>
  );

  /** Kaaval's one line for today, plus the one thing still waiting, if any. */
  function kaavalLine() {
    const amount = rupees(chase.amountAtStake);
    const unknownLine = unknown && unknown.status !== "owner_decided" && (
      unknown.status === "deemed_accepted" ? (
        <p className="px-4 pt-2 text-sm text-ink-soft">{t("say.unknownDeemed", { date: d(unknown.deemedAcceptOn, "day") })}</p>
      ) : null
    );

    if (closed) {
      return (
        <KaavalSays tone="good" actions={<StoryLink href={caseHref.closed(chase.id)} variant="secondary">{t("act.seeHow")}</StoryLink>}>
          {t("say.back", { amount, supplier: supplier.name })}
        </KaavalSays>
      );
    }
    if (close) {
      return (
        <>
          <KaavalSays tone="good">
            {t("say.closed", { minutes: close.ownerMinutes.value })}{" "}
            {close.ownerMinutes.illustrative && <SampleMark kind="illustrative" />}
          </KaavalSays>
          {unknownLine}
        </>
      );
    }
    if (month.basis === "final_2b") {
      return (
        <>
          <KaavalSays>
            {t("say.khata", {
              tax: rupees(month.taxCollected),
              credit: rupees(month.creditConfirmed),
              stuck: rupees(month.stuck),
              toPay: rupees(month.toPay),
            })}
          </KaavalSays>
          {unknownLine}
        </>
      );
    }
    if (unknownAwaiting && chase.stage === "chase_now") {
      return (
        <>
          <KaavalSays
            tone="alert"
            actions={<StoryLink href={caseHref.open(unknown.id)}>{t("act.look")}</StoryLink>}
          >
            {t("say.unknown", { amount: rupees(unknown.tax) })}
          </KaavalSays>
          {!state.chaseOpened && (
            <p className="px-4 pt-2 text-sm text-ink-soft">
              <Link href={caseHref.open(chase.id)} className="underline decoration-ink/30 underline-offset-4">
                {t("say.chaseAlso", { amount })}
              </Link>
            </p>
          )}
        </>
      );
    }
    if (chase.stage === "missed") {
      return (
        <>
          <KaavalSays
            actions={<StoryLink href={caseHref.open(chase.id)} variant="secondary">{t("act.look")}</StoryLink>}
          >
            {t("say.missed", { amount, toPay: rupees(month.toPay), date: d(chase.fixBy) })}
          </KaavalSays>
          {unknownAwaiting && (
            <p className="px-4 pt-2 text-sm">
              <Link href={caseHref.open(unknown.id)} className="text-red-ink underline decoration-current/40 underline-offset-4">
                {t("say.unknownAlso")}
              </Link>
            </p>
          )}
        </>
      );
    }
    return (
      <KaavalSays
        tone="alert"
        actions={<StoryLink href={caseHref.open(chase.id)}>{t("act.sendWhatsapp")}</StoryLink>}
      >
        {t("say.chase", { amount })}
      </KaavalSays>
    );
  }
}

function LedgerRow({
  label,
  amount,
  strong,
  struck,
  className,
}: {
  label: string;
  amount: string;
  strong?: boolean;
  struck?: boolean;
  className?: string;
}) {
  return (
    <div className={cn("flex items-baseline justify-between gap-3 text-ink", className)}>
      <span className={cn("text-[0.98rem]", strong && "font-semibold")}>{label}</span>
      <span
        className={cn(
          "figures tabular-nums",
          strong ? "text-[1.9rem] font-bold" : "text-[1.6rem]",
          struck && "line-through decoration-2"
        )}
      >
        {amount}
      </span>
    </div>
  );
}
