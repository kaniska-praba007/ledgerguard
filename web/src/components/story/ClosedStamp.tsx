"use client";

import { useTranslations } from "next-intl";
import { cn } from "cn";

/**
 * The month-closed rubber stamp, in calm violet ink (signature moment 4).
 * Displays recorded close date, CA sign-off, and L2 approval count (never invented time metrics).
 */
export function ClosedStamp({
  closedOnLabel,
  caSignedLabel,
  approvalsCount,
  animate,
  className,
}: {
  closedOnLabel: string;
  caSignedLabel?: string;
  approvalsCount: number;
  animate: boolean;
  className?: string;
}) {
  const t = useTranslations("story.khata");
  return (
    <div className={cn("pointer-events-none select-none", className)}>
      <svg width="0" height="0" className="absolute" aria-hidden="true">
        <filter id="stamp-rough">
          <feTurbulence type="fractalNoise" baseFrequency="0.9" numOctaves="2" seed="7" />
          <feDisplacementMap in="SourceGraphic" scale="2.2" />
        </filter>
      </svg>
      <div
        role="img"
        aria-label={`${t("closedStamp")} ${closedOnLabel}`}
        className={cn(
          "inline-block -rotate-[6deg] rounded-md border-[3px] border-double border-stamp bg-surface/90 px-3.5 py-2 text-center text-stamp opacity-95 [filter:url(#stamp-rough)]",
          animate && "stamp-land"
        )}
      >
        <p className="text-lg font-bold tracking-wide">{t("closedStamp")}</p>
        <p className="mt-0.5 text-[0.72rem] font-medium leading-tight">
          {t("closedDateLine", { date: closedOnLabel })}
        </p>
        {caSignedLabel && (
          <p className="text-[0.68rem] leading-tight opacity-85">{caSignedLabel}</p>
        )}
        <p className="text-[0.68rem] leading-tight opacity-85">
          {t("approvalsRecorded", { count: approvalsCount })}
        </p>
      </div>
    </div>
  );
}
