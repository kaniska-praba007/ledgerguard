"use client";

import { useState } from "react";
import { useTranslations } from "next-intl";
import type { KaavalVariant } from "./KaavalMascot";
import { KaavalSheet } from "./KaavalSheet";
import { StoryButton } from "./StoryButton";

const TOUR_STEPS: { pose: KaavalVariant; titleKey: string; bodyKey: string }[] = [
  { pose: "wave", titleKey: "step1Title", bodyKey: "step1Body" },
  { pose: "needs-you", titleKey: "step2Title", bodyKey: "step2Body" },
  { pose: "audit", titleKey: "step3Title", bodyKey: "step3Body" },
];

/**
 * First-visit 3-step Kaaval tour, once per session (sessionStorage via KaavalFeedbackProvider).
 * Built on KaavalSheet (<dialog>) so only one pop-up surface is open at a time.
 */
export function KaavalTour({
  open,
  onDone,
}: {
  open: boolean;
  onDone: () => void;
}) {
  const t = useTranslations("story.tour");
  const [stepIndex, setStepIndex] = useState(0);

  const step = TOUR_STEPS[stepIndex] ?? TOUR_STEPS[0];
  const isFirst = stepIndex === 0;
  const isLast = stepIndex === TOUR_STEPS.length - 1;

  return (
    <KaavalSheet open={open} onClose={onDone} title={t(step.titleKey)} pose={step.pose}>
      <div className="space-y-4">
        <p className="text-base leading-relaxed text-ink">{t(step.bodyKey)}</p>
        <div className="flex items-center justify-between gap-2 border-t border-paper-edge pt-3">
          <span className="text-xs font-medium text-ink-soft tabular-nums">
            {t("stepCounter", { current: stepIndex + 1, total: TOUR_STEPS.length })}
          </span>
          <div className="flex items-center gap-2">
            <StoryButton variant="quiet" onClick={onDone}>
              {t("skip")}
            </StoryButton>
            {!isFirst && (
              <StoryButton variant="secondary" onClick={() => setStepIndex((i) => Math.max(0, i - 1))}>
                {t("back")}
              </StoryButton>
            )}
            <StoryButton
              variant="primary"
              onClick={() => {
                if (isLast) onDone();
                else setStepIndex((i) => Math.min(TOUR_STEPS.length - 1, i + 1));
              }}
            >
              {isLast ? t("done") : t("next")}
            </StoryButton>
          </div>
        </div>
      </div>
    </KaavalSheet>
  );
}
