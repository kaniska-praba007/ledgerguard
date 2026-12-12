"use client";

import { useEffect, useState } from "react";
import { useTranslations } from "next-intl";
import { useRouter } from "@/i18n/navigation";
import { StatusIcon } from "@/components/icons/vocab";
import { fetchDecision, StoryApiError } from "@/lib/api/story";
import { isMockActive } from "@/lib/env";
import type { DecisionView, FeedItem, PlanItem, Proposal, StorySnapshot } from "@/lib/story/types";
import { act, caseHref, caseRefOfProposal, decisionById, ruleById, useStoryStatus } from "@/lib/story/repo";
import { cn } from "cn";
import { FEED_ICONS, useAgentText } from "./agentText";
import { Sheet } from "./Sheet";
import { StoryButton, StoryLink } from "./StoryButton";
import { StoryLoading, StoryStatusBanner } from "./StoryStates";


// ---------- "Why did you do this?" ----------

const decisionCache = new Map<string, DecisionView>();

/** Opens the Decision Card behind a step: what it read, how sure, the check, and whose OK. */
export function WhyStep({
  story,
  decisionId,
  approval,
  fallbackWhy,
  className,
  ask = "done",
}: {
  story: StorySnapshot;
  decisionId?: string;
  approval?: FeedItem["undone"];
  fallbackWhy?: string;
  className?: string;
  /** "done": a step already taken ("Why did you do this?"); "proposed": not yet ("Why?"). */
  ask?: "done" | "proposed";
}) {
  const x = useAgentText(story);
  const tCommon = useTranslations("story.common");
  const { effectivePersonId } = useStoryStatus();
  const [open, setOpen] = useState(false);
  const [reloadNonce, setReloadNonce] = useState(0);
  const [loaded, setLoaded] = useState<{ key: string; data: DecisionView } | null>(null);
  const [error, setError] = useState<StoryApiError | Error | null>(null);

  const mockActive = isMockActive();
  const mockDecision = mockActive ? decisionById(decisionId) : undefined;
  const cacheKey = decisionId ? `${effectivePersonId}|${decisionId}` : "";
  const liveDecision = !mockActive && cacheKey
    ? (loaded?.key === cacheKey ? loaded.data : decisionCache.get(cacheKey) ?? null)
    : null;

  useEffect(() => {
    if (!open || mockActive || !decisionId) return;
    if (decisionCache.has(cacheKey) && reloadNonce === 0) return;
    let cancelled = false;
    fetchDecision(decisionId, effectivePersonId)
      .then((data) => {
        if (cancelled) return;
        decisionCache.set(cacheKey, data);
        setLoaded({ key: cacheKey, data });
        setError(null);
      })
      .catch((err: unknown) => {
        if (cancelled) return;
        setError(err instanceof Error ? err : new Error(String(err)));
      });
    return () => {
      cancelled = true;
    };
  }, [open, mockActive, decisionId, effectivePersonId, cacheKey, reloadNonce]);

  if (!decisionId) return null;
  if (mockActive && !mockDecision) return null;

  const d = mockActive ? mockDecision : liveDecision;
  const loading = open && !mockActive && !d && !error;
  const retry = () => {
    setError(null);
    if (cacheKey) decisionCache.delete(cacheKey);
    setReloadNonce((n) => n + 1);
  };

  const row = (label: string, value: React.ReactNode) => (
    <div className="grid grid-cols-[8.5rem_1fr] gap-3 border-b border-ink/10 py-2.5 last:border-0">
      <dt className="text-sm text-ink-soft">{label}</dt>
      <dd>{value}</dd>
    </div>
  );
  return (
    <>
      <button type="button" onClick={() => setOpen(true)} className={cn("text-sm text-ink-soft underline decoration-ink/30 underline-offset-4", className)}>
        {ask === "done" ? x.t("whyDid") : tCommon("why")}
      </button>
      <Sheet open={open} onClose={() => setOpen(false)} title={x.t("decision.title")}>
        {loading && <StoryLoading className="px-0 py-2" />}
        {!loading && error && !d && (
          <div className="space-y-3">
            <StoryStatusBanner error={error} onRetry={retry} compact />
            {fallbackWhy && <p className="text-sm text-ink-soft">{fallbackWhy}</p>}
          </div>
        )}
        {d && (
          <>
            {d.explanation?.text && <p className="mb-3 text-sm leading-relaxed text-ink">{d.explanation.text}</p>}
            <dl>
              {row(
                x.t("decision.looked"),
                <ul className="space-y-0.5">
                  {[...new Set(d.inputs.map((ref) => x.evidenceLabel(ref)))].map((label) => (
                    <li key={label}>{label}</li>
                  ))}
                </ul>
              )}
              {row(x.t("decision.sure"), d.confidence === "high" ? x.t("decision.high") : x.t("decision.low"))}
              {row(
                x.t("decision.checked"),
                <span className="flex items-center gap-1.5">
                  <StatusIcon state={d.verifier === "passed" ? "done" : "failed"} className="size-4" />
                  {d.verifier === "passed" ? x.t("decision.passed") : x.t("decision.stopped")}
                </span>
              )}
              {row(
                x.t("decision.ok"),
                d.autonomyLevel !== "L2"
                  ? x.t("decision.okNotNeeded")
                  : approval
                    ? x.t("decision.okGiven", { name: x.name(approval.by), date: x.day(approval.on), time: approval.time })
                    : x.t("decision.okWaiting")
              )}
            </dl>
            {d.ruleRef && (
              <details className="mt-3 text-sm text-ink-soft">
                <summary className="cursor-pointer">{x.t("decision.rule")}</summary>
                {/* English rule reference, for the CA. */}
                <p className="mt-1 font-mono text-xs">{d.ruleRef}</p>
              </details>
            )}
          </>
        )}
      </Sheet>
    </>
  );
}

// ---------- Feed ----------

export function FeedRow({ story, item, approval, compact = false }: { story: StorySnapshot; item: FeedItem; approval?: FeedItem["undone"]; compact?: boolean }) {
  const x = useAgentText(story);
  const { acting } = useStoryStatus();
  const Icon = FEED_ICONS[x.feedIcon(item)];
  const undoable = item.kind === "rule_applied" && !item.undone;
  const badge =
    item.undone
      ? x.t("badge.undone", { name: x.name(item.undone.by) })
      : item.actor.type === "person"
        ? null
        : item.level === "L2"
          ? approval
            ? approval.time
              ? x.t("badge.approved", { name: x.name(approval.by), date: x.day(approval.on), time: approval.time })
              : x.t("badge.approvedNoTime", { name: x.name(approval.by), date: x.day(approval.on) })
            : x.t("badge.waiting")
          : x.t("badge.auto");
  return (
    <li className={cn("grid grid-cols-[2.5rem_1fr] gap-3 py-3", item.undone && "opacity-60")}>
      <span
        className={cn(
          "flex size-10 items-center justify-center rounded-full",
          item.actor.type === "person" ? "bg-ink/5 text-ink" : "bg-brass/15 text-ink"
        )}
      >
        <Icon className="size-5" />
      </span>
      <div className="min-w-0">
        <p className={cn("leading-snug", item.undone && "line-through")}>{x.feedLine(item)}</p>
        <p className="mt-1 flex flex-wrap items-center gap-x-3 gap-y-1 text-sm text-ink-soft">
          {item.time && <span className="figures tabular-nums">{item.time}</span>}
          {badge && <span>{badge}</span>}
          {!compact && <WhyStep story={story} decisionId={item.decisionId} approval={approval} />}
          {undoable && (
            <button
              type="button"
              disabled={acting}
              onClick={() => void act({ type: "step_undone", feedId: item.id })}
              className="font-medium text-bahi underline underline-offset-4 disabled:opacity-50"
            >
              {x.t("undo")}
            </button>
          )}
        </p>
      </div>
    </li>
  );
}

/** Feed items grouped by day, newest day first. */
export function FeedList({ story, items, approvalFor }: { story: StorySnapshot; items: FeedItem[]; approvalFor: (f: FeedItem) => FeedItem["undone"] }) {
  const x = useAgentText(story);
  const days: { day: string; items: FeedItem[] }[] = [];
  for (const f of items) {
    const last = days[days.length - 1];
    if (last?.day === f.at) last.items.push(f);
    else days.push({ day: f.at, items: [f] });
  }
  return (
    <div className="space-y-4">
      {days.map((d) => (
        <section key={d.day}>
          <h3 className="text-sm font-medium text-ink-soft">{x.day(d.day)}</h3>
          <ul className="divide-y divide-ink/10">
            {d.items.map((f) => (
              <FeedRow key={f.id} story={story} item={f} approval={approvalFor(f)} />
            ))}
          </ul>
        </section>
      ))}
    </div>
  );
}

// ---------- Proposals ----------

/** Something Kaaval wants to do that needs a person: what, why, evidence, and the choice. */
export function ProposalCard({ story, p }: { story: StorySnapshot; p: Proposal }) {
  const x = useAgentText(story);
  const router = useRouter();
  const { acting, canWrite } = useStoryStatus();
  const mockActive = isMockActive();
  const skip = () => void act({ type: "proposal_skipped", proposalId: p.id });
  const round: 1 | 2 = p.params?.round === 2 || p.decisionId.endsWith("-2") ? 2 : 1;
  const chaseRef = caseRefOfProposal(p);
  let actions: React.ReactNode = null;
  let hasWriteButton = false;
  if (p.kind === "send_chase" && chaseRef) {
    hasWriteButton = true;
    actions = mockActive ? (
      <>
        <StoryLink href={caseHref.send(chaseRef, round)}>{x.t("proposal.approve")}</StoryLink>
        <StoryLink variant="secondary" href={caseHref.send(chaseRef, round, true)}>
          {x.t("proposal.edit")}
        </StoryLink>
        <StoryButton variant="quiet" disabled={!canWrite || acting} onClick={skip}>
          {x.t("proposal.skip")}
        </StoryButton>
      </>
    ) : (
      <>
        <StoryButton
          disabled={!canWrite || acting}
          onClick={async () => {
            const ok = await act({ type: "proposal_approved", proposalId: p.id });
            if (ok) router.push(caseHref.send(chaseRef, round));
          }}
        >
          {x.t("proposal.approve")}
        </StoryButton>
        <StoryButton variant="quiet" disabled={!canWrite || acting} onClick={skip}>
          {x.t("proposal.skip")}
        </StoryButton>
      </>
    );
  } else if (p.kind === "ims_action" && p.caseId) {
    hasWriteButton = true;
    actions = (
      <>
        <StoryButton disabled={!canWrite || acting} onClick={() => void act({ type: "unknown_decided", caseId: p.caseId!, choice: "reject" })}>
          {x.t("proposal.approve")}
        </StoryButton>
        <StoryLink variant="secondary" href={caseHref.open(p.caseId)}>
          {x.t("proposal.edit")}
        </StoryLink>
        <StoryButton variant="quiet" disabled={!canWrite || acting} onClick={skip}>
          {x.t("proposal.skip")}
        </StoryButton>
      </>
    );
  } else if (p.kind === "remember_rule" && p.ruleId) {
    hasWriteButton = true;
    actions = (
      <>
        <StoryButton disabled={!canWrite || acting} onClick={() => void act({ type: "rule_accepted", ruleId: p.ruleId! })}>
          {x.t("proposal.remember")}
        </StoryButton>
        <StoryButton variant="secondary" disabled={!canWrite || acting} onClick={() => void act({ type: "rule_declined", ruleId: p.ruleId! })}>
          {x.t("proposal.dontRemember")}
        </StoryButton>
      </>
    );
  } else if (p.kind === "confirm_reading" && p.question) {
    hasWriteButton = true;
    const q = p.question;
    // Low confidence: one question, two big answers, never a guess.
    actions = (
      <div className="grid w-full grid-cols-2 gap-2">
        {q.options.map((o) => (
          <StoryButton
            key={o}
            variant="secondary"
            disabled={!canWrite || acting}
            className="min-h-14 text-base"
            onClick={() => void act({ type: "capture_corrected", billId: q.billId, field: q.field, value: o })}
          >
            {x.t(`use.${o as "for_sale" | "shop_floor"}`)}
          </StoryButton>
        ))}
      </div>
    );
  } else if (p.kind === "confirm_match" && p.question) {
    hasWriteButton = true;
    const q = p.question;
    actions = (
      <div className="grid w-full grid-cols-2 gap-2">
        {q.options.map((o, idx) => (
          <StoryButton
            key={o}
            variant={idx === 0 ? "primary" : "secondary"}
            disabled={!canWrite || acting}
            className="min-h-14 text-base"
            onClick={() => void act({ type: "capture_corrected", billId: q.billId, field: q.field, value: o })}
          >
            {o === "yes" || o === "match" || o === "same"
              ? x.t("proposal.matchYes")
              : o === "no" || o === "not_match" || o === "different"
                ? x.t("proposal.matchNo")
                : o}
          </StoryButton>
        ))}
      </div>
    );
  }
  const whyText = x.proposalWhy(p);
  return (
    <article className="pop-in rounded-xl border border-ink/15 bg-white px-4 py-3 shadow-[0_1px_0_rgb(0_0_0/0.04)]">
      <p className="font-medium leading-snug">{x.proposalTitle(p)}</p>
      <p className="mt-1 flex flex-wrap items-center gap-x-3 text-sm text-ink-soft">
        <span>{whyText}</span>
        <WhyStep story={story} decisionId={p.decisionId} fallbackWhy={whyText} ask="proposed" />
      </p>
      {p.draft && (
        <p className="mt-2 line-clamp-2 rounded-lg rounded-tl-none bg-[#d9fdd3] px-3 py-2 text-sm">{p.draft.text}</p>
      )}
      <div className="mt-3 flex flex-wrap items-center gap-2">{actions}</div>
      {!canWrite && hasWriteButton && (
        <p className="mt-2 text-xs text-ink-soft">{x.t("proposal.comingSoonWrite")}</p>
      )}
    </article>
  );
}

// ---------- Plan ----------

export function PlanList({ story, plan }: { story: StorySnapshot; plan: PlanItem[] }) {
  const x = useAgentText(story);
  const next = plan.find((p) => p.status !== "done");
  return (
    <ol className="space-y-1.5">
      <li className="flex items-center gap-2.5 text-ink-soft">
        <StatusIcon state="done" className="size-5" />
        {x.t("planAlways")}
      </li>
      {plan.map((p) => (
        <li key={p.id} className={cn("flex items-center gap-2.5", p === next && "font-medium")}>
          <StatusIcon state={p.status === "done" ? "done" : "waiting"} className="size-5" />
          <span className="figures w-20 shrink-0 tabular-nums text-ink-soft">{x.day(p.dueOn)}</span>
          <span>{x.t(`run.${p.runKind}`)}</span>
        </li>
      ))}
    </ol>
  );
}

// ---------- Learned rules ----------

export function RuleList({ story }: { story: StorySnapshot }) {
  const x = useAgentText(story);
  const rules = story.learnedRules ?? [];
  return (
    <ul className="divide-y divide-ink/10">
      {rules.map((r) => (
        <li key={r.id} className="py-2.5">
          <p className={cn(r.status === "declined" && "text-ink-soft line-through")}>{x.ruleTitle(ruleById(story, r.id))}</p>
          <p className="mt-0.5 flex items-center gap-1.5 text-sm text-ink-soft">
            <StatusIcon state={r.status === "active" ? "done" : r.status === "declined" ? "failed" : "waiting"} className="size-4" />
            {r.status === "active" && r.acceptedBy
              ? x.t("rules.on", { name: x.name(r.acceptedBy.by), date: x.day(r.acceptedBy.on) })
              : r.status === "declined"
                ? x.t("rules.declined")
                : x.t("rules.proposed")}
          </p>
        </li>
      ))}
    </ul>
  );
}
