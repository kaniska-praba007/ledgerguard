"use client";

import { useEffect, useMemo, useState } from "react";
import { useLocale, useTranslations } from "next-intl";
import { ChevronRight, ExternalLink, Search } from "lucide-react";
import type { PackRef } from "@/lib/api/documents";
import {
  fetchDecision,
  fetchFigureTrace,
  type FigureTrace,
  type LiveCaFlag,
  type LiveRateCase,
  StoryApiError,
  type TraceFigure,
  type TraceLine,
} from "@/lib/api/story";
import { isMockActive } from "@/lib/env";
import { buildPassport, type PassportFlag } from "@/lib/mock/story/passport";
import { calendarDate } from "@/lib/story/calendar";
import {
  allCaHeldItemsDecided,
  canSubmitCaDecision,
  classifySourceLabel,
  formatReconAmounts,
  initialCaDecisionOption,
  orderCaQueue,
  pickNextQueueItemId,
  reconBillKind,
  type CaQueueGroup,
} from "@/lib/story/ca-display";
import { buildCaCaseLog, downloadCaPackJson, resolveCaSignOff } from "@/lib/story/ca-pack";
import { formatStoryDate, pct, rupees } from "@/lib/story/format";
import { billById, personById, rateCases, stuckCase, supplierById, useStory } from "@/lib/story/repo";
import type { Bill, Decided, DecisionView, Money, PersonId } from "@/lib/story/types";
import { cn } from "cn";
import { BillImage } from "./BillImage";
import {
  CaAuditAndCommsPanel,
  CaDeskTabs,
  CaDeskTopStrip,
  CaReconciliationPanel,
  CaseLineageStrip,
  PlainAssessmentSummary,
  type CaWorkspaceView,
} from "./CaWorkspaceExtras";
import { CaseNotFound } from "./CaseNotFound";
import { buildMockFigureTrace } from "./FigureTraceSheet";
import { Sheet } from "./Sheet";
import { StoryEmpty, StoryLoading, StoryStatusBanner } from "./StoryStates";

type CaQueueItem =
  | {
      id: string;
      kind: "decision";
      group: CaQueueGroup;
      supplierName: string;
      billNo: string;
      totalAmount: Money | null;
      taxAmount: Money;
      status: "heldForCa" | "decided";
      flag: LiveCaFlag;
      bill: Bill | null;
      decision: { option: string; note: string; by: PersonId; on: string; time: string } | null;
      decisionId?: string;
    }
  | {
      id: string;
      kind: "rate";
      group: CaQueueGroup;
      supplierName: string;
      billNo: string;
      totalAmount: Money | null;
      taxAmount: Money;
      status: "held" | "closed";
      rateCase: LiveRateCase;
      bill: Bill | null;
      closed?: Decided;
      closedNote?: string;
      decisionId?: string;
    }
  | {
      id: string;
      kind: "gstin_held";
      group: "heldNotCa";
      supplierName: string;
      billNo: string;
      totalAmount: Money;
      taxAmount: Money;
      status: "heldNotCa";
      bill: Bill;
      decisionId?: string;
    };

function nonZeroTaxParts(line: TraceLine): { label: "IGST" | "CGST" | "SGST"; amount: Money }[] {
  const parts: { label: "IGST" | "CGST" | "SGST"; amount: Money }[] = [];
  if (line.igst !== "0.00" && line.igst !== "0") parts.push({ label: "IGST", amount: line.igst });
  if (line.cgst !== "0.00" && line.cgst !== "0") parts.push({ label: "CGST", amount: line.cgst });
  if (line.sgst !== "0.00" && line.sgst !== "0") parts.push({ label: "SGST", amount: line.sgst });
  return parts;
}

function isZeroAmount(val: string): boolean {
  return val === "0" || val === "0.00" || val === "0.0";
}

function findTilesBill(bills: Bill[], flag: LiveCaFlag): Bill | null {
  const direct = bills.find((b) => b.id === "sms-007");
  if (direct) return direct;
  return bills.find((b) => b.id.startsWith("sms-") && b.tax === flag.amount) ?? null;
}

/**
 * C2: the CA's Exception Passport work desk (queue -> evidence -> decision).
 * Built from snapshot, trace, and decisions (never calls `GET /passports*`).
 */
export function PassportScreen({ passportId }: { passportId?: string }) {
  const t = useTranslations("story.passport");
  const tApp = useTranslations("app");
  const tCommon = useTranslations("story.common");
  const locale = useLocale();
  const { story, state, act, acting, businessId, effectivePersonId, resetGeneration } = useStory();
  const mockActive = isMockActive();

  const [selectedId, setSelectedId] = useState<string>("");
  const [workspaceView, setWorkspaceView] = useState<CaWorkspaceView>("review");
  const [signOffOpen, setSignOffOpen] = useState(false);
  const [traceNonce, setTraceNonce] = useState(0);
  const [loadedTrace, setLoadedTrace] = useState<{ key: string; data: FigureTrace } | null>(null);
  const [traceError, setTraceError] = useState<{ key: string; err: StoryApiError | Error } | null>(null);

  const traceKey = !mockActive
    ? `${businessId}|${resetGeneration}|${effectivePersonId}|${story.month.period}|${story.asOf}|${traceNonce}`
    : "";

  useEffect(() => {
    if (mockActive || !traceKey) return;
    let cancelled = false;
    fetchFigureTrace(businessId, effectivePersonId, story.month.period, story.asOf)
      .then((data) => {
        if (!cancelled) {
          setLoadedTrace({ key: traceKey, data });
          setTraceError(null);
        }
      })
      .catch((err: unknown) => {
        if (!cancelled) {
          setTraceError({
            key: traceKey,
            err: err instanceof Error ? err : new Error("Trace request failed"),
          });
        }
      });
    return () => {
      cancelled = true;
    };
  }, [mockActive, traceKey, businessId, effectivePersonId, story.month.period, story.asOf]);

  const trace = !mockActive && loadedTrace?.key === traceKey ? loadedTrace.data : null;
  const activeTraceError = !mockActive && traceError?.key === traceKey ? traceError.err : null;
  const traceLoading = !mockActive && !trace && !activeTraceError;

  const items = useMemo<CaQueueItem[]>(() => {
    const raw: CaQueueItem[] = [];
    const chase = stuckCase(story);
    const rateList = rateCases(story);
    const primaryRateBillId = rateList[0]?.billId;

    for (const rawFlag of story.caFlags) {
      const flag = rawFlag as LiveCaFlag;
      const bill = findTilesBill(story.bills, flag);
      const decision = mockActive ? state.caDecisions[flag.id] ?? null : flag.decision ?? null;
      const feedMatch = bill
        ? story.feed?.find((f) => f.decisionId && f.evidenceRefs.includes(bill.id))
        : undefined;
      raw.push({
        id: flag.id,
        kind: "decision",
        group: decision ? "decided" : "awaitingCa",
        supplierName: bill ? supplierById(story, bill.supplierId).name : t("queue.tilesSupplierFallback"),
        billNo: bill ? bill.invoiceNumber : t("tilesBillTitle"),
        totalAmount: bill?.total ?? null,
        taxAmount: bill?.tax ?? flag.amount,
        status: decision ? "decided" : "heldForCa",
        flag,
        bill,
        decision,
        decisionId: feedMatch?.decisionId,
      });
    }

    for (const rawRate of rateList) {
      const rateCase = rawRate as LiveRateCase;
      const bill = billById(story, rateCase.billId) ?? null;
      const supplier = bill ? story.suppliers.find((s) => s.id === bill.supplierId) : undefined;
      const mockClosed = mockActive ? state.caseClosed?.[rateCase.id] : undefined;
      const isClosed = Boolean(mockClosed) || rateCase.status === "closed";
      const closed = mockClosed
        ? { by: mockClosed.by, on: mockClosed.on, time: mockClosed.time }
        : rateCase.passportClosed;
      const closedNote =
        mockClosed?.note ??
        rateCase.events?.find((e) => e.kind === "closed")?.note;
      const feedMatch =
        story.feed?.find((f) => f.decisionId && (f.caseId === rateCase.id || f.evidenceRefs.includes(rateCase.billId))) ??
        undefined;
      raw.push({
        id: rateCase.id,
        kind: "rate",
        group: isClosed ? "decided" : "awaitingCa",
        supplierName: supplier?.name ?? bill?.supplierId ?? rateCase.id,
        billNo: bill?.invoiceNumber ?? rateCase.id,
        totalAmount: bill?.total ?? null,
        taxAmount: bill?.tax ?? rateCase.printedTax,
        status: isClosed ? "closed" : "held",
        rateCase,
        bill,
        closed,
        closedNote,
        decisionId: feedMatch?.decisionId,
      });
    }

    for (const bill of story.bills) {
      const kind = reconBillKind(bill, {
        chaseBillId: chase?.billId,
        rateBillId: primaryRateBillId,
        proposals: story.proposals,
      });
      if (kind !== "gstin_held") continue;
      const feedMatch = story.feed?.find((f) => f.decisionId && f.evidenceRefs.includes(bill.id));
      raw.push({
        id: `gstin-${bill.id}`,
        kind: "gstin_held",
        group: "heldNotCa",
        supplierName: supplierById(story, bill.supplierId).name,
        billNo: bill.invoiceNumber,
        totalAmount: bill.total,
        taxAmount: bill.tax,
        status: "heldNotCa",
        bill,
        decisionId: feedMatch?.decisionId,
      });
    }

    return orderCaQueue(raw);
  }, [story, state, mockActive, t]);

  const selected = items.find((item) => item.id === selectedId) ?? items[0] ?? null;
  const mockPassport = useMemo(() => (mockActive ? buildPassport(story, state) : null), [mockActive, story, state]);

  const log = useMemo(
    () => buildCaCaseLog(story, state, mockActive),
    [story, state, mockActive]
  );

  if (passportId !== undefined && passportId !== story.passportId) return <CaseNotFound />;

  const d = (iso: string) => formatStoryDate(iso, locale, "day");
  const personName = (id?: string) => personById(story, id)?.name ?? id ?? "";
  const { month } = story;
  const after2b = story.asOf >= calendarDate(story, "gov_list");
  const monthLabel = formatStoryDate(`${month.period}-01`, locale, "month");

  const awaitingCaCount = items.filter((i) => i.group === "awaitingCa").length;
  const heldCount = items.filter((i) => i.group !== "decided").length;
  const allDecided = allCaHeldItemsDecided(items);
  const canSignOff = allDecided && after2b;

  const { realSignOff, storySignOff, activeSignOff } = resolveCaSignOff(story, state, mockActive);
  const signed = Boolean(activeSignOff);
  const signOffLine = activeSignOff
    ? t("strip.signedBy", {
        name: personName(activeSignOff.by),
        date: d(activeSignOff.on),
      })
    : null;

  const disabledReason = signed
    ? null
    : !after2b
      ? t("strip.before2bShort", { date: d(calendarDate(story, "gov_list")) })
      : !allDecided
        ? t("strip.needsCount", { count: awaitingCaCount })
        : null;

  const exportJson = () => {
    downloadCaPackJson({
      story,
      trace,
      caseLog: log,
      signedOff: activeSignOff,
    });
  };

  const groups: { key: CaQueueGroup; label: string; rows: CaQueueItem[] }[] = [
    { key: "awaitingCa", label: t("queue.awaitingCa"), rows: items.filter((i) => i.group === "awaitingCa") },
    { key: "heldNotCa", label: t("queue.heldNotCa"), rows: items.filter((i) => i.group === "heldNotCa") },
    { key: "decided", label: t("queue.decided"), rows: items.filter((i) => i.group === "decided") },
  ];

  const resolvedTrace = mockActive ? buildMockFigureTrace(story) : trace;

  return (
    <div data-tour="ca-workspace" className="space-y-3 text-sm">
      <p className="mb-3 hidden border border-ink px-2 py-1 font-semibold print:block">
        {tCommon("sampleData")} {"·"} {tApp("complianceBadge")}
      </p>

      <CaDeskTopStrip
        story={story}
        monthLabel={monthLabel}
        asOfLabel={d(story.asOf)}
        heldCount={heldCount}
        awaitingCaCount={awaitingCaCount}
        signed={signed}
        signOffLine={signOffLine}
        canSignOff={canSignOff}
        disabledReason={disabledReason}
        acting={acting}
        onOpenSignOff={() => setSignOffOpen(true)}
      />

      <CaDeskTabs
        activeView={workspaceView}
        onSelectView={setWorkspaceView}
        awaitingCaCount={awaitingCaCount}
        billsCount={story.bills.length}
      />

      {workspaceView === "reconciliation" ? (
        <CaReconciliationPanel story={story} />
      ) : workspaceView === "trace" ? (
        <section
          aria-labelledby="trace-title"
          className="overflow-hidden rounded-xl border border-slate-200 bg-white shadow-xs"
        >
          <div className="flex flex-wrap items-baseline justify-between gap-2 border-b border-slate-200 bg-slate-50 px-4 py-2.5">
            <h2 id="trace-title" className="text-sm font-semibold text-ink">
              {t("traceSection.title")}
            </h2>
            <span className="text-xs text-ink-soft">
              {after2b
                ? t("sum.final", { date: d(calendarDate(story, "gov_list")) })
                : t("sum.provisional", { date: d(calendarDate(story, "kaaval_check")) })}
            </span>
          </div>
          {!mockActive && traceLoading && <StoryLoading className="px-4 py-4" />}
          {!mockActive && !traceLoading && activeTraceError && (
            <div className="p-4">
              <StoryStatusBanner error={activeTraceError} onRetry={() => setTraceNonce((n) => n + 1)} compact />
            </div>
          )}
          {resolvedTrace && <TraceBreakdown trace={resolvedTrace} />}
        </section>
      ) : workspaceView === "audit" ? (
        <CaAuditAndCommsPanel
          story={story}
          log={log}
          onExportJson={exportJson}
          onPrint={() => window.print()}
        />
      ) : items.length === 0 ? (
        <div className="mt-4">
          <StoryEmpty message={t("empty")} />
        </div>
      ) : (
        <div className="grid gap-4 lg:grid-cols-[17.5rem_minmax(0,1fr)_19.5rem]">
          {/* Left column: queue */}
          <nav
            aria-labelledby="flags-title"
            className="no-print self-start overflow-hidden rounded-xl border border-slate-200 bg-white shadow-xs"
          >
            <h2 id="flags-title" className="border-b border-slate-200 bg-slate-50 px-3.5 py-2.5 text-sm font-semibold text-ink">
              {t("queue.queueTitle", { count: items.length })}
            </h2>
            <div className="divide-y divide-slate-200">
              {groups.map((grp) => (
                <div key={grp.key}>
                  <p className="bg-slate-50/70 px-3.5 py-1.5 text-[0.68rem] font-semibold tracking-wide text-ink-soft uppercase">
                    {grp.label}
                  </p>
                  {grp.rows.length === 0 ? (
                    <p className="px-3.5 py-2.5 text-xs text-ink-soft">{t("queue.noDecidedYet")}</p>
                  ) : (
                    <ul className="divide-y divide-slate-100">
                      {grp.rows.map((item) => {
                        const isSelected = item.id === selected?.id;
                        const statusLabel =
                          item.kind === "gstin_held"
                            ? t("recon.in2bHeldGstin")
                            : item.kind === "rate"
                              ? item.status === "closed"
                                ? t("status.closed")
                                : t("status.heldForCa")
                              : item.status === "decided"
                                ? t("status.decided")
                                : t("status.heldForCa");

                        return (
                          <li key={item.id}>
                            <button
                              type="button"
                              onClick={() => setSelectedId(item.id)}
                              aria-current={isSelected ? "true" : undefined}
                              className={cn(
                                "min-h-11 w-full border-l-[3px] px-3.5 py-2.5 text-left transition-colors outline-none hover:bg-slate-50 focus-visible:ring-2 focus-visible:ring-inset focus-visible:ring-brass",
                                isSelected ? "border-navy bg-navy/[0.04]" : "border-transparent"
                              )}
                            >
                              <div className="flex items-baseline justify-between gap-2">
                                <span className="truncate font-medium text-ink">{item.supplierName}</span>
                                <span className="figures shrink-0 text-xs font-semibold tabular-nums text-ink">
                                  {item.totalAmount ? rupees(item.totalAmount) : rupees(item.taxAmount)}
                                </span>
                              </div>
                              <div className="mt-0.5 flex items-baseline justify-between gap-2 text-xs text-ink-soft tabular-nums">
                                <span className="truncate">{item.billNo}</span>
                                {item.totalAmount && (
                                  <span className="figures shrink-0 text-[0.7rem]">
                                    {t("queue.taxAmount", { amount: rupees(item.taxAmount) })}
                                  </span>
                                )}
                              </div>
                              <div className="mt-1.5 flex flex-wrap items-center gap-1.5">
                                <StatusChip status={item.status} label={statusLabel} />
                                {item.kind === "gstin_held" && (
                                  <span className="inline-block rounded-sm border border-slate-300 bg-slate-50 px-1.5 py-0.5 text-[0.68rem] font-medium text-ink-soft">
                                    {t("queue.bookkeeperToConfirm")}
                                  </span>
                                )}
                                {item.kind === "rate" && item.status === "held" && (
                                  <span className="inline-block rounded-sm border border-slate-300 bg-slate-50 px-1.5 py-0.5 text-[0.68rem] font-medium text-ink-soft tabular-nums">
                                    {t("queue.rateMismatchChip", {
                                      printed: pct(item.rateCase.printedRate),
                                      rule: pct(item.rateCase.ruleRate),
                                    })}
                                  </span>
                                )}
                              </div>
                            </button>
                          </li>
                        );
                      })}
                    </ul>
                  )}
                </div>
              ))}
            </div>
          </nav>

          {/* Centre column: evidence */}
          {selected && (
            <section
              aria-labelledby="evidence-title"
              className="min-w-0 overflow-hidden rounded-xl border border-slate-200 bg-white shadow-xs"
            >
              <div className="flex flex-wrap items-center justify-between gap-2 border-b border-slate-200 bg-slate-50 px-4 py-2.5">
                <div className="min-w-0">
                  <h2 id="evidence-title" className="truncate text-sm font-semibold text-ink">
                    {selected.supplierName} {"·"} {selected.billNo}
                  </h2>
                  <p className="text-xs text-ink-soft">{t("ev.title")}</p>
                </div>
                <div className="flex flex-wrap items-center gap-1.5 text-xs tabular-nums">
                  {selected.totalAmount && (
                    <span className="figures rounded-full border border-slate-200 bg-white px-2.5 py-0.5 font-semibold text-ink">
                      {t("ev.totalBadge", { amount: rupees(selected.totalAmount) })}
                    </span>
                  )}
                  <span className="figures rounded-full border border-slate-200 bg-white px-2.5 py-0.5 font-semibold text-ink-soft">
                    {t("ev.taxBadge", { amount: rupees(selected.taxAmount) })}
                  </span>
                </div>
              </div>

              <Evidence
                item={selected}
                trace={trace}
                mockFlag={
                  mockPassport?.flags.find(
                    (f) => f.id === selected.id || (selected.kind === "rate" && f.kind === "rate")
                  ) ?? null
                }
                businessId={businessId}
                effectivePersonId={effectivePersonId}
                resetGeneration={resetGeneration}
              />
            </section>
          )}

          {/* Right column: decision / action */}
          {selected && (
            <aside className="self-start">
              <section
                className="overflow-hidden rounded-xl border border-slate-200 bg-white shadow-xs"
                aria-labelledby="decision-title"
              >
                <h2
                  id="decision-title"
                  className="border-b border-slate-200 bg-slate-50 px-3.5 py-2.5 text-sm font-semibold text-ink"
                >
                  {selected.kind === "rate"
                    ? t("release.title")
                    : selected.kind === "gstin_held"
                      ? t("decision.heldNotCaTitle")
                      : t("decision.title")}
                </h2>
                <RightRuleSummary item={selected} trace={trace} />
                {selected.kind === "decision" ? (
                  <DecisionPanel
                    key={selected.id}
                    item={selected}
                    acting={acting}
                    onDecide={async (option, note) => {
                      const nextId = pickNextQueueItemId(items, selected.id);
                      const ok = await act({ type: "ca_decided", flagId: selected.flag.id, option, note });
                      if (ok !== false) setSelectedId(nextId);
                    }}
                  />
                ) : selected.kind === "rate" ? (
                  <RateReleasePanel
                    key={selected.id}
                    item={selected}
                    acting={acting}
                    onClose={async (note) => {
                      const nextId = pickNextQueueItemId(items, selected.id);
                      const ok = await act({ type: "case_closed", caseId: selected.rateCase.id, note });
                      if (ok !== false) setSelectedId(nextId);
                    }}
                  />
                ) : (
                  <div className="space-y-2 px-3.5 py-3 text-xs text-ink-soft">
                    <p className="font-medium text-ink">{t("recon.in2bHeldGstin")}</p>
                    <p>{t("decision.heldNotCaBody")}</p>
                  </div>
                )}
              </section>
            </aside>
          )}
        </div>
      )}

      <Sheet
        open={signOffOpen}
        onClose={() => setSignOffOpen(false)}
        title={t("strip.signOffDialogTitle", { month: monthLabel })}
      >
        <SignOff
          allDecided={allDecided}
          awaitingCaCount={awaitingCaCount}
          realSignOff={realSignOff}
          storySignOff={storySignOff}
          after2b={after2b}
          govDate={d(calendarDate(story, "gov_list"))}
          monthLabel={monthLabel}
          acting={acting}
          onSignOff={async (note) => {
            const ok = await act({ type: "signed_off", period: month.period, note });
            if (ok !== false) setSignOffOpen(false);
          }}
        />
      </Sheet>
    </div>
  );
}

function usePassportHelpers() {
  const t = useTranslations("story.passport");
  const tCommon = useTranslations("story.common");
  const tTrace = useTranslations("story.trace");
  const locale = useLocale();
  const { story } = useStory();
  const d = (iso: string) => formatStoryDate(iso, locale, "day");
  const personName = (id?: string) => personById(story, id)?.name ?? id ?? "";
  const plainSource = (raw?: string) => {
    const k = classifySourceLabel(raw);
    return k ? t(`plain.sourceKind.${k}`) : (raw ?? "");
  };
  return { story, t, tCommon, tTrace, d, personName, plainSource };
}

function Evidence({
  item,
  trace,
  mockFlag,
  businessId,
  effectivePersonId,
  resetGeneration,
}: {
  item: CaQueueItem;
  trace: FigureTrace | null;
  mockFlag: PassportFlag | null;
  businessId: string;
  effectivePersonId: string;
  resetGeneration: number;
}) {
  const { story, t, tCommon, tTrace, d, plainSource } = usePassportHelpers();
  const mockActive = isMockActive();
  const decisionId = item.decisionId;
  const decisionKey = !mockActive && decisionId ? `${businessId}|${resetGeneration}|${effectivePersonId}|${decisionId}` : "";
  const [loadedDecision, setLoadedDecision] = useState<{ key: string; data: DecisionView } | null>(null);
  const [zoomOpen, setZoomOpen] = useState(false);

  useEffect(() => {
    if (mockActive || !decisionId || !decisionKey) return;
    let cancelled = false;
    fetchDecision(decisionId, effectivePersonId)
      .then((data) => {
        if (!cancelled) setLoadedDecision({ key: decisionKey, data });
      })
      .catch(() => {
        // Decision card stays optional if unavailable.
      });
    return () => {
      cancelled = true;
    };
  }, [mockActive, decisionId, decisionKey, effectivePersonId]);

  const decisionView = loadedDecision?.key === decisionKey ? loadedDecision.data : null;
  const bill = item.bill;
  const traceLine = bill ? trace?.creditConfirmed.lines.find((l) => l.ref === bill.id) : undefined;
  const packs = trace?.creditConfirmed.packs ?? [];
  const billRecon = bill ? formatReconAmounts(bill, rupees) : null;

  const diffBannerText =
    item.kind === "rate"
      ? t("ev.rateDiffDetail", {
          printedRate: pct(item.rateCase.printedRate),
          printedTax: rupees(item.rateCase.printedTax),
          ruleRate: pct(item.rateCase.ruleRate),
          ruleTax: rupees(item.rateCase.ruleTax),
        })
      : item.kind === "gstin_held"
        ? t("ev.gstinDiffDetail", {
            gstin: supplierById(story, item.bill.supplierId).gstin,
          })
        : t("ev.tilesDiffDetail");

  const lineageResolved =
    item.kind === "decision"
      ? !!item.decision
      : item.kind === "rate"
        ? !!item.closed
        : false;
  const lineageRuleUnverified =
    item.kind === "rate"
      ? item.rateCase.rulePack.status !== "VERIFIED"
      : item.kind === "decision"
        ? (packs.some((p) => p.status !== "VERIFIED") || packs.length === 0)
        : false;

  const billAmounts =
    bill &&
    (!isZeroAmount(bill.igst)
      ? `IGST ${rupees(bill.igst)}`
      : `CGST ${rupees(bill.cgst)} + SGST ${rupees(bill.sgst)}`);

  return (
    <div className="divide-y divide-slate-200">
      {/* Highlighted discrepancy summary */}
      <div className="px-4 py-3">
        <div
          className={cn(
            "rounded-lg border px-3 py-2.5 text-xs",
            lineageResolved
              ? "border-settled/30 bg-[#f0f9f4] text-ink"
              : "border-amber/40 bg-amber-soft/45 text-ink"
          )}
        >
          <p className="font-semibold text-ink">{t("ev.differenceHeading")}</p>
          <p className="mt-0.5 text-ink-soft">{diffBannerText}</p>
          {item.kind === "decision" && !bill && mockFlag && mockFlag.arithmetic.length > 0 && (
            <p className="mt-1 figures text-ink-soft">{mockFlag.arithmetic[0]}</p>
          )}
        </div>
      </div>

      {/* Side-by-side: original bill image (zoomable) beside extracted lines */}
      <div className="px-4 py-3">
        {bill ? (
          <div className="grid gap-4 md:grid-cols-[11rem_minmax(0,1fr)]">
            <div className="space-y-1.5">
              <button
                type="button"
                onClick={() => setZoomOpen(true)}
                aria-label={`${t("ev.original")}: ${t("ev.zoomImage")}`}
                className="group relative block w-full overflow-hidden rounded-lg border border-slate-200 text-left outline-none focus-visible:ring-2 focus-visible:ring-brass"
              >
                <BillImage src={bill.imageUrl} title={`${bill.invoiceNumber}`} height={155} scale={0.29} />
                <span className="flex items-center justify-center gap-1.5 border-t border-slate-200 bg-slate-50 px-2.5 py-1.5 text-xs font-medium text-ink group-hover:bg-slate-100">
                  <Search className="size-3.5" aria-hidden="true" />
                  <span>{t("ev.zoomImage")}</span>
                </span>
              </button>
              <p className="text-[0.7rem] text-ink-soft tabular-nums">
                {bill.invoiceNumber} {"·"} {d(bill.invoiceDate)} {"·"} {bill.placeOfSupply}
              </p>
            </div>

            <div className="min-w-0 space-y-2.5">
              <p className="text-xs font-semibold tracking-wide text-ink-soft uppercase">
                {t("ev.extracted")}
              </p>
              <div className="overflow-x-auto rounded-lg border border-slate-200">
                <table className="w-full text-xs tabular-nums">
                  <thead className="border-b border-slate-200 bg-slate-50 text-ink-soft">
                    <tr className="text-left">
                      <th className="px-2 py-1.5 font-medium">{t("ev.hsn")}</th>
                      <th className="px-2 py-1.5 font-medium">{t("ev.desc")}</th>
                      <th className="px-2 py-1.5 text-right font-medium">{t("ev.rate")}</th>
                      <th className="px-2 py-1.5 text-right font-medium">{t("ev.taxable")}</th>
                      <th className="px-2 py-1.5 text-right font-medium">{t("ev.tax")}</th>
                    </tr>
                  </thead>
                  <tbody className="divide-y divide-slate-100">
                    {bill.lines.map((l, idx) => {
                      const hasIgst = !isZeroAmount(l.igstRate) || !isZeroAmount(l.igst);
                      const rateText = hasIgst
                        ? `IGST ${pct(l.igstRate)}`
                        : `CGST ${pct(l.cgstRate)} + SGST ${pct(l.sgstRate)}`;
                      const taxText = hasIgst
                        ? rupees(l.igst)
                        : `${rupees(l.cgst)} + ${rupees(l.sgst)}`;
                      return (
                        <tr key={`${l.hsn}-${idx}`}>
                          <td className="px-2 py-2 align-top font-mono">{l.hsn}</td>
                          <td className="px-2 py-2 align-top">
                            <span className="block">{l.description}</span>
                            <span className="block text-[0.68rem] text-ink-soft">{`${l.quantity} ${l.unit}`}</span>
                          </td>
                          <td className="px-2 py-2 text-right align-top whitespace-nowrap">{rateText}</td>
                          <td className="px-2 py-2 text-right align-top whitespace-nowrap">{rupees(l.taxable)}</td>
                          <td className="px-2 py-2 text-right align-top whitespace-nowrap">{taxText}</td>
                        </tr>
                      );
                    })}
                  </tbody>
                </table>
              </div>

              {billRecon && (
                <div className="grid grid-cols-3 gap-2 rounded-lg border border-slate-200 bg-slate-50/70 px-3 py-2 text-xs tabular-nums">
                  <div>
                    <p className="text-[0.68rem] text-ink-soft">{t("ev.taxable")}</p>
                    <p className="figures font-semibold text-ink">{rupees(bill.taxable)}</p>
                  </div>
                  <div>
                    <p className="text-[0.68rem] text-ink-soft">{t("ev.tax")}</p>
                    <p className="figures font-semibold text-ink">{billAmounts}</p>
                  </div>
                  <div className="text-right">
                    <p className="text-[0.68rem] text-ink-soft">{t("ev.invoiceTotal")}</p>
                    <p className="figures font-semibold text-navy">{billRecon.totalText}</p>
                  </div>
                </div>
              )}
            </div>
          </div>
        ) : (
          <div className="space-y-2 text-xs">
            <p className="text-ink-soft">{t("ev.noBillImage")}</p>
            <p className="text-ink">{item.kind === "decision" ? item.flag.detail : ""}</p>
          </div>
        )}
      </div>

      {/* GSTR-2B record where one exists */}
      <div className="px-4 py-3 text-xs">
        <div className="flex flex-wrap items-center justify-between gap-2">
          <span className="font-semibold tracking-wide text-ink-soft uppercase">{t("ev.gstr2bStatus")}</span>
          <span className="font-medium text-ink">
            {item.kind === "gstin_held"
              ? t("recon.in2bHeldGstin")
              : traceLine
                ? `${traceLine.included ? tTrace("included") : tTrace("excluded")} · ${traceLine.reason.replace(/\s*\(p\d+-[^)]+\)/i, "")}`
                : item.kind === "rate"
                  ? item.status === "closed"
                    ? t("ev.rateClosedDefault")
                    : t("ev.rateHeldDefault")
                  : t("ev.gstr2bMatched")}
          </span>
        </div>
      </div>

      {/* Collapsed technical Details disclosure: lineage, SHA-256 hash, rule versions, decision record */}
      <div className="px-4 py-3">
        <details className="rounded-lg border border-slate-200 bg-slate-50/60">
          <summary className="cursor-pointer px-3 py-2 text-xs font-medium text-ink select-none hover:bg-slate-100/70">
            {t("ev.detailsTitle")}
          </summary>
          <div className="space-y-3 border-t border-slate-200 bg-white">
            <CaseLineageStrip
              hasBill={!!bill}
              isResolved={lineageResolved}
              ruleUnverified={lineageRuleUnverified}
            />

            <div className="space-y-2 px-4 text-xs">
              {bill && (
                <div className="space-y-1">
                  <p className="text-ink-soft">
                    {t("ev.sourceLine", { source: plainSource(bill.source) })}
                  </p>
                  <p>
                    <span className="text-ink-soft">{t("ev.sha")}{": "}</span>
                    <span className="font-mono break-all text-ink">{bill.sha256}</span>
                  </p>
                </div>
              )}

              {item.kind === "rate" ? (
                <div className="flex flex-wrap items-center gap-2 text-ink-soft">
                  <span className="font-mono text-ink">{`${item.rateCase.rulePack.id} v${item.rateCase.rulePack.version}`}</span>
                  <PackStatusBadge status={item.rateCase.rulePack.status} unverifiedLabel={tCommon("unverified")} />
                  <span>{`${t("ev.effective")}: ${item.rateCase.rulePack.effectiveFrom}`}</span>
                </div>
              ) : packs.length > 0 ? (
                <ul className="space-y-1 text-ink-soft">
                  {packs.map((pack) => (
                    <li key={`${pack.id}-${pack.version}`} className="flex flex-wrap items-center gap-2">
                      <span className="font-mono text-ink">{`${pack.id} v${pack.version}`}</span>
                      <PackStatusBadge status={pack.status} unverifiedLabel={tCommon("unverified")} />
                    </li>
                  ))}
                </ul>
              ) : null}
            </div>

            <div className="px-4 pb-3">
              <PlainAssessmentSummary
                extracted={!!bill}
                matched={item.kind !== "rate" || item.status === "closed"}
                ruleVerified={!lineageRuleUnverified}
                approvalText={
                  item.kind === "decision" && item.decision
                    ? `${item.decision.by}, ${item.decision.on} ${item.decision.time}`
                    : item.kind === "rate" && item.closed
                      ? `${item.closed.by}, ${item.closed.on} ${item.closed.time}`
                      : t("ev.noApproval")
                }
                technicalCard={
                  decisionView ? (
                    <DecisionViewRows view={decisionView} />
                  ) : (
                    <dl className="grid grid-cols-[7rem_1fr] gap-x-2 text-xs">
                      <dt className="text-ink-soft">{t("ev.agent")}</dt>
                      <dd className="font-mono">{"EXCEPTION"}</dd>
                      <dt className="text-ink-soft">{t("ev.autonomy")}</dt>
                      <dd className="font-mono">{"L1"}</dd>
                      <dt className="text-ink-soft">{t("ev.action")}</dt>
                      <dd className="font-mono">{"ROUTE_TO_ACCOUNTANT"}</dd>
                    </dl>
                  )
                }
              />
            </div>
          </div>
        </details>
      </div>

      {bill && (
        <Sheet open={zoomOpen} onClose={() => setZoomOpen(false)} title={`${bill.invoiceNumber} · ${t("ev.original")}`}>
          <div className="space-y-3">
            <BillImage src={bill.imageUrl} title={bill.invoiceNumber} height={500} scale={0.74} className="w-full rounded-lg" />
            <a
              href={bill.imageUrl}
              target="_blank"
              rel="noopener noreferrer"
              className="inline-flex items-center gap-1.5 text-xs font-medium text-navy underline-offset-2 hover:underline"
            >
              <ExternalLink className="size-3.5" aria-hidden="true" />
              <span>{t("ev.openOriginal")}</span>
            </a>
          </div>
        </Sheet>
      )}
    </div>
  );
}

/** Rule, citation, and "Not yet verified" badge shown ONCE in the right Decision panel. */
function RightRuleSummary({ item, trace }: { item: CaQueueItem; trace: FigureTrace | null }) {
  const { t, tCommon } = usePassportHelpers();
  const packs = trace?.creditConfirmed.packs ?? [];

  if (item.kind === "rate") {
    const rc = item.rateCase;
    return (
      <div className="space-y-1.5 border-b border-slate-200 bg-slate-50/60 px-3.5 py-2.5 text-xs">
        <p className="text-[0.68rem] font-semibold tracking-wide text-ink-soft uppercase">
          {t("decision.ruleBoxHeading")}
        </p>
        <p className="font-medium text-ink">
          {t("ev.rateRuleLine", { hsn: rc.hsn, rate: pct(rc.ruleRate) })}
        </p>
        <p className="text-ink-soft">{rc.rulePack.citation}</p>
        {rc.rulePack.status !== "VERIFIED" && (
          <PackStatusBadge status={rc.rulePack.status} unverifiedLabel={tCommon("unverified")} />
        )}
      </div>
    );
  }

  if (item.kind === "decision") {
    const unverified = packs.length === 0 || packs.some((p) => p.status !== "VERIFIED");
    return (
      <div className="space-y-1.5 border-b border-slate-200 bg-slate-50/60 px-3.5 py-2.5 text-xs">
        <p className="text-[0.68rem] font-semibold tracking-wide text-ink-soft uppercase">
          {t("decision.ruleBoxHeading")}
        </p>
        <p className="font-medium text-ink">{item.flag.ruleRef}</p>
        {unverified && <PackStatusBadge status="UNVERIFIED" unverifiedLabel={tCommon("unverified")} />}
      </div>
    );
  }

  return (
    <div className="space-y-1 border-b border-slate-200 bg-slate-50/60 px-3.5 py-2.5 text-xs">
      <p className="text-[0.68rem] font-semibold tracking-wide text-ink-soft uppercase">
        {t("decision.ruleBoxHeading")}
      </p>
      <p className="font-medium text-ink">{t("plain.sourceKind.gstinCheck")}</p>
    </div>
  );
}

function PackStatusBadge({ status, unverifiedLabel }: { status: PackRef["status"] | string; unverifiedLabel: string }) {
  const verified = status === "VERIFIED";
  return (
    <span
      className={cn(
        "inline-block rounded-sm border px-1.5 py-0.5 text-[0.7rem] font-medium",
        verified ? "border-settled/40 bg-settled/8 text-settled" : "border-amber/40 bg-amber-soft/70 text-amber"
      )}
    >
      {verified ? status : `${status} (${unverifiedLabel})`}
    </span>
  );
}

function DecisionViewRows({ view }: { view: DecisionView }) {
  const { t } = usePassportHelpers();
  return (
    <dl className="grid grid-cols-[7rem_1fr] gap-x-2 text-xs">
      <dt className="text-ink-soft">{t("ev.agent")}</dt>
      <dd className="font-mono">{view.agent}</dd>
      <dt className="text-ink-soft">{t("ev.autonomy")}</dt>
      <dd className="font-mono">{view.autonomyLevel}</dd>
      <dt className="text-ink-soft">{t("ev.rule")}</dt>
      <dd>{view.ruleRef}</dd>
      <dt className="text-ink-soft">{t("ev.approval")}</dt>
      <dd>
        {view.approval ? `${view.approval.by}, ${view.approval.on} ${view.approval.time}` : t("ev.noApproval")}
      </dd>
    </dl>
  );
}

function DecisionPanel({
  item,
  acting,
  onDecide,
}: {
  item: Extract<CaQueueItem, { kind: "decision" }>;
  acting: boolean;
  onDecide: (option: string, note: string) => Promise<void>;
}) {
  const { t, d, personName } = usePassportHelpers();
  const [option, setOption] = useState(initialCaDecisionOption);
  const [note, setNote] = useState("");
  const [emptyError, setEmptyError] = useState(false);

  if (item.decision) {
    const label = item.flag.options.find((o) => o.id === item.decision?.option)?.label ?? item.decision.option;
    return (
      <div className="space-y-1.5 px-3.5 py-3 text-xs">
        <p lang="en" className="text-sm font-medium text-ink">
          {label}
        </p>
        {item.decision.note && <p className="text-ink-soft">{`“${item.decision.note}”`}</p>}
        <p className="font-medium text-settled">
          {t("decision.recorded", {
            name: personName(item.decision.by),
            date: d(item.decision.on),
            time: item.decision.time,
          })}
        </p>
      </div>
    );
  }

  return (
    <form
      className="space-y-3 px-3.5 py-3"
      onSubmit={(e) => {
        e.preventDefault();
        if (!canSubmitCaDecision(option, acting, note)) {
          setEmptyError(true);
          return;
        }
        setEmptyError(false);
        void onDecide(option, note.trim());
      }}
    >
      <p className="text-[0.7rem] text-ink-soft">{t("decision.selectOptionFirst")}</p>
      <fieldset className="space-y-2 text-xs" lang="en" disabled={acting}>
        {item.flag.options.map((o) => (
          <label
            key={o.id}
            className={cn(
              "flex cursor-pointer items-start gap-2 rounded-lg border p-2 transition-colors",
              option === o.id ? "border-navy bg-navy/[0.04]" : "border-slate-200 hover:bg-slate-50"
            )}
          >
            <input
              type="radio"
              name={`decision-${item.flag.id}`}
              value={o.id}
              checked={option === o.id}
              onChange={() => {
                setOption(o.id);
                if (emptyError && note.trim()) setEmptyError(false);
              }}
              className="mt-0.5 shrink-0"
            />
            <span className="leading-snug text-ink">{o.label}</span>
          </label>
        ))}
      </fieldset>
      <label className="block">
        <span className="text-xs font-medium text-ink">{t("decision.noteRequiredLabel")}</span>
        <textarea
          value={note}
          disabled={acting}
          onChange={(e) => {
            setNote(e.target.value);
            if (emptyError && option && e.target.value.trim()) setEmptyError(false);
          }}
          placeholder={t("decision.notePlaceholder")}
          rows={3}
          className="mt-1 w-full rounded-lg border border-slate-300 bg-white p-2 text-xs focus-visible:ring-2 focus-visible:ring-brass focus-visible:outline-none disabled:opacity-50"
        />
      </label>
      {emptyError && (
        <p role="alert" className="text-xs text-red-ink">
          {t("decision.noteRequiredError")}
        </p>
      )}
      <button
        type="submit"
        disabled={!canSubmitCaDecision(option, acting, note)}
        className="min-h-10 w-full rounded-lg bg-navy px-3 py-2 text-xs font-medium text-paper transition-colors hover:bg-navy/90 focus-visible:ring-2 focus-visible:ring-brass focus-visible:outline-none disabled:cursor-not-allowed disabled:opacity-40"
      >
        {t("decision.record")}
      </button>
    </form>
  );
}

function RateReleasePanel({
  item,
  acting,
  onClose,
}: {
  item: Extract<CaQueueItem, { kind: "rate" }>;
  acting: boolean;
  onClose: (note: string) => Promise<void>;
}) {
  const { t, d, personName } = usePassportHelpers();
  const [note, setNote] = useState("");
  const [emptyError, setEmptyError] = useState(false);

  if (item.status === "closed") {
    return (
      <div className="space-y-1.5 px-3.5 py-3 text-xs">
        {item.closedNote && (
          <p lang="en" className="text-sm font-medium text-ink">
            {`“${item.closedNote}”`}
          </p>
        )}
        {item.closed && (
          <p className="font-medium text-settled">
            {t("release.closed", {
              name: personName(item.closed.by),
              date: d(item.closed.on),
              time: item.closed.time,
            })}
          </p>
        )}
      </div>
    );
  }

  return (
    <form
      className="space-y-3 px-3.5 py-3"
      onSubmit={(e) => {
        e.preventDefault();
        const trimmed = note.trim();
        if (!trimmed) {
          setEmptyError(true);
          return;
        }
        setEmptyError(false);
        void onClose(trimmed);
      }}
    >
      <label className="block">
        <span className="text-xs font-medium text-ink">{t("release.note")}</span>
        <textarea
          value={note}
          disabled={acting}
          onChange={(e) => {
            setNote(e.target.value);
            if (emptyError && e.target.value.trim()) setEmptyError(false);
          }}
          placeholder={t("release.notePlaceholder")}
          rows={3}
          className="mt-1 w-full rounded-lg border border-slate-300 bg-white p-2 text-xs focus-visible:ring-2 focus-visible:ring-brass focus-visible:outline-none disabled:opacity-50"
        />
      </label>
      {emptyError && (
        <p role="alert" className="text-xs text-red-ink">
          {t("release.noteRequired")}
        </p>
      )}
      <button
        type="submit"
        disabled={acting || note.trim().length === 0}
        className="min-h-10 w-full rounded-lg bg-navy px-3 py-2 text-xs font-medium text-paper transition-colors hover:bg-navy/90 focus-visible:ring-2 focus-visible:ring-brass focus-visible:outline-none disabled:cursor-not-allowed disabled:opacity-40"
      >
        {t("release.submit")}
      </button>
    </form>
  );
}

function SignOff({
  allDecided,
  awaitingCaCount,
  realSignOff,
  storySignOff,
  after2b,
  govDate,
  monthLabel,
  acting,
  onSignOff,
}: {
  allDecided: boolean;
  awaitingCaCount: number;
  realSignOff: Decided | null;
  storySignOff: { on: string; by: PersonId } | null;
  after2b: boolean;
  govDate: string;
  monthLabel: string;
  acting: boolean;
  onSignOff: (note: string) => Promise<void>;
}) {
  const { t, d, personName } = usePassportHelpers();
  const [note, setNote] = useState("");

  if (realSignOff) {
    return (
      <p className="py-2 text-sm text-settled">
        {t("signoff.done", { name: personName(realSignOff.by), date: d(realSignOff.on), time: realSignOff.time })}
      </p>
    );
  }
  if (storySignOff) {
    return (
      <p className="py-2 text-sm text-settled">
        {t("signoff.done", { name: personName(storySignOff.by), date: d(storySignOff.on), time: "" })} ({t("signoff.story")})
      </p>
    );
  }
  if (!after2b) {
    return <p className="py-2 text-sm text-ink-soft">{t("signoff.before2b", { date: govDate })}</p>;
  }
  return (
    <form
      className="space-y-3"
      onSubmit={(e) => {
        e.preventDefault();
        void onSignOff(note.trim());
      }}
    >
      {!allDecided && <p className="text-xs text-red-ink">{t("strip.needsCount", { count: awaitingCaCount })}</p>}
      <label className="block">
        <span className="text-xs text-ink-soft">{t("signoff.note")}</span>
        <textarea
          value={note}
          disabled={acting}
          onChange={(e) => setNote(e.target.value)}
          rows={3}
          className="mt-1 w-full rounded-lg border border-slate-300 bg-white p-2 text-sm focus-visible:ring-2 focus-visible:ring-brass focus-visible:outline-none disabled:opacity-50"
        />
      </label>
      <button
        type="submit"
        disabled={acting || !allDecided}
        className="min-h-10 w-full rounded-lg bg-navy px-4 py-2 text-sm font-medium text-paper transition-colors hover:bg-navy/90 focus-visible:ring-2 focus-visible:ring-brass focus-visible:outline-none disabled:cursor-not-allowed disabled:opacity-40"
      >
        {t("strip.signOffConfirm")} {"·"} {monthLabel}
      </button>
    </form>
  );
}

/** Figure trace breakdown collapsed by group (Output tax · Matched in GSTR-2B · Credit waiting · Cash payable). */
function TraceBreakdown({ trace }: { trace: FigureTrace }) {
  const t = useTranslations("story.passport");
  const tCommon = useTranslations("story.common");
  const tTrace = useTranslations("story.trace");
  const sections: { label: string; figure: TraceFigure }[] = [
    { label: t("sum.output"), figure: trace.taxCollected },
    { label: t("sum.itc"), figure: trace.creditConfirmed },
    { label: t("sum.carried"), figure: trace.stuck },
    { label: t("sum.cash"), figure: trace.toPay },
  ];

  return (
    <div className="divide-y divide-slate-200" lang="en">
      {sections.map((sec) => (
        <details key={sec.label} className="group px-4 py-3">
          <summary className="flex cursor-pointer list-none items-center justify-between gap-2 select-none">
            <span className="inline-flex items-center gap-2 font-medium text-ink">
              <ChevronRight
                className="size-4 text-ink-soft transition-transform group-open:rotate-90"
                aria-hidden="true"
              />
              <span>{sec.label}</span>
              <span className="rounded-full bg-slate-100 px-2 py-0.5 text-[0.68rem] font-normal text-ink-soft tabular-nums">
                {sec.figure.lines.length}
              </span>
            </span>
            <span className="figures font-semibold tabular-nums text-ink">{rupees(sec.figure.value)}</span>
          </summary>

          <div className="mt-2.5 pl-6">
            {sec.figure.lines.length === 0 ? (
              <p className="text-xs text-ink-soft">{t("traceSection.empty")}</p>
            ) : (
              <ul className="divide-y divide-slate-100 rounded-lg border border-slate-200 bg-[#fbfcfa]">
                {sec.figure.lines.map((line, idx) => {
                  const taxes = nonZeroTaxParts(line);
                  return (
                    <li
                      key={`${line.ref}-${idx}`}
                      className="flex flex-wrap items-start justify-between gap-2 px-3 py-1.5 text-xs"
                    >
                      <div className="min-w-0">
                        <span className="font-medium text-ink">{line.label}</span>{" "}
                        <span className="font-mono text-ink-soft">({line.ref})</span>{" "}
                        <span className={line.included ? "text-settled" : "text-amber"}>
                          {`· ${line.included ? tTrace("included") : tTrace("excluded")}`}
                        </span>
                        {line.reason && <p className="text-ink-soft">{line.reason}</p>}
                      </div>
                      <div className="figures shrink-0 text-right tabular-nums">
                        {taxes.map((part) => (
                          <span key={part.label} className="ml-2">
                            {part.label} {rupees(part.amount)}
                          </span>
                        ))}
                      </div>
                    </li>
                  );
                })}
              </ul>
            )}
            {sec.figure.packs.length > 0 && (
              <div className="mt-2 flex flex-wrap gap-2 text-xs text-ink-soft">
                {sec.figure.packs.map((pack) => (
                  <span key={`${pack.id}-${pack.version}`} className="inline-flex items-center gap-1">
                    <span className="font-mono">{`${pack.id} v${pack.version}`}</span>
                    <PackStatusBadge status={pack.status} unverifiedLabel={tCommon("unverified")} />
                  </span>
                ))}
              </div>
            )}
          </div>
        </details>
      ))}
      <p className="px-4 py-2.5 text-xs text-ink-soft">{t("traceSection.collapsedHint")}</p>
    </div>
  );
}

function StatusChip({ status, label }: { status: string; label: string }) {
  const tone =
    status === "closed" || status === "decided"
      ? "border-settled/40 bg-settled/10 text-settled"
      : status === "held" || status === "heldForCa" || status === "heldNotCa"
        ? "border-amber/40 bg-amber-soft/70 text-amber"
        : "border-slate-300 bg-slate-50 text-ink-soft";
  return <span className={cn("inline-block rounded-sm border px-1.5 py-0.5 text-[0.68rem] font-medium", tone)}>{label}</span>;
}
