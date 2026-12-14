"use client";

import { useTranslations } from "next-intl";
import { BookOpen, LogOut, SlidersHorizontal } from "lucide-react";
import { useSession } from "@/components/session/SessionProvider";
import { useKaavalFeedback } from "@/components/story/KaavalFeedbackProvider";
import { setDemo, useDemo } from "@/lib/demo/demo";
import { cn } from "cn";

/**
 * Displays the current session mode chip ("Prototype" / "Sample shop"), a "Story mode"
 * restart button in Prototype mode, a "Demo controls" toggle in Prototype and Sample shop
 * modes, and "Leave session".
 */
export function SessionHeaderControls({
  compact = false,
  className,
}: {
  compact?: boolean;
  className?: string;
}) {
  const t = useTranslations("story.session");
  const tTour = useTranslations("story.tour");
  const { hydrated, mode, leaveSession } = useSession();
  const demo = useDemo();
  const feedback = useKaavalFeedback();

  const chipLabel =
    mode === "mock"
      ? t("modePrototype")
      : mode === "sample"
        ? t("modeSample")
        : t("modeOwn");

  const showDemoToggle = hydrated && (mode === "mock" || mode === "sample");
  const showStoryButton = hydrated && mode === "mock" && Boolean(feedback);

  return (
    <div className={cn("no-print flex flex-wrap items-center gap-1.5", className)}>
      <span
        data-session-mode={hydrated ? mode : "loading"}
        className={cn(
          "inline-flex items-center rounded-full border px-2 py-0.5 text-[0.7rem] font-semibold whitespace-nowrap",
          mode === "mock"
            ? "border-brass/60 bg-brass-soft/60 text-ink"
            : "border-settled/45 bg-settled/10 text-settled"
        )}
      >
        {chipLabel}
      </span>
      {showStoryButton && (
        <button
          type="button"
          onClick={() => feedback?.restartStoryTour()}
          title={tTour("restartButton")}
          aria-label={tTour("restartButton")}
          className="inline-flex min-h-9 items-center gap-1 rounded-full border border-bahi/30 bg-bahi/8 px-2.5 text-xs font-medium text-bahi hover:bg-bahi/15 focus-visible:ring-2 focus-visible:ring-brass focus-visible:outline-none"
        >
          <BookOpen className="size-3.5 shrink-0" aria-hidden="true" />
          <span className={cn(compact && "max-sm:sr-only")}>{tTour("restartButton")}</span>
        </button>
      )}
      {showDemoToggle && (
        <button
          type="button"
          onClick={() => setDemo(!demo.on)}
          aria-pressed={demo.on}
          title={t("demoControls")}
          aria-label={t("demoControls")}
          className={cn(
            "inline-flex min-h-9 items-center gap-1 rounded-full border px-2.5 text-xs font-medium focus-visible:ring-2 focus-visible:ring-brass focus-visible:outline-none",
            demo.on
              ? "border-navy bg-navy text-paper"
              : "border-ink/20 bg-white/80 text-ink hover:bg-white"
          )}
        >
          <SlidersHorizontal className="size-3.5 shrink-0" aria-hidden="true" />
          <span className={cn(compact && "max-sm:sr-only")}>{t("demoControls")}</span>
        </button>
      )}
      <button
        type="button"
        onClick={leaveSession}
        title={t("leaveSession")}
        aria-label={t("leaveSession")}
        className="inline-flex min-h-9 items-center gap-1 rounded-full border border-ink/20 bg-white/80 px-2.5 text-xs font-medium text-ink hover:bg-white focus-visible:ring-2 focus-visible:ring-brass focus-visible:outline-none"
      >
        <LogOut className="size-3.5 shrink-0" aria-hidden="true" />
        <span className={cn(compact && "max-sm:sr-only")}>{t("leaveSession")}</span>
      </button>
    </div>
  );
}
