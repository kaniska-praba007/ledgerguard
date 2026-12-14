"use client";

import { useEffect, useState } from "react";
import { useTranslations } from "next-intl";
import { ChevronRight, HelpCircle } from "lucide-react";
import { fetchFigureTrace, type FigureTrace, StoryApiError, type TraceFigure, type TraceLine } from "@/lib/api/story";
import { isMockActive } from "@/lib/env";
import { rupees } from "@/lib/story/format";
import { useStory } from "@/lib/story/repo";
import type { ChaseCase, Money, StorySnapshot } from "@/lib/story/types";
import { cn } from "cn";
import { SampleMark } from "./SampleMark";
import { Sheet } from "./Sheet";
import { StoryEmpty, StoryLoading, StoryStatusBanner } from "./StoryStates";
import { WhyContent } from "./WhyContent";

export type FigureKey = "taxCollected" | "creditConfirmed" | "stuck" | "toPay";

const traceCache = new Map<string, FigureTrace>();

export function clearFigureTraceCache(): void {
  traceCache.clear();
}

function nonZeroTaxParts(line: TraceLine): { label: "IGST" | "CGST" | "SGST"; amount: Money }[] {
  const parts: { label: "IGST" | "CGST" | "SGST"; amount: Money }[] = [];
  if (line.igst !== "0.00" && line.igst !== "0") parts.push({ label: "IGST", amount: line.igst });
  if (line.cgst !== "0.00" && line.cgst !== "0") parts.push({ label: "CGST", amount: line.cgst });
  if (line.sgst !== "0.00" && line.sgst !== "0") parts.push({ label: "SGST", amount: line.sgst });
  return parts;
}

function buildMockFigure(
  figureKey: FigureKey,
  story: StorySnapshot
): TraceFigure {
  const { month, bills, cases } = story;
  if (figureKey === "stuck") {
    const stuckSet = new Set(month.stuckCaseIds);
    const lines: TraceLine[] = cases
      .filter((c): c is ChaseCase => stuckSet.has(c.id) && c.kind === "supplier_chase")
      .map((c) => ({
        ref: c.billId,
        kind: "hold",
        label: c.billId,
        igst: c.amountAtStake,
        cgst: "0.00",
        sgst: "0.00",
        included: true,
        reason: c.stage,
      }));
    return { value: month.stuck, lines, packs: [] };
  }
  if (figureKey === "creditConfirmed") {
    const lines: TraceLine[] = bills.map((b) => ({
      ref: b.id,
      kind: "bill",
      label: b.invoiceNumber,
      igst: b.igst,
      cgst: b.cgst,
      sgst: b.sgst,
      included: true,
      reason: b.source,
    }));
    return { value: month.creditConfirmed, lines, packs: [] };
  }
  return {
    value: figureKey === "taxCollected" ? month.taxCollected : month.toPay,
    lines: [
      {
        ref: month.period,
        kind: figureKey === "taxCollected" ? "sale" : "setoff_step",
        label: month.period,
        igst: figureKey === "taxCollected" ? month.taxCollected : month.toPay,
        cgst: "0.00",
        sgst: "0.00",
        included: true,
        reason: month.source,
      },
    ],
    packs: [],
  };
}

export function buildMockFigureTrace(story: StorySnapshot): FigureTrace {
  return {
    period: story.month.period,
    asOf: story.asOf,
    basis: story.month.basis,
    taxCollected: buildMockFigure("taxCollected", story),
    creditConfirmed: buildMockFigure("creditConfirmed", story),
    stuck: buildMockFigure("stuck", story),
    toPay: buildMockFigure("toPay", story),
    toPayIfFixed: {
      value: story.month.toPayIfFixed ?? story.month.toPay,
      lines: [],
      packs: [],
    },
    creditIfFixed: {
      value: story.month.creditConfirmed,
      lines: [],
      packs: [],
    },
  };
}

export function FigureWhyButton({
  figureKey,
  title,
  chaseCaseId,
  label,
  className,
}: {
  figureKey: FigureKey;
  title: string;
  chaseCaseId?: string;
  label?: string;
  className?: string;
}) {
  const tCommon = useTranslations("story.common");
  const tTrace = useTranslations("story.trace");
  const tKhata = useTranslations("story.khata");
  const { story, businessId, effectivePersonId, resetGeneration } = useStory();
  const [open, setOpen] = useState(false);
  const [reloadNonce, setReloadNonce] = useState(0);
  const [loaded, setLoaded] = useState<{ key: string; data: FigureTrace } | null>(null);
  const [error, setError] = useState<StoryApiError | Error | null>(null);

  const mockActive = isMockActive();
  const cacheKey = `${businessId}|${resetGeneration}|${effectivePersonId}|${story.month.period}|${story.asOf}`;
  const cached = loaded?.key === cacheKey ? loaded.data : traceCache.get(cacheKey) ?? null;

  useEffect(() => {
    if (!open || mockActive) return;
    if (traceCache.has(cacheKey) && reloadNonce === 0) return;

    let cancelled = false;
    fetchFigureTrace(businessId, effectivePersonId, story.month.period, story.asOf)
      .then((data) => {
        if (cancelled) return;
        traceCache.set(cacheKey, data);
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
  }, [open, mockActive, cacheKey, businessId, effectivePersonId, story.month.period, story.asOf, reloadNonce]);

  const figure: TraceFigure | null = mockActive
    ? buildMockFigure(figureKey, story)
    : cached
      ? cached[figureKey]
      : null;

  const loading = open && !mockActive && !figure && !error;
  const retry = () => {
    setError(null);
    traceCache.delete(cacheKey);
    setReloadNonce((n) => n + 1);
  };

  return (
    <>
      <button
        type="button"
        onClick={() => setOpen(true)}
        aria-haspopup="dialog"
        className={cn(
          "inline-flex min-h-9 items-center gap-1 rounded-full px-2.5 text-sm font-medium text-bahi underline decoration-bahi/35 underline-offset-4 outline-none hover:bg-bahi/5 hover:decoration-bahi focus-visible:ring-2 focus-visible:ring-brass",
          className
        )}
      >
        {label ? (
          <>
            <span>{label}</span>
            <ChevronRight className="size-4" aria-hidden="true" />
          </>
        ) : (
          <>
            <HelpCircle className="size-3.5" aria-hidden="true" />
            <span>{tCommon("why")}</span>
          </>
        )}
      </button>

      <Sheet
        open={open}
        onClose={() => setOpen(false)}
        title={
          <span className="flex flex-wrap items-center gap-2">
            <span>{title}</span>
            {story.business.sample && <SampleMark />}
          </span>
        }
      >
        {loading && <StoryLoading className="px-0 py-2" />}
        {!loading && error && !figure && <StoryStatusBanner error={error} onRetry={retry} compact />}

        {figure && (
          <div className="space-y-4">
            <div className="flex items-baseline justify-between border-b border-paper-edge pb-2">
              <span className="text-sm text-ink-soft">{tTrace("total")}</span>
              <span className="figures text-xl font-bold tabular-nums">{rupees(figure.value)}</span>
            </div>

            {figureKey === "toPay" && (
              <div className="space-y-2 rounded-lg border border-paper-edge bg-surface p-3 text-sm">
                <div className="flex items-baseline justify-between gap-2">
                  <span className="text-ink-soft">{tKhata("taxCollected")}</span>
                  <span className="figures font-medium tabular-nums">{rupees(story.month.taxCollected)}</span>
                </div>
                <div className="flex items-baseline justify-between gap-2 text-settled">
                  <span>{tKhata("matchedIn2b")}</span>
                  <span className="figures font-medium tabular-nums">− {rupees(story.month.creditConfirmed)}</span>
                </div>
                {story.month.stuck !== "0.00" && story.month.stuck !== "0" && (
                  <div className="flex items-baseline justify-between gap-2 text-amber">
                    <span>{tKhata("missingFrom2b")}</span>
                    <span className="figures font-medium tabular-nums">{rupees(story.month.stuck)}</span>
                  </div>
                )}
                <div className="flex items-baseline justify-between gap-2 border-t border-paper-edge pt-2 font-semibold text-ink">
                  <span>{tKhata("estGstPayable")}</span>
                  <span className="figures tabular-nums">{rupees(story.month.toPay)}</span>
                </div>
                {story.month.toPayIfFixed && story.month.toPayIfFixed !== story.month.toPay && (
                  <div className="flex items-baseline justify-between gap-2 text-xs text-ink-soft">
                    <span>{tKhata("ifFixedLabel")}</span>
                    <span className="figures tabular-nums">{rupees(story.month.toPayIfFixed)}</span>
                  </div>
                )}
                <p className="border-t border-paper-edge/60 pt-2 text-xs leading-snug text-ink-soft">
                  {tKhata("matchingNotEligibility")}
                </p>
              </div>
            )}

            {figure.lines.length === 0 ? (
              <StoryEmpty message={tTrace("empty")} />
            ) : (
              <ul className="divide-y divide-ink/10 rounded-lg border border-ink/15 bg-white/70">
                {figure.lines.map((line, idx) => {
                  const taxes = nonZeroTaxParts(line);
                  return (
                    <li key={`${line.ref}-${line.kind}-${idx}`} className="px-3 py-2.5 text-sm">
                      <div className="flex items-start justify-between gap-2">
                        <div className="min-w-0">
                          <p className="font-medium text-ink" lang="en">{line.label}</p>
                          <p className="mt-0.5 flex flex-wrap items-center gap-1.5 text-xs text-ink-soft">
                            <span>{tTrace(`kinds.${line.kind}`)}</span>
                            <span>·</span>
                            <span className="font-mono" lang="en">{line.ref}</span>
                            <span>·</span>
                            <span className={cn(line.included ? "text-settled" : "text-amber")}>
                              {line.included ? tTrace("included") : tTrace("excluded")}
                            </span>
                          </p>
                        </div>
                        <div className="shrink-0 text-right tabular-nums">
                          {taxes.map((part) => (
                            <p key={part.label} className="figures text-sm font-medium text-ink">
                              <span className="mr-1 text-[0.7rem] text-ink-soft">{part.label}</span>
                              {rupees(part.amount)}
                            </p>
                          ))}
                        </div>
                      </div>
                      {line.reason && (
                        <p className="mt-1 text-xs text-ink-soft" lang="en">
                          {line.reason}
                        </p>
                      )}
                    </li>
                  );
                })}
              </ul>
            )}

            {figure.packs.length > 0 && (
              <div className="rounded-lg border border-ink/10 bg-white/50 px-3 py-2 text-xs text-ink-soft">
                <p className="font-medium text-ink">{tTrace("rulesUsed")}</p>
                <ul className="mt-1 space-y-0.5" lang="en">
                  {figure.packs.map((pack) => (
                    <li key={`${pack.id}-${pack.version}`} className="flex items-center justify-between gap-2">
                      <span>{`${pack.id} v${pack.version}`}</span>
                      {pack.status !== "VERIFIED" && (
                        <span className="rounded-sm border border-dashed border-ink/40 px-1 text-[0.65rem]">
                          {tCommon("unverified")}
                        </span>
                      )}
                    </li>
                  ))}
                </ul>
              </div>
            )}

            {figureKey === "stuck" && chaseCaseId && (
              <div className="border-t border-ink/15 pt-4">
                <WhyContent caseId={chaseCaseId} showTitle={false} />
              </div>
            )}
          </div>
        )}
      </Sheet>
    </>
  );
}
