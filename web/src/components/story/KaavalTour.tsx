"use client";

import { useCallback, useEffect, useMemo, useState } from "react";
import { useLocale, useTranslations } from "next-intl";
import { X } from "lucide-react";
import { usePathname, useRouter } from "@/i18n/navigation";
import { StatusIcon } from "@/components/icons/vocab";
import { useSession } from "@/components/session/SessionProvider";
import { MONTH_NOV, MONTH_NOV_TILES_KEPT, UNKNOWN_RECORD_PORTAL_ON } from "@/lib/mock/sample/sri-murugan";
import { storyStore } from "@/lib/mock/story/store";
import { chooseLang, signInAs } from "@/lib/session/session";
import { formatStoryDate } from "@/lib/story/format";
import { useStoryStatus } from "@/lib/story/repo";
import {
  STORY_STEPS,
  TOTAL_STORY_CHAPTERS,
  storyStepParams,
} from "@/lib/story/story-steps";
import type { Lang } from "@/lib/story/types";
import { cn } from "cn";
import { KaavalMascot } from "./KaavalMascot";
import { StoryButton } from "./StoryButton";

function clearTourHighlight() {
  if (typeof document === "undefined") return;
  for (const el of document.querySelectorAll("[data-tour-active='true']")) {
    el.removeAttribute("data-tour-active");
  }
}

/**
 * Interactive Prototype Story mode (mock only): replaces static modal onboarding
 * with a data-driven 7-chapter guided walkthrough anchored to real UI surfaces.
 */
export function KaavalTour({
  open,
  onDone,
}: {
  open: boolean;
  onDone: () => void;
}) {
  const t = useTranslations("story.tour");
  const locale = useLocale() as Lang;
  const pathname = usePathname();
  const router = useRouter();
  const { session, setDemoDate } = useSession();
  const { story, state, act } = useStoryStatus();
  const [stepIndex, setStepIndex] = useState(0);
  const [doingAction, setDoingAction] = useState(false);

  const clampedIndex = Math.min(Math.max(stepIndex, 0), STORY_STEPS.length - 1);
  const step = STORY_STEPS[clampedIndex] ?? STORY_STEPS[0];
  const isFirst = clampedIndex === 0;
  const isLast = clampedIndex === STORY_STEPS.length - 1;

  const actionDone = useMemo(() => {
    if (!step.action || !story) return true;
    return step.action.isDone(story, state);
  }, [step, story, state]);

  const finish = useCallback(() => {
    clearTourHighlight();
    onDone();
  }, [onDone]);

  // Synchronize mock person (preserving visitor locale), demo date, and route for the active step.
  useEffect(() => {
    if (!open || !story) return;

    if (session.personId !== step.personId) {
      chooseLang(step.personId, locale);
      signInAs(step.personId);
    }

    if (storyStore.get().date !== step.demoDate) {
      setDemoDate(step.demoDate);
    }

    const currentFull = `${pathname}${typeof window !== "undefined" ? window.location.search : ""}`;
    if (currentFull !== step.route) {
      router.push(step.route, { locale });
    }
  }, [open, story, step, session.personId, locale, pathname, router, setDemoDate]);

  // Highlight and scroll to the step's [data-tour] anchor smoothly (reduced-motion aware).
  useEffect(() => {
    if (!open || typeof document === "undefined") {
      clearTourHighlight();
      return;
    }

    let cancelled = false;
    let attempts = 0;

    const tryAttach = () => {
      if (cancelled) return;
      const target = document.querySelector<HTMLElement>(`[data-tour="${step.anchor}"]`);
      if (target) {
        clearTourHighlight();
        target.setAttribute("data-tour-active", "true");
        const reduced =
          typeof window !== "undefined" &&
          window.matchMedia("(prefers-reduced-motion: reduce)").matches;
        target.scrollIntoView({
          behavior: reduced ? "auto" : "smooth",
          block: "center",
          inline: "nearest",
        });
        return;
      }
      if (attempts < 18) {
        attempts += 1;
        timer = window.setTimeout(tryAttach, 85);
      } else {
        clearTourHighlight();
      }
    };

    let timer = window.setTimeout(tryAttach, 60);

    return () => {
      cancelled = true;
      window.clearTimeout(timer);
      clearTourHighlight();
    };
  }, [open, step.anchor, step.id, pathname]);

  const goBack = useCallback(() => {
    setStepIndex((i) => Math.max(0, i - 1));
  }, []);

  const goNext = useCallback(() => {
    if (step.action && !actionDone) return;
    if (isLast) finish();
    else setStepIndex((i) => Math.min(STORY_STEPS.length - 1, i + 1));
  }, [step, actionDone, isLast, finish]);

  // Keyboard support: Escape skips; Left/Right arrows navigate when not editing text.
  useEffect(() => {
    if (!open) return;
    const onKeyDown = (e: KeyboardEvent) => {
      const target = e.target as HTMLElement | null;
      const tag = target?.tagName ?? "";
      if (tag === "INPUT" || tag === "TEXTAREA" || tag === "SELECT") return;
      if (e.key === "Escape") {
        e.preventDefault();
        finish();
      } else if (e.key === "ArrowLeft" && !isFirst) {
        e.preventDefault();
        goBack();
      } else if (e.key === "ArrowRight" && actionDone) {
        e.preventDefault();
        goNext();
      }
    };
    window.addEventListener("keydown", onKeyDown);
    return () => window.removeEventListener("keydown", onKeyDown);
  }, [open, isFirst, actionDone, finish, goBack, goNext]);

  const handleDoIt = async () => {
    if (!step.action || !story || doingAction || actionDone) return;
    setDoingAction(true);
    try {
      await step.action.run(story, act);
    } finally {
      setDoingAction(false);
    }
  };

  if (!open || !story) return null;

  const params = storyStepParams(story, locale, {
    novToPay: MONTH_NOV.toPay,
    novIfFixed: MONTH_NOV.toPayIfFixed,
    portalExpectedOn: UNKNOWN_RECORD_PORTAL_ON,
    creditIfTilesKept: MONTH_NOV_TILES_KEPT.creditConfirmed,
    toPayIfTilesKept: MONTH_NOV_TILES_KEPT.toPay,
  });
  const stepDateLabel = formatStoryDate(step.demoDate, locale, "day");
  const isOwnerBottomNavRoute =
    pathname === "/khata" ||
    pathname.startsWith("/needs") ||
    pathname.startsWith("/activity") ||
    pathname.startsWith("/capture") ||
    pathname.startsWith("/case");

  return (
    <aside
      role="region"
      aria-label={t("storyLabel")}
      aria-live="polite"
      className={cn(
        "no-print fixed right-3 left-3 z-40 max-h-[calc(100dvh-6rem)] overflow-y-auto rounded-2xl border border-navy/25 bg-surface shadow-[0_20px_50px_-15px_rgb(15_30_54/0.45)] sm:right-5 sm:left-auto sm:w-[26.5rem]",
        isOwnerBottomNavRoute ? "bottom-[4.5rem] md:bottom-5" : "bottom-4 md:bottom-5"
      )}
    >
      <div className="flex items-center justify-between gap-2 bg-navy px-3.5 py-2 text-xs text-paper">
        <div className="flex flex-wrap items-center gap-2">
          <span className="rounded-full bg-brass px-2 py-0.5 font-semibold text-navy">
            {t("chapterProgress", { chapter: step.chapter, total: TOTAL_STORY_CHAPTERS })}
          </span>
          <span className="font-medium text-paper/85 tabular-nums">{stepDateLabel}</span>
        </div>
        <button
          type="button"
          onClick={finish}
          aria-label={t("skip")}
          className="inline-flex min-h-8 min-w-8 items-center justify-center rounded-full text-paper/80 hover:bg-white/10 hover:text-paper focus-visible:ring-2 focus-visible:ring-brass focus-visible:outline-none"
        >
          <X className="size-4" aria-hidden="true" />
        </button>
      </div>

      <div className="space-y-3 p-3.5 sm:p-4">
        <div className="flex items-start gap-3">
          <KaavalMascot variant={step.pose} size="sm" className="mt-0.5 shrink-0" />
          <div className="min-w-0 space-y-1">
            <h2 className="font-display text-base font-semibold leading-snug text-ink">
              {t(step.titleKey, params)}
            </h2>
            <p className="text-sm leading-relaxed text-ink-soft">{t(step.bodyKey, params)}</p>
          </div>
        </div>

        {step.action && (
          <div
            className={cn(
              "rounded-xl border px-3 py-2.5 text-xs",
              actionDone
                ? "border-settled/35 bg-settled/10 text-settled"
                : "border-brass/50 bg-brass-soft/45 text-ink"
            )}
          >
            {actionDone ? (
              <p className="flex items-center gap-1.5 font-semibold">
                <StatusIcon state="done" className="size-4 shrink-0" />
                <span>{t(step.action.doneKey)}</span>
              </p>
            ) : (
              <div className="flex flex-wrap items-center justify-between gap-2">
                <p className="font-medium text-ink">{t(step.action.waitingHintKey)}</p>
                <StoryButton
                  variant="primary"
                  disabled={doingAction}
                  onClick={() => void handleDoIt()}
                  className="min-h-9 px-3 text-xs"
                >
                  {t(step.action.labelKey)}
                </StoryButton>
              </div>
            )}
          </div>
        )}

        <div className="flex items-center justify-between gap-2 border-t border-paper-edge pt-2.5">
          <span className="text-xs font-medium text-ink-soft tabular-nums">
            {t("stepCounter", { current: clampedIndex + 1, total: STORY_STEPS.length })}
          </span>
          <div className="flex items-center gap-1.5">
            <StoryButton variant="quiet" onClick={finish} className="min-h-9 px-2.5 text-xs">
              {t("skip")}
            </StoryButton>
            {!isFirst && (
              <StoryButton variant="secondary" onClick={goBack} className="min-h-9 px-3 text-xs">
                {t("back")}
              </StoryButton>
            )}
            <StoryButton
              variant="primary"
              disabled={Boolean(step.action && !actionDone)}
              onClick={goNext}
              className="min-h-9 px-3.5 text-xs"
            >
              {isLast ? t("done") : t("next")}
            </StoryButton>
          </div>
        </div>
      </div>
    </aside>
  );
}
