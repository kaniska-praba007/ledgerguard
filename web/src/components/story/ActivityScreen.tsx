"use client";

import { useTranslations } from "next-intl";
import { ChevronRight } from "lucide-react";
import { Link } from "@/i18n/navigation";
import { KaavalIcon, StatusIcon } from "@/components/icons/vocab";
import type { ChaseCase, FeedItem, StorySnapshot } from "@/lib/story/types";
import { ACTIVITY_HREF, caseById, feedNewestFirst, needsForRole, pendingProposals, useStory } from "@/lib/story/repo";
import { cn } from "cn";
import { FeedList, FeedRow, PlanList, ProposalCard, RuleList } from "./AgentParts";
import { useKaavalFeedback } from "./KaavalFeedbackProvider";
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
  const feedback = useKaavalFeedback();
  const pending = me ? needsForRole(story, me.role) : pendingProposals(story);
  const feed = feedNewestFirst(story);
  const practiceItems = feedback?.practiceItems ?? [];
  const done = feed.filter((f) => f.actor.type === "agent" && !f.undone).length;

  return (
    <div className="mx-auto max-w-6xl space-y-5 px-3 py-4 @3xl/app:grid @3xl/app:grid-cols-[minmax(0,1fr)_minmax(0,1.2fr)] @3xl/app:gap-x-8 @3xl/app:space-y-0 @3xl/app:px-0">
      <div className="space-y-5">
        {/* Operational Agent Header */}
        <section className="overflow-hidden rounded-2xl border border-paper-edge bg-surface shadow-sm">
          <div className="flex items-center justify-between gap-2 bg-navy px-4 py-2.5 text-paper">
            <div className="flex items-center gap-2">
              <KaavalIcon className="size-5 shrink-0" />
              <span className="font-semibold">{t("title")}</span>
            </div>
            <span className="inline-flex items-center gap-1.5 rounded-full bg-paper/10 px-2.5 py-0.5 text-xs font-medium text-[#f6ead2]">
              <StatusIcon state={pending.length ? "approval" : "done"} className="size-4" />
              {pending.length ? t("openCount", { need: pending.length }) : t("allDoneBadge")}
            </span>
          </div>
          <div className="space-y-3 p-4">
            <KaavalSays
              tone={pending.length ? "alert" : "calm"}
              pose={pending.length ? "needs-you" : "analyze"}
              className="mx-0 border-0 bg-transparent p-0 shadow-none"
            >
              {pending.length ? t("say", { done, need: pending.length }) : t("sayNone", { done })}
            </KaavalSays>
            <div className="flex flex-wrap gap-1.5 border-t border-paper-edge pt-2.5 text-[0.68rem] text-ink-soft">
              <span className="inline-flex items-center gap-1 rounded-full bg-paper px-2 py-0.5">
                <StatusIcon state="done" className="size-3.5" />
                {t("states.done")}
              </span>
              <span className="inline-flex items-center gap-1 rounded-full bg-paper px-2 py-0.5">
                <StatusIcon state="approval" className="size-3.5" />
                {t("states.approval")}
              </span>
              <span className="inline-flex items-center gap-1 rounded-full bg-paper px-2 py-0.5">
                <StatusIcon state="escalated" className="size-3.5" />
                {t("states.escalated")}
              </span>
              <span className="inline-flex items-center gap-1 rounded-full bg-paper px-2 py-0.5">
                <StatusIcon state="queued" className="size-3.5" />
                {t("states.queued")}
              </span>
            </div>
          </div>
        </section>

        {pending.length > 0 && (
          <section className="space-y-2.5">
            <h2 className="text-sm font-semibold tracking-wide text-ink-soft uppercase">{t("needsYou")}</h2>
            {pending.map((p) => (
              <ProposalCard key={p.id} story={story} p={p} />
            ))}
          </section>
        )}

        {story.plan && (
          <section className="rounded-2xl border border-paper-edge bg-surface p-4">
            <h2 className="mb-3 text-sm font-semibold tracking-wide text-ink-soft uppercase">{t("plan")}</h2>
            <PlanList story={story} plan={story.plan} />
          </section>
        )}

        {(story.learnedRules?.length ?? 0) > 0 && (
          <section data-tour="learned-rules" className="rounded-2xl border border-paper-edge bg-surface p-4">
            <h2 className="mb-1 text-sm font-semibold tracking-wide text-ink-soft uppercase">{t("remember")}</h2>
            <RuleList story={story} />
          </section>
        )}
      </div>

      <div data-tour="activity-feed" className="space-y-4 rounded-2xl border border-paper-edge bg-surface p-4 self-start">
        <div className="flex items-center justify-between gap-2 border-b border-paper-edge pb-2.5">
          <h2 className="text-base font-semibold text-ink">{t("did")}</h2>
          <span className="text-xs text-ink-soft tabular-nums">{t("stepCount", { count: feed.length + practiceItems.length })}</span>
        </div>
        {practiceItems.length > 0 && (
          <ul className="space-y-2 border-b border-paper-edge pb-3">
            {practiceItems.map((p) => (
              <li key={p.id} className="flex items-start justify-between gap-2 rounded-lg bg-paper px-3 py-2 text-xs text-ink">
                <span>{t("practiceFeedLine", { fileName: p.fileName })}</span>
                <span className="shrink-0 rounded-sm border border-dashed border-ink/35 px-1 text-[0.65rem] text-ink-soft">
                  {tCommon("simulated")}
                </span>
              </li>
            ))}
          </ul>
        )}
        {feed.length === 0 && practiceItems.length === 0 ? (
          <StoryEmpty message={t("emptyFeed")} />
        ) : (
          <FeedList story={story} items={feed} approvalFor={approvalFinder(story)} />
        )}
        <p className="border-t border-paper-edge pt-3 text-xs text-ink-soft">{t("never")}</p>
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
