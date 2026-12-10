"use client";

import { useEffect } from "react";
import { useLocale, useTranslations } from "next-intl";
import { Link } from "@/i18n/navigation";
import { updateStoryState } from "@/lib/mock/story/store";
import { useStory } from "@/lib/story/use-story";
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
  const { month, chase, unknownRecord: unknown, close } = story;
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
    <div>
      {kaavalLine()}

      {/* The khata page itself. */}
      <article className="khata-paper relative mt-3 pr-4 pb-[var(--rule-pitch)] pl-14 leading-[var(--rule-pitch)]">
        <header className="flex items-baseline justify-between gap-2">
          <h1 className="figures text-2xl text-ink">
            {t("title", { month: formatStoryDate(`${month.period}-01`, locale, "month") })}
          </h1>
          <SampleMark />
        </header>
        <p className="text-xs leading-[var(--rule-pitch)] text-ink-soft">
          {month.basis === "final_2b"
            ? t("basisFinal", { date: d("2026-12-14", "day") })
            : t("basisEstimate", { date: d("2026-12-08", "day") })}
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
              <Link href="/closed/0457" className="underline decoration-current/40 underline-offset-4">
                {t("stuckBack", { date: d(chase.verifiedOn!, "day") })}
              </Link>
            ) : chase.stage === "chase_now" ? (
              t("stuckBefore", { date: d(chase.fixBy) })
            ) : (
              t("stuckAfter", { date: d(chase.fixBy) })
            )}{" "}
            <WhyButton className="-ml-1 text-current" />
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
          <Link href="/capture" className="whitespace-nowrap text-ink underline decoration-ink/30 underline-offset-4">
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
        <KaavalSays tone="good" actions={<StoryLink href="/closed/0457" variant="secondary">{t("act.seeHow")}</StoryLink>}>
          {t("say.back", { amount })}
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
            actions={<StoryLink href={`/unknown/${unknown.id}`}>{t("act.look")}</StoryLink>}
          >
            {t("say.unknown", { amount: rupees(unknown.tax) })}
          </KaavalSays>
          {!state.chaseOpened && (
            <p className="px-4 pt-2 text-sm text-ink-soft">
              <Link href="/chase/0457" className="underline decoration-ink/30 underline-offset-4">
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
            actions={<StoryLink href="/chase/0457" variant="secondary">{t("act.look")}</StoryLink>}
          >
            {t("say.missed", { amount, toPay: rupees(month.toPay), date: d(chase.fixBy) })}
          </KaavalSays>
          {unknownAwaiting && (
            <p className="px-4 pt-2 text-sm">
              <Link href={`/unknown/${unknown.id}`} className="text-red-ink underline decoration-current/40 underline-offset-4">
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
        actions={<StoryLink href="/chase/0457">{t("act.sendWhatsapp")}</StoryLink>}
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
