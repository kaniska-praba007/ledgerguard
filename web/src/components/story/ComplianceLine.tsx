"use client";

import { useLocale, useTranslations } from "next-intl";
import { useStoryStatus } from "@/lib/story/repo";
import { formatStoryDate } from "@/lib/story/format";
import { cn } from "cn";

/**
 * Always visible, on every screen: what this is and isn't (AGENTS.md non-negotiable 4).
 * When the real date falls outside the sample's dates, it says which end is shown.
 */
export function ComplianceLine({ className }: { className?: string }) {
  const tApp = useTranslations("app");
  const t = useTranslations("story.shell");
  const tCommon = useTranslations("story.common");
  const locale = useLocale();
  const { story, outsideWindow } = useStoryStatus();
  const after = story ? story.asOf === story.dataWindow.to : false;

  return (
    <div className={cn("no-print border-b border-brass/35 bg-navy px-3 py-1 text-[0.7rem] leading-5 text-paper", className)}>
      <p className="mx-auto flex max-w-7xl flex-wrap items-center gap-x-2">
        <span className="font-medium" lang="en">{tApp("complianceBadge")}</span>
        {story?.business.sample && (
          <span className="rounded-sm border border-dashed border-brass/70 px-1.5 text-[#f6ead2]">{tCommon("sampleData")}</span>
        )}
        {story && outsideWindow && (
          <span className="font-medium">
            {after
              ? t("outsideAfter", { date: formatStoryDate(story.dataWindow.to, locale, "full") })
              : t("outsideBefore", { date: formatStoryDate(story.dataWindow.from, locale, "full") })}
          </span>
        )}
      </p>
    </div>
  );
}
