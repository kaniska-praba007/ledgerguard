"use client";

import { useState } from "react";
import { useTranslations } from "next-intl";
import { CheckCircle2, ChevronDown, Database, Loader2, ShieldCheck, Sparkles } from "lucide-react";
import type { AskTraceStep } from "@/lib/story/types";
import { cn } from "cn";

function StepIcon({ step }: { step: AskTraceStep }) {
  if (step.status === "running") {
    return <Loader2 className="size-3.5 shrink-0 animate-spin text-navy motion-reduce:animate-none" aria-hidden="true" />;
  }
  if (step.id === "retrieve_snapshot" || step.id === "facts_retrieved") {
    return <Database className="size-3.5 shrink-0 text-settled" aria-hidden="true" />;
  }
  if (step.id === "verifier" || step.id === "scope_guard") {
    return <ShieldCheck className="size-3.5 shrink-0 text-settled" aria-hidden="true" />;
  }
  if (step.id === "draft_model") {
    return <Sparkles className="size-3.5 shrink-0 text-brass" aria-hidden="true" />;
  }
  return <CheckCircle2 className="size-3.5 shrink-0 text-settled" aria-hidden="true" />;
}

/**
 * Claude-style collapsible live reasoning and data retrieval timeline for Ask Kaaval.
 * Streams live steps while answering, then collapses cleanly once settled.
 */
export function LiveReasoningTrace({
  steps,
  streaming,
  elapsedMs,
  compact = false,
  className,
}: {
  steps: AskTraceStep[];
  streaming: boolean;
  elapsedMs?: number | null;
  compact?: boolean;
  className?: string;
}) {
  const t = useTranslations("story.assistant");
  const [userExpanded, setUserExpanded] = useState<boolean | null>(null);
  const open = userExpanded ?? streaming;

  if (steps.length === 0 && !streaming) return null;

  const doneCount = steps.filter((s) => s.status === "done").length;
  const durationSec = elapsedMs ? (elapsedMs / 1000).toFixed(1) : null;
  const headerText = streaming
    ? t("traceStreaming")
    : durationSec
      ? t("traceSummaryTimed", { count: doneCount, seconds: durationSec })
      : t("traceSummary", { count: doneCount });

  return (
    <div
      className={cn(
        "rounded-xl border border-paper-edge bg-white/80 text-ink",
        compact ? "px-2.5 py-2 text-[0.72rem]" : "px-3 py-2 text-xs",
        className
      )}
    >
      <button
        type="button"
        onClick={() => setUserExpanded(!open)}
        aria-expanded={open}
        className="flex w-full items-center justify-between gap-2 text-left font-medium text-ink-soft hover:text-ink focus-visible:ring-2 focus-visible:ring-brass focus-visible:outline-none"
      >
        <span className="flex min-w-0 items-center gap-1.5">
          {streaming ? (
            <Loader2
              className="size-3.5 shrink-0 animate-spin text-navy motion-reduce:animate-none"
              aria-hidden="true"
            />
          ) : (
            <CheckCircle2 className="size-3.5 shrink-0 text-settled" aria-hidden="true" />
          )}
          <span className="truncate">{headerText}</span>
        </span>
        <ChevronDown
          className={cn(
            "size-3.5 shrink-0 transition-transform duration-150",
            open && "rotate-180"
          )}
          aria-hidden="true"
        />
      </button>

      {open && (
        <ol className="mt-2 space-y-2 border-t border-paper-edge/70 pt-2">
          {steps.map((step) => (
            <li key={step.id} className="space-y-1">
              <div className="flex items-start gap-2">
                <span className="mt-0.5">
                  <StepIcon step={step} />
                </span>
                <div className="min-w-0 flex-1">
                  <p className="font-medium text-ink">
                    {step.id === "scope_guard" &&
                      (step.status === "running"
                        ? t("traceSteps.scopeRunning")
                        : step.passed === false
                          ? t("traceSteps.scopeRefused")
                          : t("traceSteps.scopeDone"))}
                    {step.id === "retrieve_snapshot" &&
                      t("traceSteps.snapshotDone", {
                        bills: step.bills ?? 0,
                        cases: step.cases ?? 0,
                      })}
                    {step.id === "facts_retrieved" &&
                      t("traceSteps.factsDone", { count: step.facts?.length ?? 0 })}
                    {step.id === "draft_model" &&
                      (step.status === "running"
                        ? t("traceSteps.draftRunning")
                        : t("traceSteps.draftDone", {
                            model: step.fallback ? t("traceSteps.standardWording") : (step.model ?? "template"),
                          }))}
                    {step.id === "verifier" &&
                      (step.passed === false
                        ? t("traceSteps.verifierStopped")
                        : t("traceSteps.verifierPassed", {
                            hash: step.cardHash ?? "verified",
                          }))}
                  </p>

                  {step.id === "facts_retrieved" && step.facts && step.facts.length > 0 && (
                    <div className="mt-1 flex flex-wrap gap-1">
                      {step.facts.map((fact) => (
                        <span
                          key={fact.ref}
                          title={`${fact.label}: ${fact.value}`}
                          className="inline-flex max-w-full items-center gap-1 rounded-md border border-paper-edge bg-paper px-1.5 py-0.5 text-[0.68rem] text-ink-soft"
                        >
                          <span className="font-semibold text-ink">{fact.label}:</span>
                          <span className="truncate">{fact.value}</span>
                        </span>
                      ))}
                    </div>
                  )}
                </div>
              </div>
            </li>
          ))}
        </ol>
      )}
    </div>
  );
}
