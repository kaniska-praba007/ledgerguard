"use client";

import { useEffect } from "react";
import { useLocale, useTranslations } from "next-intl";
import { ChevronLeft, ChevronRight, RotateCcw } from "lucide-react";
import {
  STORY_DATES,
  resetStory,
  setStoryDate,
  updateStoryState,
  useStoryState,
} from "@/lib/mock/story/store";
import { formatStoryDate } from "@/lib/story/format";
import { cn } from "cn";

/**
 * The hidden demo stepper: moves the story date through the six storyboard dates.
 * Collapsed it is one small "Demo" tab, so it never reads as part of the product.
 */
export function DemoControl({ className }: { className?: string }) {
  const t = useTranslations("story.demo");
  const locale = useLocale();
  const { date, demoOpen } = useStoryState();
  const index = STORY_DATES.indexOf(date);

  useEffect(() => {
    if (!demoOpen) return;
    const onKey = (e: KeyboardEvent) => {
      if (e.key === "Escape") updateStoryState(() => ({ demoOpen: false }));
    };
    window.addEventListener("keydown", onKey);
    return () => window.removeEventListener("keydown", onKey);
  }, [demoOpen]);

  const step = (delta: number) => {
    const next = STORY_DATES[index + delta];
    if (next) setStoryDate(next);
  };

  return (
    <div className={cn("no-print fixed z-50 flex flex-col items-start gap-2", className)}>
      {demoOpen && (
        <section
          aria-label={t("title")}
          className="w-64 rounded-md border border-ink/20 bg-white p-3 text-ink shadow-[0_8px_30px_-12px_rgb(31_42_68/0.45)]"
        >
          <div className="flex items-center justify-between">
            <h2 className="text-sm font-semibold">{t("title")}</h2>
            <div className="flex gap-1">
              <button
                type="button"
                onClick={() => step(-1)}
                disabled={index <= 0}
                aria-label={t("previous")}
                className="rounded p-1 hover:bg-ink/5 disabled:opacity-30"
              >
                <ChevronLeft className="size-4" />
              </button>
              <button
                type="button"
                onClick={() => step(1)}
                disabled={index >= STORY_DATES.length - 1}
                aria-label={t("next")}
                className="rounded p-1 hover:bg-ink/5 disabled:opacity-30"
              >
                <ChevronRight className="size-4" />
              </button>
            </div>
          </div>
          <p className="mt-1 text-xs text-ink-soft">{t("hint")}</p>
          <ol className="mt-2 space-y-0.5">
            {STORY_DATES.map((d, i) => {
              const active = d === date;
              const past = i < index;
              return (
                <li key={d}>
                  <button
                    type="button"
                    onClick={() => setStoryDate(d)}
                    aria-current={active ? "step" : undefined}
                    className={cn(
                      "flex w-full items-baseline gap-2 rounded px-2 py-1 text-left text-sm transition-colors",
                      active ? "bg-ink text-white" : "hover:bg-ink/5",
                      past && !active && "text-ink-soft"
                    )}
                  >
                    <span className="w-20 shrink-0 tabular-nums">
                      {formatStoryDate(d, locale, "weekday")}
                    </span>
                    <span className="text-xs opacity-85">
                      {t(`captions.d${d.replaceAll("-", "")}`)}
                    </span>
                  </button>
                </li>
              );
            })}
          </ol>
          <button
            type="button"
            onClick={resetStory}
            className="mt-2 inline-flex items-center gap-1 text-xs text-ink-soft hover:text-ink"
          >
            <RotateCcw className="size-3" />
            {t("reset")}
          </button>
        </section>
      )}
      <button
        type="button"
        onClick={() => updateStoryState((s) => ({ demoOpen: !s.demoOpen }))}
        aria-expanded={demoOpen}
        className="rounded-full border border-ink/25 bg-white/90 px-3 py-1 text-xs font-medium text-ink shadow-sm backdrop-blur hover:bg-white"
      >
        {t("toggle")}
        {demoOpen ? "" : ` · ${formatStoryDate(date, locale, "day")}`}
      </button>
    </div>
  );
}
