"use client";

import { useTranslations } from "next-intl";
import { ChevronRight } from "lucide-react";
import { Link } from "@/i18n/navigation";
import { KaavalIcon } from "@/components/icons/vocab";
import type { ChaseCase, FeedItem, StorySnapshot } from "@/lib/story/types";
import { ACTIVITY_HREF, caseById, feedNewestFirst, needsForRole, pendingProposals, useStory } from "@/lib/story/repo";
import { cn } from "cn";
import { FeedList, FeedRow, PlanList, ProposalCard, RuleList } from "./AgentParts";
import { KaavalSays } from "./KaavalSays";
import { StoryLink } from "./StoryButton";
import { StoryEmpty } from "./StoryStates";

/** The approval behind an L2 feed step: the proposal for the same Decision Card, or case open stamp. */
export function approvalFinder(story: StorySnapshot) {
  return (f: FeedItem): FeedItem["undone"] => {
    if (f.level !== "L2") return undefined;
    if (f.decisionId) {
      const p = story.proposals?.find((x) => x.decisionId === f.decisionId && x.status === "approved");
      if (p?.decided) return p.decided;
    }
    if (f.kind === "message_drafted" && f.caseId) {
      const c = caseById(story, f.caseId);
      if (c && "events" in c && (c as ChaseCase).events) {
        const wantKind = f.params?.round === 2 || f.evidenceRefs.includes("round-2") ? "rechase_opened" : "chase_opened";
        const ev = [...((c as ChaseCase).events ?? [])].reverse().find((e) => e.kind === wantKind && e.by);
        if (ev?.by) return { by: ev.by, on: ev.at, time: ev.time ?? "" };
      }
    }
    return undefined;
  };
}

/**
 * "What Kaaval did": the invisible work made visible. What needs you first, then the month's
 * plan, then every step with its reason, then the rules Kaaval remembers.
 */
export function ActivityScreen() {
  const t = useTranslations("story.agent");
  const tCommon = useTranslations("story.common");
  const { story, me } = useStory();
  const pending = me ? needsForRole(story, me.role) : pendingProposals(story);
  const feed = feedNewestFirst(story);
  const done = feed.filter((f) => f.actor.type === "agent" && !f.undone).length;

  return (
    <div className="space-y-6 py-4 @3xl/app:grid @3xl/app:grid-cols-[minmax(0,1fr)_minmax(0,1.2fr)] @3xl/app:gap-x-10 @3xl/app:space-y-0">
      <div className="space-y-6">
        <KaavalSays tone={pending.length ? "alert" : "good"}>
          {pending.length ? t("say", { done, need: pending.length }) : t("sayNone", { done })}
        </KaavalSays>

        {pending.length > 0 && (
          <section className="space-y-3 px-4 @3xl/app:px-0">
            <h2 className="text-lg font-semibold">{t("needsYou")}</h2>
            {pending.map((p) => (
              <ProposalCard key={p.id} story={story} p={p} />
            ))}
          </section>
        )}

        {story.plan && (
          <section className="px-4 @3xl/app:px-0">
            <h2 className="mb-2 text-lg font-semibold">{t("plan")}</h2>
            <PlanList story={story} plan={story.plan} />
          </section>
        )}

        {(story.learnedRules?.length ?? 0) > 0 && (
          <section className="px-4 @3xl/app:px-0">
            <h2 className="mb-1 text-lg font-semibold">{t("remember")}</h2>
            <RuleList story={story} />
          </section>
        )}
      </div>

      <div className="space-y-4 px-4 @3xl/app:px-0">
        <h2 className="text-lg font-semibold">{t("did")}</h2>
        {feed.length === 0 ? (
          <StoryEmpty message={t("emptyFeed")} />
        ) : (
          <FeedList story={story} items={feed} approvalFor={approvalFinder(story)} />
        )}
        <p className="border-t border-ink/15 pt-3 text-sm text-ink-soft">{t("never")}</p>
        <StoryLink variant="secondary" href="/khata">
          {tCommon("backHome")}
        </StoryLink>
      </div>
    </div>
  );
}

/** On the khata page (phone and tablet): one row, one tap to "What Kaaval did". */
export function ActivityEntry({ className }: { className?: string }) {
  const t = useTranslations("story.agent");
  const { story, me } = useStory();
  const need = (me ? needsForRole(story, me.role) : pendingProposals(story)).length;
  return (
    <Link
      href={ACTIVITY_HREF}
      className={cn(
        "flex min-h-14 items-center gap-3 border-b border-ink/10 px-4 py-2 outline-none focus-visible:ring-2 focus-visible:ring-brass active:bg-white/60 @3xl/app:px-0",
        className
      )}
    >
      <span className="flex size-10 shrink-0 items-center justify-center rounded-full bg-brass/15">
        <KaavalIcon className="size-5" />
      </span>
      <span className="flex-1 font-medium">{t("open")}</span>
      <span className={cn("text-sm", need ? "font-medium text-bahi" : "text-ink-soft")}>{t("openCount", { need })}</span>
      <ChevronRight className="size-5 text-ink-soft" aria-hidden="true" />
    </Link>
  );
}

/** On wide screens the khata page keeps the agent's work beside it: what needs you, then the latest steps. */
export function ActivityPanel({ className }: { className?: string }) {
  const t = useTranslations("story.agent");
  const { story, me } = useStory();
  const pending = me ? needsForRole(story, me.role) : pendingProposals(story);
  const recent = feedNewestFirst(story).slice(0, 5);
  const approvalFor = approvalFinder(story);
  return (
    <aside aria-label={t("title")} className={cn("space-y-4 border-l border-ink/10 pl-6", className)}>
      <h2 className="flex items-center gap-2 text-lg font-semibold">
        <KaavalIcon className="size-5" />
        {t("title")}
      </h2>
      {pending.map((p) => (
        <ProposalCard key={p.id} story={story} p={p} />
      ))}
      <ul className="divide-y divide-ink/10">
        {recent.map((f) => (
          <FeedRow key={f.id} story={story} item={f} approval={approvalFor(f)} compact />
        ))}
      </ul>
      <Link href={ACTIVITY_HREF} className="inline-flex items-center gap-1 text-sm font-medium underline underline-offset-4">
        {t("open")}
        <ChevronRight className="size-4" aria-hidden="true" />
      </Link>
    </aside>
  );
}
