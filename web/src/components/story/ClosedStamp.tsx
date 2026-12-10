"use client";

import { useTranslations } from "next-intl";
import { cn } from "cn";
import { SampleMark } from "./SampleMark";

/**
 * The month-closed rubber stamp, in violet office-stamp ink (signature moment 4).
 * It lands with motion only the first time it is shown.
 */
export function ClosedStamp({
  minutes,
  illustrative,
  animate,
  className,
}: {
  minutes: number;
  illustrative: boolean;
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
        aria-label={`${t("closedStamp")} ${t("minutes", { minutes })}`}
        className={cn(
          "inline-block -rotate-[8deg] rounded-md border-[3px] border-double border-stamp px-4 py-2 text-center text-stamp opacity-90 mix-blend-multiply [filter:url(#stamp-rough)]",
          animate && "stamp-land"
        )}
      >
        <p className="text-xl font-bold tracking-wide">{t("closedStamp")}</p>
        <p className="mt-0.5 text-xs font-medium">
          {t("minutes", { minutes })}{" "}
          {illustrative && <SampleMark kind="illustrative" className="text-stamp" />}
        </p>
      </div>
    </div>
  );
}
