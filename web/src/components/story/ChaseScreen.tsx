"use client";

import { useState } from "react";
import { useLocale, useTranslations } from "next-intl";
import { Phone } from "lucide-react";
import { act, billById, caseById, caseHref, supplierById, useStory } from "@/lib/story/repo";
import { formatStoryDate, rupees } from "@/lib/story/format";
import { cn } from "cn";
import { KaavalSays } from "./KaavalSays";
import { SampleMark } from "./SampleMark";
import { StoryButton, StoryLink } from "./StoryButton";
import { CaseNotFound } from "./CaseNotFound";
import { WhyButton } from "./WhyDrawer";

/** Whole days from one ISO date to another (calendar arithmetic, not money). */
function daysBetween(from: string, to: string): number {
  return Math.round((Date.parse(`${to}T00:00:00Z`) - Date.parse(`${from}T00:00:00Z`)) / 86_400_000);
}

/** O3: the chase card. One bill, the ₹ at stake, the deadline, and one tap (signature moment 1). */
export function ChaseScreen({ caseId }: { caseId: string }) {
  const t = useTranslations("story.chase");
  const tKhata = useTranslations("story.khata");
  const locale = useLocale();
  const { story, state } = useStory();
  const { month } = story;
  const [callOpen, setCallOpen] = useState(false);
  const found = caseById(story, caseId);
  if (found?.kind !== "supplier_chase") return <CaseNotFound />;
  const chase = found;
  const bill = billById(story, chase.billId);
  const supplier = supplierById(story, chase.supplierId);
  const d = (iso: string, style: "weekday" | "day" = "weekday") => formatStoryDate(iso, locale, style);

  const amount = rupees(chase.amountAtStake);
  const opened = chase.stage === "chase_now" ? state.chaseOpened : state.rechaseOpened;
  const round = chase.stage === "chase_now" ? 1 : 2;

  return (
    <div className="mx-auto max-w-2xl space-y-4 pt-3 @3xl/app:pt-6">
      {chase.stage === "chase_now" && (
        <KaavalSays tone="alert">{tKhata("say.chase", { amount })}</KaavalSays>
      )}
      {chase.stage === "missed" && (
        <KaavalSays>
          <strong className="font-semibold">{t("missedTitle")}.</strong>{" "}
          {t("missedBody", {
            toPay: rupees(month.toPay),
            amount,
            date: d(chase.fixBy),
            lastDate: formatStoryDate(chase.lastClaimDate, locale, "full"),
          })}
        </KaavalSays>
      )}
      {chase.stage === "closed" && (
        <KaavalSays
          tone="good"
          actions={<StoryLink href={caseHref.closed(chase.id)} variant="secondary">{t("seeHow")}</StoryLink>}
        >
          {t("closedBody", { amount, date: d(chase.verifiedOn!, "day") })}
        </KaavalSays>
      )}

      {/* The bill, as a torn slip pinned to the page. */}
      <article className="relative mx-4 border border-ink/15 bg-white px-4 pt-5 pb-4 shadow-[0_1px_0_var(--paper-edge)] [mask-image:radial-gradient(circle_at_6px_0,transparent_4px,black_4.5px)] [mask-size:12px_100%] [mask-repeat:repeat-x]">
        <div className="flex items-start justify-between gap-2">
          <h1 className="text-lg font-semibold leading-snug">
            {t("title", { billNo: bill.invoiceNumber, supplier: supplier.name })}
          </h1>
          <SampleMark className="mt-1 shrink-0" />
        </div>
        <p className="mt-0.5 text-sm text-ink-soft">
          {supplier.city} ·{" "}
          {t("billFacts", { date: d(bill.invoiceDate, "day"), total: rupees(bill.total), gst: rupees(bill.igst) })}
        </p>
        <div className="mt-3 flex items-baseline justify-between border-t border-dashed border-ink/20 pt-3">
          <span className={cn("text-sm", chase.stage === "closed" ? "text-settled" : "text-red-ink")}>
            {t("stuckLabel")} <WhyButton caseId={chase.id} className="ml-1 text-ink-soft" />
          </span>
          <span
            className={cn(
              "figures text-4xl font-bold",
              chase.stage === "closed" ? "text-settled line-through decoration-2" : "text-red-ink"
            )}
          >
            {amount}
          </span>
        </div>
        {chase.stage !== "closed" && (
          <p className="mt-1 flex flex-wrap items-baseline justify-between gap-x-2 text-sm">
            <span>{t("deadline", { date: d(chase.fixBy) })}</span>
            <span className="rounded-full bg-red-ink/10 px-2 font-medium text-red-ink">
              {t("daysLeft", { days: Math.max(0, daysBetween(story.asOf, chase.fixBy)) })}
            </span>
          </p>
        )}
      </article>

      {/* Before the cut-off: the two futures, side by side. */}
      {chase.stage === "chase_now" && (
        <section className="mx-4" aria-labelledby="compare-title">
          <h2 id="compare-title" className="text-sm text-ink-soft">{t("compareTitle")}</h2>
          <div className="mt-1 grid grid-cols-2 divide-x divide-ink/15 border-y border-ink/15">
            <div className="py-2 pr-3">
              <p className="text-xs text-settled">{t("ifAdded", { date: d(chase.fixBy) })}</p>
              <p className="figures text-3xl text-settled">{rupees(month.toPayIfFixed)}</p>
            </div>
            <div className="py-2 pl-3">
              <p className="text-xs text-ink-soft">{t("ifNot")}</p>
              <p className="figures text-3xl text-ink">{rupees(month.toPay)}</p>
            </div>
          </div>
        </section>
      )}

      {chase.stage !== "closed" && (
        <>
          {chase.stage === "chase_now" && (
            <p className="mx-4 text-sm leading-relaxed text-ink-soft">
              {t("gloss", { lang: supplier.lang, billNo: bill.invoiceNumber, date: d(chase.fixBy) })}
            </p>
          )}

          <div className="mx-4 flex flex-wrap gap-2">
            <StoryLink href={caseHref.send(chase.id, round)}>{chase.stage === "chase_now" ? t("send") : t("second")}</StoryLink>
            <StoryLink href={caseHref.send(chase.id, round, true)} variant="secondary">
              {t("edit")}
            </StoryLink>
            <StoryButton variant="quiet" aria-expanded={callOpen} onClick={() => setCallOpen((o) => !o)}>
              <Phone className="size-4" />
              {t("call")}
            </StoryButton>
          </div>

          {opened && (
            <p className="mx-4 border-l-2 border-ink/20 pl-3 text-sm text-ink-soft">
              {t("openedNote", { date: d(opened.on, "day"), time: opened.time, checkDate: d(chase.checkOn, "day") })}
            </p>
          )}

          {callOpen && (
            <section className="mx-4 bg-white/60 p-3 text-[0.95rem]">
              <h2 className="font-semibold">{t("callTitle")}</h2>
              <ol className="mt-1 list-decimal space-y-1 pl-5">
                <li>{t("callLine1", { billNo: bill.invoiceNumber, date: d(bill.invoiceDate, "day"), total: rupees(bill.total) })}</li>
                <li>{t("callLine2", { deadline: d(chase.fixBy) })}</li>
                <li>{t("callLine3")}</li>
              </ol>
              {state.callChosen ? (
                <p className="mt-2 text-sm text-settled">
                  {t("calledNote", { date: d(state.callChosen.on, "day"), time: state.callChosen.time })}
                </p>
              ) : (
                <StoryButton
                  variant="secondary"
                  className="mt-2"
                  onClick={() => act({ type: "call_chosen", caseId: chase.id })}
                >
                  {t("called")}
                </StoryButton>
              )}
            </section>
          )}
        </>
      )}
    </div>
  );
}
