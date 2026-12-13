"use client";

import { useLocale, useTranslations } from "next-intl";
import { ChevronRight } from "lucide-react";
import { Link } from "@/i18n/navigation";
import { formatStoryDate } from "@/lib/story/format";
import { needsForRole, nextCheckDate, useStory } from "@/lib/story/repo";
import { cn } from "cn";
import { KaavalMascot } from "./KaavalMascot";
import { ProposalCard } from "./AgentParts";
import { StoryEmpty, StoryLoading } from "./StoryStates";

export function NeedsBlock({
  limit,
  showHeading = true,
  className,
}: {
  limit?: number;
  showHeading?: boolean;
  className?: string;
}) {
  const t = useTranslations("story.needs");
  const locale = useLocale();
  const { story, me, loading } = useStory();

  if (!me && loading) {
    return <StoryLoading className={cn("px-0 py-4", className)} />;
  }

  const items = needsForRole(story, me?.role);
  const visible = typeof limit === "number" ? items.slice(0, limit) : items;
  const next = nextCheckDate(story);
  const emptyText = next
    ? `${t("empty")} · ${t("nextCheck", { date: formatStoryDate(next, locale, "day") })}`
    : t("empty");

  return (
    <section aria-labelledby="needs-heading" className={cn("space-y-2.5", className)}>
      {(showHeading || (typeof limit === "number" && items.length > limit)) && (
        <div className="flex items-baseline justify-between gap-2">
          {showHeading ? (
            <h2 id="needs-heading" className="text-sm font-medium text-ink-soft">
              {t("title")}
            </h2>
          ) : (
            <span />
          )}
          {typeof limit === "number" && items.length > limit && (
            <Link
              href="/needs"
              className="inline-flex items-center gap-0.5 text-sm font-medium text-ink underline decoration-ink/30 underline-offset-4 hover:decoration-ink"
            >
              {t("viewAll", { count: items.length })}
              <ChevronRight className="size-4" aria-hidden="true" />
            </Link>
          )}
        </div>
      )}

      {items.length === 0 ? (
        <StoryEmpty message={emptyText} />
      ) : (
        <ul className="space-y-2.5">
          {visible.map((p) => (
            <li key={p.id}>
              <ProposalCard story={story} p={p} />
            </li>
          ))}
        </ul>
      )}
    </section>
  );
}

/** O-2: everything waiting for this person, most urgent first. */
export function NeedsScreen() {
  const t = useTranslations("story.needs");
  const { story, me } = useStory();
  const pendingCount = needsForRole(story, me?.role).length;
  return (
    <div className="mx-auto max-w-2xl space-y-4 px-4 pt-4 pb-8 @3xl/app:px-0 @3xl/app:pt-6">
      <header className="flex items-center justify-between gap-3">
        <div>
          <h1 className="text-2xl font-semibold text-ink">{t("title")}</h1>
          <p className="mt-0.5 text-sm text-ink-soft">{t("subtitle")}</p>
        </div>
        {pendingCount > 0 && <KaavalMascot variant="needs-you" size="md" />}
      </header>
      <NeedsBlock showHeading={false} />
    </div>
  );
}
