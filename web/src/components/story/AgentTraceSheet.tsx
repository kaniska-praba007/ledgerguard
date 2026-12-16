"use client";

import { useEffect, useMemo, useRef, useState } from "react";
import { useLocale, useTranslations } from "next-intl";
import { Check, ChevronDown, History, Play, RotateCcw, ShieldCheck, X } from "lucide-react";
import { StatusIcon } from "@/components/icons/vocab";
import {
  clientIdFromSnapshot,
  fetchAuditVerify,
  fetchClientDocuments,
  fetchDecision,
  fetchDecisionCard,
  fetchDocumentExtractionsSafe,
  fetchDocumentResultsSafe,
  type AuditVerifyOut,
  type DecisionCardOut,
  type ExtractionOut,
  StoryApiError,
} from "@/lib/api/story";
import type { DocumentOut, ResultsOut } from "@/lib/api/documents";
import { ENV } from "@/lib/env";
import { deriveAuditChainId } from "@/lib/story/ca-pack";
import { formatStoryDate } from "@/lib/story/format";
import { decisionById, useStory, useStoryStatus } from "@/lib/story/repo";
import {
  buildAgentTraceSteps,
  resolveTraceContext,
  type TraceStep,
  type TraceTarget,
} from "@/lib/story/trace";
import type { DecisionView } from "@/lib/story/types";
import { cn } from "cn";
import { AiWrittenBlock } from "./AiWrittenBlock";
import { KaavalSheet } from "./KaavalSheet";
import { StoryButton } from "./StoryButton";
import { StoryEmpty, StoryLoading, StoryStatusBanner } from "./StoryStates";

interface LoadedTraceBundle {
  key: string;
  decisions: Record<string, DecisionView | undefined>;
  cards: Record<string, DecisionCardOut | undefined>;
  document: DocumentOut | null;
  results: ResultsOut | null;
  extractions: ExtractionOut[];
  auditVerify: AuditVerifyOut | null;
}

const traceCache = new Map<string, LoadedTraceBundle>();

export function clearAgentTraceCache(): void {
  traceCache.clear();
}

const MAX_TRACE_DECISIONS = 4;

/**
 * Expandable vertical timeline showing how Kaaval processed a bill or step, with an
 * on-demand recorded-run Replay mode and strict zero-invention field mapping.
 */
export function AgentTraceSheet({
  open,
  onClose,
  target,
  modal = true,
}: {
  open: boolean;
  onClose: () => void;
  target: TraceTarget;
  modal?: boolean;
}) {
  const t = useTranslations("story.agentTrace");
  const tCommon = useTranslations("story.common");
  const tAgent = useTranslations("story.agent");
  const locale = useLocale();
  const { story, businessId, effectivePersonId, resetGeneration, mockActive } = useStory();

  const context = useMemo(() => resolveTraceContext(story, target), [story, target]);
  const targetKey = target.kind === "case" ? `case:${target.caseId}` : `feed:${target.feedId}`;
  const cacheKey = `${businessId}|${resetGeneration}|${effectivePersonId}|${story.asOf}|${targetKey}`;

  const [reloadNonce, setReloadNonce] = useState(0);
  const [loaded, setLoaded] = useState<LoadedTraceBundle | null>(null);
  const [error, setError] = useState<StoryApiError | Error | null>(null);

  const [expandedIds, setExpandedIds] = useState<Set<string>>(() => new Set(["step-received", "step-rules"]));
  const [replaying, setReplaying] = useState(false);
  const [replayCount, setReplayCount] = useState<number | null>(null);
  const replayTimerRef = useRef<number | null>(null);

  const cachedBundle = !mockActive ? (loaded?.key === cacheKey ? loaded : traceCache.get(cacheKey) ?? null) : null;

  useEffect(() => {
    if (!open || mockActive) return;
    if (traceCache.has(cacheKey) && reloadNonce === 0) return;

    let cancelled = false;

    const load = async () => {
      const decisions: Record<string, DecisionView | undefined> = {};
      const cards: Record<string, DecisionCardOut | undefined> = {};
      const ids = context.decisionIds.slice(0, MAX_TRACE_DECISIONS);

      // Fetch decisions and raw decision cards in parallel (at most 4 ids).
      await Promise.all(
        ids.map(async (id) => {
          const [viewRes, cardRes] = await Promise.allSettled([
            fetchDecision(id, effectivePersonId),
            fetchDecisionCard(id, effectivePersonId),
          ]);
          if (viewRes.status === "fulfilled") {
            decisions[id] = viewRes.value;
          } else {
            const err = viewRes.reason;
            if (err instanceof StoryApiError && err.status === 429) throw err;
            if (err instanceof TypeError) throw err;
          }
          if (cardRes.status === "fulfilled" && cardRes.value) {
            cards[id] = cardRes.value;
          } else if (cardRes.status === "rejected") {
            const err = cardRes.reason;
            if (err instanceof StoryApiError && err.status === 429) throw err;
          }
        })
      );

      // Resolve document / results / extractions when a bill is associated.
      let document: DocumentOut | null = null;
      let results: ResultsOut | null = null;
      let extractions: ExtractionOut[] = [];

      const numericClientId =
        clientIdFromSnapshot(story) ?? (Number.parseInt(ENV.demoClientId, 10) || null);

      if (context.bill && numericClientId) {
        const docs = await fetchClientDocuments(numericClientId, effectivePersonId);
        const docPrefixId = context.bill.id.startsWith("doc-")
          ? Number.parseInt(context.bill.id.slice(4), 10)
          : NaN;
        document =
          docs.find((d) => (!Number.isNaN(docPrefixId) && d.id === docPrefixId) || d.sha256 === context.bill?.sha256) ??
          null;

        if (document && document.channel !== "sample") {
          results = await fetchDocumentResultsSafe(document.id, numericClientId, effectivePersonId);
          if (!results) {
            extractions = await fetchDocumentExtractionsSafe(document.id, numericClientId, effectivePersonId);
          }
        }
      }

      // Resolve audit chain verification when a chain is known.
      let auditVerify: AuditVerifyOut | null = null;
      const chainId =
        deriveAuditChainId(story) ?? (document ? `doc:${document.id}` : null);
      if (chainId) {
        try {
          auditVerify = await fetchAuditVerify(chainId);
        } catch (err) {
          if (err instanceof StoryApiError && err.status === 429) throw err;
          // Audit verify is optional (returns 404 for unknown chains).
        }
      }

      const bundle: LoadedTraceBundle = {
        key: cacheKey,
        decisions,
        cards,
        document,
        results,
        extractions,
        auditVerify,
      };
      if (!cancelled) {
        traceCache.set(cacheKey, bundle);
        setLoaded(bundle);
        setError(null);
      }
    };

    load().catch((err: unknown) => {
      if (cancelled) return;
      setError(err instanceof Error ? err : new Error(String(err)));
    });

    return () => {
      cancelled = true;
    };
  }, [open, mockActive, cacheKey, reloadNonce, effectivePersonId, story, context]);

  // Clean up Replay interval on close or unmount.
  useEffect(() => {
    if (!open && replayTimerRef.current !== null) {
      window.clearInterval(replayTimerRef.current);
      replayTimerRef.current = null;
    }
    return () => {
      if (replayTimerRef.current !== null) {
        window.clearInterval(replayTimerRef.current);
        replayTimerRef.current = null;
      }
    };
  }, [open]);

  const mockDecisions = useMemo(() => {
    if (!mockActive) return {};
    const out: Record<string, DecisionView | undefined> = {};
    for (const id of context.decisionIds) {
      out[id] = decisionById(id);
    }
    return out;
  }, [mockActive, context.decisionIds]);

  const steps: TraceStep[] = useMemo(() => {
    if (!mockActive && !cachedBundle) return [];
    return buildAgentTraceSteps({
      story,
      context,
      decisions: mockActive ? mockDecisions : cachedBundle?.decisions ?? {},
      cards: mockActive ? {} : cachedBundle?.cards ?? {},
      document: cachedBundle?.document,
      results: cachedBundle?.results,
      extractions: cachedBundle?.extractions,
      auditVerify: cachedBundle?.auditVerify,
      mockActive,
    });
  }, [mockActive, cachedBundle, story, context, mockDecisions]);

  const loading = open && !mockActive && !cachedBundle && !error;
  const visibleSteps =
    replayCount !== null ? steps.slice(0, replayCount) : steps;

  const stopReplay = () => {
    if (replayTimerRef.current !== null) {
      window.clearInterval(replayTimerRef.current);
      replayTimerRef.current = null;
    }
    setReplaying(false);
    setReplayCount(null);
  };

  const startReplay = () => {
    if (steps.length === 0) return;
    if (replayTimerRef.current !== null) {
      window.clearInterval(replayTimerRef.current);
      replayTimerRef.current = null;
    }
    const reduced =
      typeof window !== "undefined" &&
      window.matchMedia("(prefers-reduced-motion: reduce)").matches;
    if (reduced) {
      setExpandedIds(new Set(steps.map((s) => s.id)));
      setReplayCount(steps.length);
      setReplaying(false);
      return;
    }
    setReplaying(true);
    setReplayCount(1);
    setExpandedIds(new Set([steps[0].id]));

    let current = 1;
    replayTimerRef.current = window.setInterval(() => {
      current += 1;
      if (current >= steps.length) {
        if (replayTimerRef.current !== null) {
          window.clearInterval(replayTimerRef.current);
          replayTimerRef.current = null;
        }
        setReplayCount(steps.length);
        setExpandedIds(new Set(steps.map((s) => s.id)));
        setReplaying(false);
      } else {
        setReplayCount(current);
        const nextStep = steps[current - 1];
        if (nextStep) {
          setExpandedIds((prev) => new Set([...prev, nextStep.id]));
        }
      }
    }, 650);
  };

  const toggleStep = (id: string) => {
    setExpandedIds((prev) => {
      const next = new Set(prev);
      if (next.has(id)) next.delete(id);
      else next.add(id);
      return next;
    });
  };

  const retry = () => {
    setError(null);
    traceCache.delete(cacheKey);
    setReloadNonce((n) => n + 1);
  };

  const sheetTitle = context.bill
    ? t("titleWithBill", { billNo: context.bill.invoiceNumber })
    : t("title");

  return (
    <KaavalSheet
      open={open}
      modal={modal}
      onClose={() => {
        stopReplay();
        onClose();
      }}
      title={sheetTitle}
      pose="audit"
    >
      <div className="space-y-4">
        {/* Explicit recorded-run disclosure + Replay controls */}
        <div className="flex flex-wrap items-center justify-between gap-2 rounded-xl border border-paper-edge bg-paper px-3 py-2">
          <p className="flex items-center gap-1.5 text-xs font-medium text-ink-soft">
            <History className="size-3.5 shrink-0 text-navy" aria-hidden="true" />
            <span>{t("recordedRunLabel")}</span>
          </p>
          {steps.length > 0 && (
            <div className="flex items-center gap-1.5">
              {replaying ? (
                <StoryButton
                  variant="secondary"
                  onClick={stopReplay}
                  className="min-h-8 px-2.5 text-xs"
                >
                  {t("showAll")}
                </StoryButton>
              ) : (
                <StoryButton
                  variant="secondary"
                  onClick={startReplay}
                  className="min-h-8 px-2.5 text-xs"
                >
                  {replayCount !== null ? (
                    <RotateCcw className="size-3.5" aria-hidden="true" />
                  ) : (
                    <Play className="size-3.5" aria-hidden="true" />
                  )}
                  {replayCount !== null ? t("replayAgain") : t("replay")}
                </StoryButton>
              )}
            </div>
          )}
        </div>

        {loading && <StoryLoading className="px-0 py-4" />}
        {!loading && error && (
          <StoryStatusBanner error={error} onRetry={retry} compact />
        )}

        {!loading && !error && steps.length === 0 && (
          <StoryEmpty message={t("empty")} />
        )}

        {visibleSteps.length > 0 && (
          <ol className="space-y-2.5" aria-label={t("stepsLabel")}>
            {visibleSteps.map((step, index) => {
              const expanded = expandedIds.has(step.id);
              const badgeState =
                step.statusTone === "done"
                  ? "done"
                  : step.statusTone === "failed"
                    ? "failed"
                    : step.statusTone === "escalated"
                      ? "escalated"
                      : "waiting";
              return (
                <li
                  key={step.id}
                  className="overflow-hidden rounded-xl border border-paper-edge bg-surface"
                >
                  <button
                    type="button"
                    aria-expanded={expanded}
                    onClick={() => toggleStep(step.id)}
                    className="flex min-h-11 w-full items-start gap-3 px-3.5 py-2.5 text-left outline-none hover:bg-paper/60 focus-visible:ring-2 focus-visible:ring-inset focus-visible:ring-brass"
                  >
                    <span className="relative mt-0.5 flex size-6 shrink-0 items-center justify-center rounded-full bg-paper text-xs font-semibold text-ink">
                      {index + 1}
                      <StatusIcon
                        state={badgeState}
                        className="absolute -right-1 -bottom-1 size-3.5 ring-1 ring-surface"
                      />
                    </span>
                    <span className="min-w-0 flex-1">
                      <span className="flex flex-wrap items-baseline justify-between gap-2">
                        <span className="text-sm font-semibold text-ink">
                          {t(step.titleKey, step.titleParams)}
                        </span>
                        {step.timestamp && (
                          <span className="text-[0.7rem] text-ink-soft tabular-nums">
                            {formatStoryDate(step.timestamp.slice(0, 10), locale, "day")}
                          </span>
                        )}
                      </span>
                      {step.subtitle && (
                        <span className="mt-0.5 block truncate text-xs text-ink-soft">
                          {step.subtitle}
                        </span>
                      )}
                    </span>
                    <ChevronDown
                      className={cn(
                        "mt-1 size-4 shrink-0 text-ink-soft transition-transform",
                        expanded && "rotate-180"
                      )}
                      aria-hidden="true"
                    />
                  </button>

                  {expanded && (
                    <div className="space-y-3 border-t border-paper-edge bg-paper/35 px-3.5 py-3 text-xs">
                      {step.facts.length > 0 && (
                        <dl className="space-y-1.5">
                          {step.facts.map((fact, idx) => (
                            <div
                              key={`${fact.kind}-${idx}`}
                              className="grid grid-cols-[7.5rem_1fr] gap-2 sm:grid-cols-[9rem_1fr]"
                            >
                              <dt className="text-ink-soft">{renderFactLabel(fact.kind, t)}</dt>
                              <dd
                                title={fact.meta}
                                className={cn(
                                  "min-w-0 break-words font-medium text-ink",
                                  fact.tone === "mono" && "font-mono text-[0.72rem]",
                                  fact.tone === "good" && "text-settled",
                                  fact.tone === "warn" && "text-amber",
                                  fact.tone === "bad" && "text-red-ink"
                                )}
                              >
                                {renderFactValue(fact, t, tAgent, tCommon, locale)}
                              </dd>
                            </div>
                          ))}
                        </dl>
                      )}

                      {step.extractedFields && step.extractedFields.length > 0 && (
                        <div className="space-y-1.5">
                          <p className="font-semibold text-ink-soft">
                            {t("extractedFieldsHeading")}
                          </p>
                          <div className="overflow-x-auto rounded-lg border border-paper-edge bg-surface">
                            <table className="w-full text-left text-xs">
                              <tbody className="divide-y divide-paper-edge">
                                {step.extractedFields.map((ef) => (
                                  <tr key={ef.field}>
                                    <th className="px-2.5 py-1.5 font-normal text-ink-soft">
                                      {ef.field.replaceAll("_", " ")}
                                    </th>
                                    <td className="px-2.5 py-1.5 font-medium text-ink">
                                      {ef.value}
                                    </td>
                                    <td className="px-2.5 py-1.5 text-right whitespace-nowrap tabular-nums">
                                      <span
                                        className={cn(
                                          "inline-flex items-center gap-1 rounded-full px-2 py-0.5 text-[0.68rem] font-medium",
                                          ef.uncertain
                                            ? "bg-amber-soft text-amber"
                                            : "bg-settled/10 text-settled"
                                        )}
                                      >
                                        {`${ef.confidencePct}%`}
                                        {ef.uncertain ? ` · ${t("uncertain")}` : ""}
                                      </span>
                                    </td>
                                  </tr>
                                ))}
                              </tbody>
                            </table>
                          </div>
                        </div>
                      )}

                      {step.rules && step.rules.length > 0 && (
                        <ul className="space-y-1.5">
                          {step.rules.map((r, idx) => (
                            <li
                              key={`${r.ruleId}-${idx}`}
                              className="rounded-lg border border-paper-edge bg-surface px-2.5 py-2"
                            >
                              <div className="flex flex-wrap items-center justify-between gap-1.5">
                                <span className="font-mono text-[0.72rem] font-semibold text-ink">
                                  {r.ruleId}
                                </span>
                                <span
                                  className={cn(
                                    "rounded-full px-2 py-0.5 text-[0.65rem] font-semibold",
                                    r.status === "PASS" || r.status === "CLOSED"
                                      ? "bg-settled/10 text-settled"
                                      : r.status === "FAIL"
                                        ? "bg-amber-soft text-amber"
                                        : "bg-paper text-ink-soft"
                                  )}
                                >
                                  {r.status}
                                </span>
                              </div>
                              {r.packId && (
                                <p className="mt-1 flex flex-wrap items-center gap-1.5 text-[0.7rem] text-ink-soft">
                                  <span className="font-mono">
                                    {r.packId}
                                    {r.packVersion !== undefined ? ` v${r.packVersion}` : ""}
                                  </span>
                                  {r.packStatus && (
                                    <span
                                      className={cn(
                                        "rounded-sm border px-1 text-[0.65rem]",
                                        r.packStatus === "VERIFIED"
                                          ? "border-settled/40 text-settled"
                                          : "border-dashed border-amber/60 text-amber"
                                      )}
                                    >
                                      {r.packStatus === "VERIFIED"
                                        ? t("packVerified")
                                        : tCommon("unverified")}
                                    </span>
                                  )}
                                </p>
                              )}
                              {r.message && (
                                <p className="mt-1 leading-snug text-ink-soft">{r.message}</p>
                              )}
                            </li>
                          ))}
                        </ul>
                      )}

                      {step.verifierChecks && step.verifierChecks.length > 0 && (
                        <ul className="space-y-1 rounded-lg border border-paper-edge bg-surface p-2.5">
                          {step.verifierChecks.map((check) => (
                            <li
                              key={check.key}
                              className="flex items-center justify-between gap-2 text-xs"
                            >
                              <span className="text-ink">{t(`verifier.${check.key}`)}</span>
                              <span
                                className={cn(
                                  "inline-flex items-center gap-1 font-medium",
                                  check.ok ? "text-settled" : "text-red-ink"
                                )}
                              >
                                {check.ok ? (
                                  <Check className="size-3.5" aria-hidden="true" />
                                ) : (
                                  <X className="size-3.5" aria-hidden="true" />
                                )}
                                {check.ok ? t("passed") : t("rejected")}
                              </span>
                            </li>
                          ))}
                        </ul>
                      )}

                      {step.aiWritten?.text && (
                        <div className="space-y-1.5 rounded-lg border border-paper-edge bg-surface p-2.5">
                          <p className="leading-relaxed text-ink" lang={step.aiWritten.lang}>
                            {step.aiWritten.text}
                          </p>
                          {step.aiWritten.aiWritten && (
                            <AiWrittenBlock aiWritten={step.aiWritten.aiWritten} />
                          )}
                        </div>
                      )}
                    </div>
                  )}
                </li>
              );
            })}
          </ol>
        )}
      </div>
    </KaavalSheet>
  );
}

function renderFactLabel(
  kind: TraceStep["facts"][number]["kind"],
  t: ReturnType<typeof useTranslations>
): string {
  return t(`labels.${kind}`);
}

function renderFactValue(
  fact: TraceStep["facts"][number],
  t: ReturnType<typeof useTranslations>,
  tAgent: ReturnType<typeof useTranslations>,
  tCommon: ReturnType<typeof useTranslations>,
  locale: string
): React.ReactNode {
  switch (fact.kind) {
    case "sampleDirect":
      return t("sampleLoadedDirectly");
    case "uploadedOn":
      return formatStoryDate(fact.value.slice(0, 10), locale, "day");
    case "recon2b":
      return t(`recon.${fact.value}`);
    case "exceptionType":
      return t(`exceptionKinds.${fact.value}`);
    case "agent":
      return tAgent(`agents.${fact.value}`);
    case "autonomy": {
      const code = fact.value as "L0" | "L1" | "L2" | "L3";
      return `${code} · ${t(`autonomy.${code}`)}`;
    }
    case "execution":
      if (fact.value === "code_only") return t("codeOnly");
      return (
        <span className="inline-flex flex-wrap items-center gap-1.5">
          <span className="font-mono">{fact.value}</span>
          {fact.meta?.split("|").map((tag) => (
            <span
              key={tag}
              className="rounded-full border border-paper-edge bg-surface px-1.5 py-0.5 text-[0.65rem] text-ink-soft"
            >
              {tag === "fallback_used" ? t("fallbackUsed") : tag}
            </span>
          ))}
        </span>
      );
    case "verifierSummary":
      return fact.value === "passed" ? t("passed") : t("rejected");
    case "auditChain":
      return fact.value === "ok"
        ? t("auditVerified", { events: fact.meta ?? "0" })
        : t("auditBroken");
    case "approvedBy":
      return (
        <span className="inline-flex items-center gap-1">
          <ShieldCheck className="size-3.5 shrink-0" aria-hidden="true" />
          <span>{fact.value}</span>
        </span>
      );
    case "fileHash":
    case "decisionHash":
    case "prevHash":
      return fact.value;
    default:
      return fact.value || tCommon("sample");
  }
}

/** Trigger button + hosted sheet for opening the recorded agent trace from case pages or Activity rows. */
export function AgentTraceTrigger({
  target,
  defaultOpen = false,
  className,
  dataTour,
}: {
  target: TraceTarget;
  defaultOpen?: boolean;
  className?: string;
  dataTour?: string;
}) {
  const t = useTranslations("story.agentTrace");
  const { story } = useStoryStatus();
  const [open, setOpen] = useState(defaultOpen);

  if (!story) return null;

  return (
    <>
      <button
        type="button"
        data-tour={dataTour}
        onClick={() => setOpen(true)}
        aria-haspopup="dialog"
        className={cn(
          "inline-flex min-h-8 items-center gap-1.5 text-sm font-medium text-navy underline decoration-navy/35 underline-offset-4 hover:decoration-navy focus-visible:ring-2 focus-visible:ring-brass focus-visible:outline-none",
          className
        )}
      >
        <History className="size-3.5 shrink-0" aria-hidden="true" />
        <span>{t("cta")}</span>
      </button>
      <AgentTraceSheet open={open} onClose={() => setOpen(false)} target={target} />
    </>
  );
}
