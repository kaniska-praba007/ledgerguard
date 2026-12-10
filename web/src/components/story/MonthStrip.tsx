"use client";

import { useLocale, useTranslations } from "next-intl";
import { CoinIcon, GovListIcon, KaavalIcon, SupplierIcon } from "@/components/icons/vocab";
import type { CalendarMarkKind, IsoDate, MonthCalendar } from "@/lib/story/types";
import { formatStoryDate } from "@/lib/story/format";
import { cn } from "cn";

const ICON: Record<CalendarMarkKind, (p: { className?: string }) => React.ReactNode> = {
  kaaval_check: KaavalIcon,
  supplier_cutoff: SupplierIcon,
  gov_list: GovListIcon,
  pay_by: CoinIcon,
  next_gov_list: GovListIcon,
};

const days = (iso: IsoDate) => Date.parse(`${iso}T00:00:00Z`) / 86_400_000;

/** Where today sits along the strip, 0 (first mark) to 1 (last mark). */
function todayPosition(marks: { date: IsoDate }[], today: IsoDate): number {
  const n = marks.length;
  if (today <= marks[0].date) return 0;
  if (today >= marks[n - 1].date) return 1;
  for (let i = 0; i < n - 1; i++) {
    const a = marks[i].date;
    const b = marks[i + 1].date;
    if (today >= a && today < b) {
      return (i + (days(today) - days(a)) / (days(b) - days(a))) / (n - 1);
    }
  }
  return 1;
}

/**
 * The month as five dates: I check (8th), supplier's last day (11th), the government's list
 * (14th), pay (20th) and late bills back (next 14th), with a today marker.
 */
export function MonthStrip({ calendar, today, className }: { calendar: MonthCalendar; today: IsoDate; className?: string }) {
  const t = useTranslations("story.strip");
  const locale = useLocale();
  const { marks } = calendar;
  const pos = todayPosition(marks, today);
  const firstMonth = marks[0].date.slice(0, 7);
  // Marks sit at the centre of equal columns; the track runs from the first centre to the last.
  const half = 50 / marks.length;

  return (
    <section aria-label={t("label")} className={cn("relative select-none", className)}>
      <div className="relative pt-5">
        <div className="absolute top-[2.2rem] h-px bg-ink/25" style={{ left: `${half}%`, right: `${half}%` }} aria-hidden="true" />
        <div
          className="absolute top-[2.2rem] h-[3px] -translate-y-px rounded-full bg-ink/70"
          style={{ left: `${half}%`, width: `${pos * (100 - 2 * half)}%` }}
          aria-hidden="true"
        />
        <ol className="relative grid" style={{ gridTemplateColumns: `repeat(${marks.length}, minmax(0, 1fr))` }}>
          {marks.map((m) => {
            const past = today >= m.date;
            const Icon = ICON[m.kind];
            const otherMonth = m.date.slice(0, 7) !== firstMonth;
            return (
              <li key={m.kind} className="flex flex-col items-center text-center">
                <span
                  className={cn(
                    "flex size-[1.9rem] items-center justify-center rounded-full border",
                    past ? "border-ink bg-ink text-paper" : "border-ink/30 bg-paper text-ink-soft"
                  )}
                >
                  <Icon className="size-4" />
                </span>
                <span className={cn("mt-0.5 text-sm font-semibold tabular-nums leading-tight", past ? "text-ink" : "text-ink-soft")}>
                  {otherMonth ? formatStoryDate(m.date, locale, "day") : Number(m.date.slice(8))}
                </span>
                <span className="line-clamp-2 px-0.5 text-[0.68rem] leading-tight text-ink-soft">{t(`kinds.${m.kind}`)}</span>
              </li>
            );
          })}
        </ol>
        {/* Today: a brass pin on the track. */}
        <div
          className="pointer-events-none absolute top-0 flex -translate-x-1/2 flex-col items-center"
          style={{ left: `${half + pos * (100 - 2 * half)}%` }}
        >
          <span className="rounded-full bg-brass px-1.5 text-[0.62rem] leading-4 font-semibold text-white shadow-sm">{t("today")}</span>
          <span className="h-[1.05rem] w-0.5 bg-brass" aria-hidden="true" />
        </div>
      </div>
      <p className="sr-only">
        {t("today")}: {formatStoryDate(today, locale, "weekday")}
      </p>
    </section>
  );
}
