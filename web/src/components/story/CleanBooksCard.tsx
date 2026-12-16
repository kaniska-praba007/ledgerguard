"use client";

import { useLocale, useTranslations } from "next-intl";
import { CheckCircle2, Circle } from "lucide-react";
import { formatStoryDate, rupees } from "@/lib/story/format";
import { billById, isChaseClosed, rateCases, stuckCase, useStory } from "@/lib/story/repo";
import { cn } from "cn";

/**
 * Prototype only: what the month's compliance work protected, and the clean-books record it
 * leaves behind. Every line is derived from the sample snapshot (no new numbers, no maths
 * beyond counting ticks). Never a credit score, a loan offer or an ITC-eligibility statement.
 */
export function CleanBooksCard() {
  const t = useTranslations("story.khata.cleanBooks");
  const locale = useLocale();
  const { story, state, mockActive } = useStory();
  const chase = stuckCase(story);
  if (!mockActive || !chase || !isChaseClosed(chase)) return null;

  const bill = billById(story, chase.billId);
  const rate = rateCases(story)[0];
  const items = [
    { id: "chase", done: true, label: t("itemChase") },
    {
      id: "ims",
      done: Boolean(state.imsActedOnPortal || story.cases.some((c) => c.kind === "unknown_record" && c.portalDone)),
      label: t("itemIms"),
    },
    { id: "rate", done: Boolean(rate && (rate.status === "closed" || state.caseClosed?.[rate.id])), label: t("itemRate") },
    { id: "ca", done: Boolean(story.close?.caSignedOff), label: t("itemCa") },
  ];
  const done = items.filter((i) => i.done).length;

  return (
    <section
      aria-labelledby="clean-books-title"
      data-tour="clean-books"
      className="rounded-2xl border border-settled/40 bg-surface p-4 shadow-[0_1px_2px_rgb(15_30_54/0.05)]"
    >
      <div className="flex items-start justify-between gap-2">
        <h2 id="clean-books-title" className="text-base font-semibold text-ink">
          {t("title", { month: formatStoryDate(`${story.month.period}-01`, locale, "month") })}
        </h2>
        <span className="rounded border border-dashed border-ink/30 px-1.5 text-[0.7rem] text-ink-soft">{t("sample")}</span>
      </div>

      <div className="mt-3 rounded-xl bg-settled/10 px-3 py-2.5">
        <p className="text-xs font-medium text-settled">{t("creditLabel")}</p>
        <p className="text-2xl font-semibold text-settled">{rupees(chase.amountAtStake)}</p>
        <p className="text-sm text-ink-soft">
          {t("creditNote", { amount: rupees(chase.amountAtStake), billNo: bill?.invoiceNumber ?? "" })}
        </p>
      </div>

      <p className="mt-4 text-sm font-semibold text-ink">{t("recordTitle", { done, total: items.length })}</p>
      <ul className="mt-2 space-y-1.5">
        {items.map((item) => (
          <li key={item.id} className="flex items-start gap-2 text-sm">
            {item.done ? (
              <CheckCircle2 className="mt-0.5 size-4 shrink-0 text-settled" aria-hidden="true" />
            ) : (
              <Circle className="mt-0.5 size-4 shrink-0 text-ink/30" aria-hidden="true" />
            )}
            <span className={cn(item.done ? "text-ink" : "text-ink-soft")}>
              <span className="sr-only">{item.done ? t("doneSr") : t("notDoneSr")} </span>
              {item.label}
            </span>
          </li>
        ))}
      </ul>

      <p className="mt-3 border-t border-paper-edge pt-2.5 text-xs leading-relaxed text-ink-soft">{t("lenderNote")}</p>
    </section>
  );
}
