"use client";

import { useEffect, useState } from "react";
import { useTranslations } from "next-intl";
import { ChevronDown, FileText, Sparkles, Wrench } from "lucide-react";
import { useRouter } from "@/i18n/navigation";
import { StatusIcon, type StatusState } from "@/components/icons/vocab";
import { fetchDecision, StoryApiError } from "@/lib/api/story";
import { rupees } from "@/lib/story/format";
import {
  act,
  caseById,
  caseHref,
  caseRefOfProposal,
  decisionById,
  ruleById,
  useStoryStatus,
} from "@/lib/story/repo";
import type { DecisionView, FeedItem, PlanItem, Proposal, StorySnapshot } from "@/lib/story/types";
import { cn } from "cn";
import { FEED_ICONS, useAgentText } from "./agentText";
import { AiWrittenBlock } from "./AiWrittenBlock";
import { AgentTraceTrigger } from "./AgentTraceSheet";
import { KaavalConfirmSheet } from "./KaavalSheet";
import { Sheet } from "./Sheet";
import { StoryButton, StoryLink } from "./StoryButton";
import { StoryLoading, StoryStatusBanner } from "./StoryStates";

// ---------- "Why did you do this?" ----------

const decisionCache = new Map<string, DecisionView>();

export function clearDecisionCache(): void {
  decisionCache.clear();
}

const PACK_ID_PAREN = /\(((?:gst|ops)\.[a-z0-9_]+(?:\s+v\d+)?[^)]*)\)/i;
const BARE_PACK_ID = /^(?:(?:gst|ops)\.[a-z0-9_]+|rule-[a-z0-9-]+)$/i;

function splitRuleRef(ruleRef: string | undefined): { readable: string | null; packId: string | null } {
  if (!ruleRef) return { readable: null, packId: null };
  const trimmed = ruleRef.trim();
  if (BARE_PACK_ID.test(trimmed)) {
    return { readable: null, packId: trimmed };
  }
  const paren = trimmed.match(PACK_ID_PAREN);
  if (paren) {
    const cleaned = trimmed.replace(paren[0], "").replace(/\s{2,}/g, " ").trim();
    return { readable: cleaned || null, packId: paren[1] };
  }
  return { readable: trimmed, packId: null };
}

function canUndoFeedItem(story: StorySnapshot, item: FeedItem): boolean {
  if (item.actor.type === "person" || item.undone || item.level !== "L1") return false;
  if (item.kind === "rule_applied") return true;
  if (item.kind === "case_verified" && item.caseId) {
    const c = caseById(story, item.caseId);
    return c?.kind === "supplier_chase" && !("passportClosed" in c && c.passportClosed);
  }
  return false;
}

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
  const tSend = useTranslations("story.send");
  const { businessId, effectivePersonId, resetGeneration, mockActive } = useStoryStatus();
  const [open, setOpen] = useState(false);
  const [reloadNonce, setReloadNonce] = useState(0);
  const [loaded, setLoaded] = useState<{ key: string; data: DecisionView } | null>(null);
  const [error, setError] = useState<StoryApiError | Error | null>(null);

  const mockDecision = mockActive ? decisionById(decisionId) : undefined;
  const cacheKey = decisionId ? `${businessId}|${resetGeneration}|${effectivePersonId}|${decisionId}` : "";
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

  const resolvedApproval = approval ?? d?.approval;
  const { readable: readableRule, packId } = splitRuleRef(d?.ruleRef);
  const isFallbackWording = d ? (d.explanation?.aiWritten?.fallback ?? d.explanation?.fallback ?? d.model?.fallback ?? null) : null;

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
          <div className="space-y-3">
            {d.explanation?.text && (
              <div className="space-y-2 rounded-lg border border-ink/10 bg-white/70 p-3">
                <p className="text-sm leading-relaxed text-ink" lang={d.explanation.lang}>
                  {d.explanation.text}
                </p>
                {d.explanation.aiWritten ? (
                  <AiWrittenBlock aiWritten={d.explanation.aiWritten} />
                ) : (
                  isFallbackWording !== null && (
                    <p className="inline-flex items-center gap-1.5 text-xs font-medium text-ink-soft">
                      {isFallbackWording ? (
                        <FileText className="size-3.5" aria-hidden="true" />
                      ) : (
                        <Sparkles className="size-3.5 text-brass" aria-hidden="true" />
                      )}
                      <span>{isFallbackWording ? tSend("standardWording") : tSend("aiWritten")}</span>
                    </p>
                  )
                )}
              </div>
            )}

            {!d.explanation?.text && isFallbackWording !== null && (
              <p className="inline-flex items-center gap-1.5 text-xs font-medium text-ink-soft">
                {isFallbackWording ? (
                  <FileText className="size-3.5" aria-hidden="true" />
                ) : (
                  <Sparkles className="size-3.5 text-brass" aria-hidden="true" />
                )}
                <span>{isFallbackWording ? tSend("standardWording") : tSend("aiWritten")}</span>
              </p>
            )}

            <dl>
              {d.amount && row(x.t("decision.amount"), <span className="figures tabular-nums font-medium">{rupees(d.amount)}</span>)}
              {readableRule && row(x.t("decision.rule"), <span lang="en">{readableRule}</span>)}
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
                  : resolvedApproval
                    ? resolvedApproval.time
                      ? x.t("decision.okGiven", {
                          name: x.name(resolvedApproval.by),
                          date: x.day(resolvedApproval.on),
                          time: resolvedApproval.time,
                        })
                      : x.t("decision.okGivenNoTime", {
                          name: x.name(resolvedApproval.by),
                          date: x.day(resolvedApproval.on),
                        })
                    : x.t("decision.okWaiting")
              )}
            </dl>

            {d.message && (
              <div className="space-y-2 rounded-lg border border-ink/10 bg-[#ece5dd]/60 p-3">
                <p className="text-xs font-medium text-ink-soft">{x.t("decision.message")}</p>
                <div className="rounded-lg bg-[#d9fdd3] px-3 py-2 text-sm text-[#111b21]" lang={d.message.lang}>
                  <p className="whitespace-pre-wrap">{d.message.text}</p>
                  {d.message.factLine && (
                    <p className="mt-1.5 border-t border-black/10 pt-1.5 text-xs text-black/60" lang="en">
                      {d.message.factLine}
                    </p>
                  )}
                </div>
                {d.message.aiWritten && <AiWrittenBlock aiWritten={d.message.aiWritten} />}
              </div>
            )}

            {(packId || d.model) && (
              <details className="mt-2 border-t border-ink/10 pt-2 text-sm text-ink-soft">
                <summary className="cursor-pointer">{x.t("decision.details")}</summary>
                <div className="mt-1.5 space-y-1 font-mono text-xs" lang="en">
                  {packId && <p>{packId}</p>}
                  {d.model && (
                    <p>
                      {d.model.name} · {d.model.promptId}
                      {d.model.promptVersion !== undefined ? ` v${d.model.promptVersion}` : ""}
                      {d.model.runtime ? ` · ${d.model.runtime}` : ""}
                    </p>
                  )}
                </div>
              </details>
            )}
          </div>
        )}
      </Sheet>
    </>
  );
}

// ---------- Tool indicator & state helpers ----------

type ToolKey = "extraction" | "matcher" | "ruleRef" | "composer" | "calculator" | "scheduler" | "human";

function feedToolKey(f: FeedItem): ToolKey {
  switch (f.kind) {
    case "bill_read":
      return "extraction";
    case "returns_matched":
    case "case_verified":
      return "matcher";
    case "mismatch_found":
    case "rule_applied":
    case "rule_learned":
      return f.id.includes("candidate-") ? "matcher" : "ruleRef";
    case "message_drafted":
      return "composer";
    case "figures_updated":
      return "calculator";
    case "reminder":
      return "scheduler";
    case "person_acted":
      return "human";
    default:
      return "extraction";
  }
}

function feedVisualState(f: FeedItem, approval?: FeedItem["undone"]): StatusState {
  if (f.undone) return "failed";
  if (f.id.includes("canote-") || (f.kind === "mismatch_found" && f.id.includes("rate-"))) return "escalated";
  if (f.level === "L2" && !approval && f.actor.type !== "person") return "approval";
  return "done";
}

function proposalCauseKey(p: Proposal, story: StorySnapshot): string {
  switch (p.kind) {
    case "send_chase":
      // A corrected-bill request for a rate case is not a GSTR-2B gap.
      return story.cases.find((c) => c.id === p.caseId)?.kind === "rate_mismatch" ? "rateCheck" : "missing2b";
    case "ims_action":
      return "unexpectedIms";
    case "confirm_reading":
      return "verifyField";
    case "confirm_match":
      return "verifyMatch";
    case "remember_rule":
      return "learnedRule";
    case "close_case":
      return "readyToClose";
    case "upload_needed":
      return "uploadNeeded";
    default:
      return "reviewNeeded";
  }
}

// ---------- Feed ----------

export function FeedRow({ story, item, approval, compact = false }: { story: StorySnapshot; item: FeedItem; approval?: FeedItem["undone"]; compact?: boolean }) {
  const x = useAgentText(story);
  const { acting } = useStoryStatus();
  const Icon = FEED_ICONS[x.feedIcon(item)];
  const undoable = canUndoFeedItem(story, item);
  const visualState = feedVisualState(item, approval);
  const toolKey = feedToolKey(item);
  const uniqueEvidence = [...new Set(item.evidenceRefs.map((ref) => x.evidenceLabel(ref)).filter(Boolean))];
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

  const stateChipClass =
    visualState === "done"
      ? "bg-settled/10 text-settled border-settled/25"
      : visualState === "escalated"
        ? "bg-stamp/10 text-stamp border-stamp/25"
        : visualState === "approval"
          ? "bg-amber-soft text-amber border-amber/30"
          : "bg-red-ink/10 text-red-ink border-red-ink/25";

  return (
    <li className={cn("grid grid-cols-[2.5rem_1fr] gap-3 py-3", item.undone && "opacity-60")}>
      <span
        className={cn(
          "relative flex size-10 items-center justify-center rounded-full border",
          item.actor.type === "person"
            ? "border-paper-edge bg-paper text-ink"
            : visualState === "escalated"
              ? "border-stamp/30 bg-stamp/10 text-stamp"
              : "border-brass/40 bg-brass-soft/60 text-navy"
        )}
      >
        <Icon className="size-5" />
        <StatusIcon state={visualState} className="absolute -right-1 -bottom-1 size-4 ring-2 ring-surface" />
      </span>
      <div className="min-w-0">
        <div className="flex flex-wrap items-center gap-1.5">
          <span className={cn("inline-flex items-center gap-1 rounded-full border px-2 py-0.5 text-[0.68rem] font-medium", stateChipClass)}>
            <Wrench className="size-3" aria-hidden="true" />
            {x.t(`tools.${toolKey}`)}
          </span>
          {item.time && <span className="figures text-xs text-ink-soft tabular-nums">{item.time}</span>}
        </div>
        <p className={cn("mt-1 leading-snug text-ink", item.undone && "line-through")}>{x.feedLine(item)}</p>
        <div className="mt-1 flex flex-wrap items-center gap-x-3 gap-y-1 text-xs text-ink-soft">
          {badge && <span>{badge}</span>}
          {!compact && <WhyStep story={story} decisionId={item.decisionId} approval={approval} />}
          {!compact && (item.decisionId || item.caseId) && (
            <AgentTraceTrigger target={{ kind: "feed", feedId: item.id }} className="text-xs font-medium" />
          )}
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
        </div>
        {!compact && uniqueEvidence.length > 0 && (
          <details className="group mt-1.5 rounded-lg border border-paper-edge bg-paper/55 px-2.5 py-1.5 text-xs">
            <summary className="flex cursor-pointer list-none items-center gap-1 font-medium text-ink-soft hover:text-ink">
              <ChevronDown className="size-3.5 transition-transform group-open:rotate-180" aria-hidden="true" />
              <span>{x.t("inspectInputs", { count: uniqueEvidence.length })}</span>
            </summary>
            <ul className="mt-1.5 list-disc space-y-0.5 pl-4 text-ink-soft">
              {uniqueEvidence.map((ev) => (
                <li key={ev}>{ev}</li>
              ))}
            </ul>
          </details>
        )}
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
  const tCommon = useTranslations("story.common");
  const tSend = useTranslations("story.send");
  const router = useRouter();
  const { acting, canWrite, mockActive } = useStoryStatus();
  const [confirmKind, setConfirmKind] = useState<"chase" | "ims" | "rule" | null>(null);
  const skip = () => void act({ type: "proposal_skipped", proposalId: p.id });
  const round: 1 | 2 = p.params?.round === 2 || p.decisionId.endsWith("-2") ? 2 : 1;
  const chaseRef = caseRefOfProposal(p);
  const supplierName = p.params?.supplierId
    ? (story.suppliers.find((s) => s.id === p.params?.supplierId)?.name ?? "")
    : chaseRef
      ? (() => {
          const c = caseById(story, chaseRef);
          if (c && "supplierId" in c) return story.suppliers.find((s) => s.id === c.supplierId)?.name ?? "";
          if (c && "billId" in c) {
            const b = story.bills.find((xBill) => xBill.id === c.billId);
            return b ? (story.suppliers.find((s) => s.id === b.supplierId)?.name ?? "") : "";
          }
          return "";
        })()
      : "";
  const bookkeeperName = story.people.find((person) => person.role === "bookkeeper")?.name ?? "";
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
          onClick={() => setConfirmKind("chase")}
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
        <StoryButton disabled={!canWrite || acting} onClick={() => setConfirmKind("ims")}>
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
        <StoryButton disabled={!canWrite || acting} onClick={() => setConfirmKind("rule")}>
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
            {o === "for_sale" || o === "shop_floor"
              ? x.t(`use.${o}`)
              : o === "printed_wrong" || o === "read_wrong"
                ? x.t(`gstin.${o}`)
                : o}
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
  const causeKey = proposalCauseKey(p, story);
  const escalated = p.kind === "remember_rule";
  return (
    <article className="pop-in rounded-xl border border-paper-edge bg-surface px-4 py-3.5 shadow-[0_1px_2px_rgb(15_30_54/0.05)]">
      <div className="flex flex-wrap items-center justify-between gap-2">
        <span
          className={cn(
            "inline-flex items-center gap-1 rounded-full border px-2 py-0.5 text-[0.7rem] font-semibold",
            escalated
              ? "border-stamp/30 bg-stamp/10 text-stamp"
              : "border-amber/35 bg-amber-soft text-amber"
          )}
        >
          <StatusIcon state={escalated ? "escalated" : "approval"} className="size-3.5 border-0 bg-transparent p-0" />
          {x.t(`causes.${causeKey}`)}
        </span>
        <span className="text-xs text-ink-soft tabular-nums">{x.day(p.at)}</span>
      </div>
      <p className="mt-2 font-medium leading-snug text-ink">{x.proposalTitle(p)}</p>
      <p className="mt-1 flex flex-wrap items-center gap-x-3 text-sm text-ink-soft">
        <span>{whyText}</span>
        <WhyStep story={story} decisionId={p.decisionId} fallbackWhy={whyText} ask="proposed" />
      </p>
      {p.draft && (
        <p className="mt-2 line-clamp-2 rounded-lg border border-settled/25 bg-[#f0f9f4] px-3 py-2 text-sm text-ink" lang={p.draft.lang}>
          {p.draft.text}
        </p>
      )}
      <div className="mt-3 flex flex-wrap items-center gap-2">{actions}</div>
      {!canWrite && hasWriteButton && (
        <p className="mt-2 text-xs text-ink-soft">{x.t("proposal.comingSoonWrite")}</p>
      )}
      <KaavalConfirmSheet
        open={confirmKind !== null}
        onClose={() => setConfirmKind(null)}
        busy={acting}
        title={tSend("confirmTitle")}
        description={
          confirmKind === "chase"
            ? tSend("confirmWhatsapp", { supplier: supplierName })
            : confirmKind === "ims"
              ? x.t("proposal.confirmIms", { name: bookkeeperName })
              : x.t("proposal.confirmRule")
        }
        confirmLabel={confirmKind === "rule" ? x.t("proposal.remember") : tSend("confirmAction")}
        cancelLabel={tCommon("close")}
        pose={confirmKind === "rule" ? "audit" : confirmKind === "ims" ? "needs-you" : "watch"}
        onConfirm={async () => {
          if (confirmKind === "chase" && chaseRef) {
            const ok = await act({ type: "proposal_approved", proposalId: p.id });
            if (ok) {
              setConfirmKind(null);
              router.push(caseHref.send(chaseRef, round));
            }
          } else if (confirmKind === "ims" && p.caseId) {
            const ok = await act({ type: "unknown_decided", caseId: p.caseId, choice: "reject" });
            if (ok) setConfirmKind(null);
          } else if (confirmKind === "rule" && p.ruleId) {
            const ok = await act({ type: "rule_accepted", ruleId: p.ruleId });
            if (ok) setConfirmKind(null);
          }
        }}
      />
    </article>
  );
}

// ---------- Plan ----------

export function PlanList({ story, plan }: { story: StorySnapshot; plan: PlanItem[] }) {
  const x = useAgentText(story);
  const next = plan.find((p) => p.status !== "done" && p.status !== "skipped");
  return (
    <ol className="space-y-2">
      <li className="flex items-center gap-2.5 text-sm text-ink-soft">
        <StatusIcon state="done" className="size-5" />
        <span>{x.t("planAlways")}</span>
      </li>
      {plan.map((p) => {
        const iconState: StatusState =
          p.status === "done"
            ? "done"
            : p.status === "skipped"
              ? "failed"
              : p === next
                ? "approval"
                : "queued";
        return (
          <li key={p.id} className={cn("flex items-center gap-2.5 text-sm", p === next && "font-medium text-ink")}>
            <StatusIcon state={iconState} className="size-5" />
            <span className="figures w-20 shrink-0 tabular-nums text-ink-soft">{x.day(p.dueOn)}</span>
            <span className="flex-1">{x.t(`run.${p.runKind}`)}</span>
            {p.decisionIds[0] && <WhyStep story={story} decisionId={p.decisionIds[0]} ask="proposed" />}
          </li>
        );
      })}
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
                : r.status === "awaiting_ca"
                  ? x.t("rules.awaitingCa")
                  : x.t("rules.proposed")}
          </p>
        </li>
      ))}
    </ul>
  );
}
