"use client";

import { useTranslations } from "next-intl";
import { cn } from "cn";

/**
 * Marks sample or illustrative data where it appears (AGENTS.md non-negotiable 4).
 * `kind="illustrative"` is for story figures that are not measurements.
 */
export function SampleMark({
  kind = "sample",
  className,
}: {
  kind?: "sample" | "illustrative";
  className?: string;
}) {
  const t = useTranslations("story.common");
  return (
    <span
      title={kind === "illustrative" ? t("illustrative") : t("sampleData")}
      className={cn(
        "inline-flex items-center rounded-sm border border-dashed border-current px-1 align-middle font-sans text-[0.65rem] leading-4 font-medium opacity-80",
        className
      )}
    >
      {t("sample")}
      {kind === "illustrative" && <span aria-hidden="true">*</span>}
    </span>
  );
}
