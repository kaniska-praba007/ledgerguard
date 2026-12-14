"use client";

import {
  CaAuditAndCommsPanel,
  CaControlRoomHeader,
  CaDocumentsPanel,
  CaReconciliationPanel,
  CaseLineageStrip,
  PlainAssessmentSummary,
  type CaWorkspaceView,
} from "./CaWorkspaceExtras";

import { useEffect, useMemo, useState } from "react";
import { useLocale, useTranslations } from "next-intl";
import { Download, FileText, Printer } from "lucide-react";
import { Link } from "@/i18n/navigation";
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
import { buildCaCaseLog, downloadCaPackJson, resolveCaSignOff } from "@/lib/story/ca-pack";
import {
  canSubmitCaDecision,
  classifyCaLogEntry,
  classifySourceLabel,
  initialCaDecisionOption,
} from "@/lib/story/ca-display";
import { formatStoryDate, pct, rupees } from "@/lib/story/format";
import { billById, personById, rateCases, useStory } from "@/lib/story/repo";
import type { Bill, Decided, DecisionView, Money, PersonId } from "@/lib/story/types";
import { cn } from "cn";
import { BillImage } from "./BillImage";
import { CaseNotFound } from "./CaseNotFound";
import { buildMockFigureTrace } from "./FigureTraceSheet";
import { StoryEmpty, StoryLoading, StoryStatusBanner } from "./StoryStates";

type CaWorkspaceItem =
  | {
      id: string;
      kind: "decision";
      title: string;
      amount: Money;
      status: "heldForCa" | "decided";
      flag: LiveCaFlag;
      bill: Bill | null;
      decision: { option: string; note: string; by: PersonId; on: string; time: string } | null;
      decisionId?: string;
    }
  | {
      id: string;
      kind: "rate";
      title: string;
      amount: Money;
      status: "held" | "closed";
      rateCase: LiveRateCase;
      bill: Bill | null;
      closed?: Decided;
      closedNote?: string;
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
 * C2: the CA's Exception Passport. Desktop, dense, English evidence:
 * - Tiles decision (`caFlags`, bill `sms-007`, `ca_decided`)
 * - A-045 release (`rate-hosur-004`, `case_closed`)
 * - Month sign-off (`signed_off`)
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
  const [workspaceView, setWorkspaceView] = useState<CaWorkspaceView>("exceptions");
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

  const items = useMemo<CaWorkspaceItem[]>(() => {
    const out: CaWorkspaceItem[] = [];
    for (const rawFlag of story.caFlags) {
      const flag = rawFlag as LiveCaFlag;
      const bill = findTilesBill(story.bills, flag);
      const decision = mockActive ? state.caDecisions[flag.id] ?? null : flag.decision ?? null;
      const feedMatch = bill
        ? story.feed?.find((f) => f.decisionId && f.evidenceRefs.includes(bill.id))
        : undefined;
      out.push({
        id: flag.id,
        kind: "decision",
        title: bill ? `${t("tilesBillTitle")} (${bill.invoiceNumber})` : flag.title.replace(/\s*\(P\d+\)\s*/g, " ").trim(),
        amount: flag.amount,
        status: decision ? "decided" : "heldForCa",
        flag,
        bill,
        decision,
        decisionId: feedMatch?.decisionId,
      });
    }

    for (const rawRate of rateCases(story)) {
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
      const title = bill
        ? `Invoice ${bill.invoiceNumber} · ${supplier?.name ?? bill.supplierId}`
        : `Rate case ${rateCase.id}`;
      out.push({
        id: rateCase.id,
        kind: "rate",
        title,
        amount: rateCase.printedTax,
        status: isClosed ? "closed" : "held",
        rateCase,
        bill,
        closed,
        closedNote,
        decisionId: feedMatch?.decisionId,
      });
    }
    return out;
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
  const plainSource = (raw?: string) => {
    const k = classifySourceLabel(raw);
    return k ? t(`plain.sourceKind.${k}`) : (raw ?? "");
  };
  const { month } = story;
  const after2b = story.asOf >= calendarDate(story, "gov_list");
  const monthLabel = formatStoryDate(`${month.period}-01`, locale, "month");

  const flagItems = items.filter((i): i is Extract<CaWorkspaceItem, { kind: "decision" }> => i.kind === "decision");
  const allDecided = flagItems.every((f) => f.decision !== null);

  const { realSignOff, storySignOff, activeSignOff } = resolveCaSignOff(story, state, mockActive);
  const signed = Boolean(activeSignOff);

  const openExceptionsCount = items.filter((i) => i.status === "held" || i.status === "heldForCa").length;
  const closedDecisionsCount = items.length - openExceptionsCount;
  const chaseItem = story.cases.find((c) => c.kind === "supplier_chase");
  const pendingChasesCount = chaseItem && chaseItem.kind === "supplier_chase" && chaseItem.stage !== "closed" ? 1 : 0;

  const exportJson = () => {
    downloadCaPackJson({
      story,
      trace,
      caseLog: log,
      signedOff: activeSignOff,
    });
  };

  const openRateItem = items.find((i) => i.kind === "rate" && i.status === "held");
  const openDecisionItem = items.find((i) => i.kind === "decision" && i.status === "heldForCa");

  return (
    <div className="space-y-4 text-sm">
      <p className="mb-3 hidden border border-ink px-2 py-1 font-semibold print:block">
        {tCommon("sampleData")} · {tApp("complianceBadge")}
      </p>

      {/* Header: whose month, and where it stands. */}
      <header className="flex flex-wrap items-end justify-between gap-3 pb-1">
        <div>
          <h1 className="font-display text-2xl font-semibold text-navy">
            {t("title")} · {story.business.name}
          </h1>
          <p className="text-xs text-ink-soft">
            <span className="font-mono">{story.business.gstin}</span> · {t("period", { month: monthLabel })} · {t("profile")}
          </p>
        </div>
        <div className="flex items-center gap-2">
          {story.business.sample && (
            <span className="rounded-sm border border-brass px-1.5 py-0.5 text-xs font-semibold text-brass">{tCommon("sample")}</span>
          )}
          <span
            className={cn(
              "rounded-full px-2.5 py-0.5 text-xs font-semibold",
              signed ? "bg-settled text-white" : "border border-slate-300 bg-white text-ink"
            )}
          >
            {signed ? t("statusSigned") : t("statusOpen")}
          </span>
        </div>
      </header>

      <CaControlRoomHeader
        story={story}
        activeView={workspaceView}
        onSelectView={setWorkspaceView}
        openExceptionsCount={openExceptionsCount}
        pendingChasesCount={pendingChasesCount}
        closedDecisionsCount={closedDecisionsCount}
        hasOpenRate={!!openRateItem}
        openRateAmount={openRateItem?.amount}
        hasOpenDecision={!!openDecisionItem}
        openDecisionAmount={openDecisionItem?.amount}
      />

      <p className="text-xs text-ink-soft">
        {after2b
          ? t("sum.final", { date: d(calendarDate(story, "gov_list")) })
          : t("sum.provisional", { date: d(calendarDate(story, "kaaval_check")) })}{" "}
        · {t("sum.ifFixed", { amount: rupees(month.toPayIfFixed) })} · {t("sum.source")}: {plainSource(month.source)}
      </p>

      {workspaceView === "documents" ? (
        <CaDocumentsPanel story={story} />
      ) : workspaceView === "reconciliation" ? (
        <CaReconciliationPanel story={story} />
      ) : workspaceView === "audit" ? (
        <CaAuditAndCommsPanel story={story} log={log} />
      ) : items.length === 0 ? (
        <div className="mt-4">
          <StoryEmpty message={t("empty")} />
        </div>
      ) : (
        <div className="mt-3 grid gap-4 lg:grid-cols-[17.5rem_minmax(0,1fr)_19.5rem]">
          {/* Exceptions awaiting review queue */}
          <nav aria-labelledby="flags-title" className="no-print self-start overflow-hidden rounded-xl border border-slate-200 bg-white shadow-xs">
            <h2 id="flags-title" className="border-b border-slate-200 bg-slate-50 px-3.5 py-2.5 text-sm font-semibold text-ink">
              {t("flagsTitle", { count: items.length })}
            </h2>
            <ul className="divide-y divide-slate-100">
              {items.map((item) => {
                const isSelected = item.id === selected?.id;
                const isUnverifiedRate = item.kind === "rate" && item.rateCase.rulePack.status !== "VERIFIED";
                return (
                  <li key={item.id}>
                    <button
                      type="button"
                      onClick={() => setSelectedId(item.id)}
                      aria-current={isSelected ? "true" : undefined}
                      className={cn(
                        "w-full border-l-[3px] px-3.5 py-2.5 text-left transition-colors hover:bg-slate-50",
                        isSelected ? "border-navy bg-slate-50/90" : "border-transparent"
                      )}
                    >
                      <span className="flex items-baseline justify-between gap-2">
                        <span className="text-[0.7rem] font-medium text-ink-soft uppercase">{t(`kinds.${item.kind}`)}</span>
                        <span className="figures font-semibold tabular-nums text-ink">{rupees(item.amount)}</span>
                      </span>
                      <span className="mt-0.5 block font-medium leading-snug text-ink">{item.title}</span>
                      <div className="mt-1.5 flex flex-wrap items-center gap-1.5">
                        <StatusChip status={item.status} label={t(`status.${item.status}`)} />
                        {isUnverifiedRate && (
                          <span className="inline-block rounded-sm border border-amber/40 bg-amber-soft/60 px-1.5 py-0.5 text-[0.68rem] font-medium text-amber">
                            {tCommon("unverified")}
                          </span>
                        )}
                        {item.bill && (
                          <span className="text-[0.68rem] text-ink-soft tabular-nums">
                            {`#${item.bill.invoiceNumber} · ${d(item.bill.invoiceDate)}`}
                          </span>
                        )}
                      </div>
                    </button>
                  </li>
                );
              })}
            </ul>
          </nav>

          {/* 01-03 Evidence-first review panel */}
          {selected && (
            <section aria-labelledby="evidence-title" className="min-w-0 overflow-hidden rounded-xl border border-slate-200 bg-white shadow-xs">
              <h2 id="evidence-title" className="flex flex-wrap items-baseline justify-between gap-2 border-b border-slate-200 bg-slate-50 px-4 py-2.5">
                <span className="font-semibold text-ink">{t("ev.title")}</span>
                <span className="truncate text-xs text-ink-soft">{selected.title}</span>
              </h2>
              <Evidence
                item={selected}
                trace={trace}
                mockFlag={mockPassport?.flags.find((f) => f.id === selected.id || (selected.kind === "rate" && f.kind === "rate")) ?? null}
                businessId={businessId}
                effectivePersonId={effectivePersonId}
                resetGeneration={resetGeneration}
              />
            </section>
          )}

          {/* 04 · Decisions, sign-off, log, export */}
          <aside className="space-y-4 self-start">
            {selected && (
              <section className="overflow-hidden rounded-xl border border-slate-200 bg-white shadow-xs" aria-labelledby="decision-title">
                <h2 id="decision-title" className="border-b border-slate-200 bg-slate-50 px-3.5 py-2.5 text-sm font-semibold text-ink">
                  {selected.kind === "rate" ? t("release.title") : t("decision.title")}
                </h2>
                {selected.kind === "decision" ? (
                  <DecisionPanel
                    key={selected.id}
                    item={selected}
                    acting={acting}
                    onDecide={async (option, note) => {
                      await act({ type: "ca_decided", flagId: selected.flag.id, option, note });
                    }}
                  />
                ) : (
                  <RateReleasePanel
                    key={selected.id}
                    item={selected}
                    acting={acting}
                    onClose={async (note) => {
                      await act({ type: "case_closed", caseId: selected.rateCase.id, note });
                    }}
                  />
                )}
              </section>
            )}

            <section className="overflow-hidden rounded-xl border border-slate-200 bg-white shadow-xs" aria-labelledby="signoff-title">
              <h2 id="signoff-title" className="border-b border-slate-200 bg-slate-50 px-3.5 py-2.5 text-sm font-semibold text-ink">
                {t("signoff.title")}
              </h2>
              <SignOff
                allDecided={allDecided}
                realSignOff={realSignOff}
                storySignOff={storySignOff}
                after2b={after2b}
                govDate={d(calendarDate(story, "gov_list"))}
                monthLabel={monthLabel}
                acting={acting}
                onSignOff={async (note) => {
                  await act({ type: "signed_off", period: month.period, note });
                }}
              />
            </section>

            <section className="overflow-hidden rounded-xl border border-slate-200 bg-white shadow-xs" aria-labelledby="log-title">
              <h2 id="log-title" className="border-b border-slate-200 bg-slate-50 px-3.5 py-2.5 text-sm font-semibold text-ink">
                {t("log.title")}
              </h2>
              <ol className="max-h-80 divide-y divide-ink/8 overflow-y-auto">
                {log.map((e, i) => {
                  const formatted = classifyCaLogEntry(e.text);
                  const label =
                    formatted.kind === "unknownDecided"
                      ? t(`plain.unknownDecided.${formatted.choice}`)
                      : formatted.text;
                  return (
                    <li key={`${e.at}-${i}`} className="grid grid-cols-[4.5rem_1fr] gap-2 px-3 py-1.5">
                      <span className="tabular-nums text-ink-soft">
                        {d(e.at)}
                        {e.time && <span className="block text-xs">{e.time}</span>}
                      </span>
                      <span>
                        {label}
                        {e.by && <span className="text-ink-soft"> · {personName(e.by)}</span>}
                      </span>
                    </li>
                  );
                })}
              </ol>
            </section>

            <div className="no-print flex flex-col gap-2">
              {signed && (
                <Link
                  href="/pack"
                  className="inline-flex min-h-10 items-center justify-center gap-1.5 rounded bg-navy px-3 py-1.5 font-medium text-paper hover:bg-navy/90"
                >
                  <FileText className="size-4" aria-hidden="true" />
                  {t("export.openPack", { month: monthLabel })}
                </Link>
              )}
              <button
                type="button"
                onClick={exportJson}
                className="inline-flex min-h-10 items-center justify-center gap-1.5 rounded border border-ink/30 bg-white px-3 py-1.5 hover:bg-ink/5"
              >
                <Download className="size-4" />
                {t("export.json")}
              </button>
              <button
                type="button"
                onClick={() => window.print()}
                className="inline-flex min-h-10 items-center justify-center gap-1.5 rounded border border-ink/30 bg-white px-3 py-1.5 hover:bg-ink/5"
              >
                <Printer className="size-4" />
                {t("export.print")}
              </button>
            </div>
          </aside>
        </div>
      )}

      {/* Figure trace breakdown (live /figures/trace or mock snapshot trace) */}
      <section aria-labelledby="trace-title" className="mt-6 border border-ink/15 bg-white">
        <h2 id="trace-title" className="border-b border-ink/10 px-4 py-2 font-semibold">
          {t("traceSection.title")}
        </h2>
        {!mockActive && traceLoading && <StoryLoading className="px-4 py-4" />}
        {!mockActive && !traceLoading && activeTraceError && (
          <div className="p-4">
            <StoryStatusBanner error={activeTraceError} onRetry={() => setTraceNonce((n) => n + 1)} compact />
          </div>
        )}
        {(mockActive ? buildMockFigureTrace(story) : trace) && (
          <TraceBreakdown trace={mockActive ? buildMockFigureTrace(story) : trace!} />
        )}
      </section>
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
  return { t, tCommon, tTrace, d, personName };
}

function Evidence({
  item,
  trace,
  mockFlag,
  businessId,
  effectivePersonId,
  resetGeneration,
}: {
  item: CaWorkspaceItem;
  trace: FigureTrace | null;
  mockFlag: PassportFlag | null;
  businessId: string;
  effectivePersonId: string;
  resetGeneration: number;
}) {
  const { t, tCommon, tTrace } = usePassportHelpers();
  const mockActive = isMockActive();
  const decisionId = item.decisionId;
  const decisionKey = !mockActive && decisionId ? `${businessId}|${resetGeneration}|${effectivePersonId}|${decisionId}` : "";
  const [loadedDecision, setLoadedDecision] = useState<{ key: string; data: DecisionView } | null>(null);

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
  const rows: { label: string; body: React.ReactNode }[] = [];

  if (bill) {
    rows.push({
      label: t("ev.original"),
      body: (
        <div className="grid gap-3 sm:grid-cols-[14rem_1fr]">
          <a href={bill.imageUrl} target="_blank" rel="noopener noreferrer">
            <BillImage src={bill.imageUrl} title={`Invoice ${bill.invoiceNumber}`} height={170} />
          </a>
          <div className="space-y-1 text-xs">
            <p>
              {bill.source} · {bill.badge}
            </p>
            <p>
              {t("ev.sha")}: <span className="font-mono break-all">{bill.sha256}</span>
            </p>
            <p>
              {bill.invoiceNumber} · {bill.invoiceDate} · POS {bill.placeOfSupply}
            </p>
          </div>
        </div>
      ),
    });
    rows.push({
      label: t("ev.extracted"),
      body: (
        <table className="w-full tabular-nums">
          <thead className="text-xs text-ink-soft">
            <tr className="text-left">
              <th className="font-normal">{t("ev.hsn")}</th>
              <th className="font-normal">{t("ev.desc")}</th>
              <th className="text-right font-normal">{t("ev.qty")}</th>
              <th className="text-right font-normal">{t("ev.rate")}</th>
              <th className="text-right font-normal">{t("ev.taxable")}</th>
              <th className="text-right font-normal">{t("ev.tax")}</th>
            </tr>
          </thead>
          <tbody>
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
                  <td className="font-mono">{l.hsn}</td>
                  <td>{l.description}</td>
                  <td className="text-right">
                    {l.quantity} {l.unit}
                  </td>
                  <td className="text-right">{rateText}</td>
                  <td className="text-right">{rupees(l.taxable)}</td>
                  <td className="text-right">{taxText}</td>
                </tr>
              );
            })}
          </tbody>
        </table>
      ),
    });
  }

  if (item.kind === "decision") {
    const traceLine = bill
      ? trace?.creditConfirmed.lines.find((l) => l.ref === bill.id)
      : undefined;
    const packs = trace?.creditConfirmed.packs ?? [];
    rows.push({
      label: t("ev.gov"),
      body: (
        <div className="space-y-1">
          <p>{item.flag.detail}</p>
          {traceLine && (
            <p className="text-xs text-ink-soft">
              {traceLine.reason} ({traceLine.included ? tTrace("included") : tTrace("excluded")})
            </p>
          )}
        </div>
      ),
    });
    rows.push({
      label: t("ev.rule"),
      body: (
        <div className="space-y-1.5">
          <p>
            <span className="font-medium">{item.flag.ruleRef}</span> ·{" "}
            {item.decision ? item.flag.options.find((o) => o.id === item.decision?.option)?.label : t("status.heldForCa")}
          </p>
          {packs.length > 0 ? (
            <ul className="space-y-1 text-xs text-ink-soft">
              {packs.map((pack) => (
                <li key={`${pack.id}-${pack.version}`} className="flex flex-wrap items-center gap-2">
                  <span className="font-mono text-ink">{`${pack.id} v${pack.version}`}</span>
                  <PackStatusBadge status={pack.status} unverifiedLabel={tCommon("unverified")} />
                </li>
              ))}
            </ul>
          ) : (
            <p className="flex flex-wrap items-center gap-2 text-xs text-ink-soft">
              <span>{`${t("ev.packStatus")}:`}</span>
              <PackStatusBadge status="UNVERIFIED" unverifiedLabel={tCommon("unverified")} />
            </p>
          )}
        </div>
      ),
    });
    rows.push({
      label: t("ev.arithmetic"),
      body: (
        <ul className="tabular-nums">
          <li>{t("ev.taxAtIssue", { amount: rupees(item.flag.amount) })}</li>
          {bill && (
            <li>
              {t("ev.billBreakdown", {
                taxable: rupees(bill.taxable),
                cgst: rupees(bill.cgst),
                sgst: rupees(bill.sgst),
                total: rupees(bill.total),
              })}
            </li>
          )}
          {!bill && mockFlag && mockFlag.arithmetic.map((a) => <li key={a}>{a}</li>)}
        </ul>
      ),
    });
    rows.push({
      label: t("ev.card"),
      body: (
        <PlainAssessmentSummary
          extracted={!!bill}
          matched={true}
          ruleVerified={packs.length > 0 && packs.every((p) => p.status === "VERIFIED")}
          approvalText={
            item.decision
              ? `${item.decision.by}, ${item.decision.on} ${item.decision.time}`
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
                <dt className="text-ink-soft">{t("ev.approval")}</dt>
                <dd>{item.decision ? `${item.decision.by}, ${item.decision.on} ${item.decision.time}` : t("ev.noApproval")}</dd>
              </dl>
            )
          }
        />
      ),
    });
    rows.push({
      label: t("ev.notes"),
      body: (
        <ul className="list-disc space-y-0.5 pl-4">
          <li>{item.flag.detail}</li>
          <li>
            {t("ev.sourceLine", {
              source: (() => {
                const k = classifySourceLabel(item.flag.source);
                return k ? t(`plain.sourceKind.${k}`) : item.flag.source;
              })(),
            })}
          </li>
        </ul>
      ),
    });
  } else {
    const rc = item.rateCase;
    const traceLine = bill ? trace?.creditConfirmed.lines.find((l) => l.ref === bill.id) : undefined;
    rows.push({
      label: t("ev.gov"),
      body: (
        <p>
          {traceLine
            ? traceLine.reason
            : rc.status === "closed"
              ? t("ev.rateClosedDefault")
              : t("ev.rateHeldDefault")}
        </p>
      ),
    });
    rows.push({
      label: t("ev.rateComparison"),
      body: (
        <ul className="space-y-0.5 tabular-nums">
          <li>{t("ev.chargedRate", { rate: pct(rc.printedRate), tax: rupees(rc.printedTax) })}</li>
          <li>{t("ev.ruleRate", { rate: pct(rc.ruleRate), tax: rupees(rc.ruleTax) })}</li>
        </ul>
      ),
    });
    rows.push({
      label: t("ev.rule"),
      body: (
        <div className="space-y-1">
          <p className="font-medium">{t("ev.rateRuleLine", { hsn: rc.hsn, rate: pct(rc.ruleRate) })}</p>
          <p className="flex flex-wrap items-center gap-2 text-xs text-ink-soft">
            <span className="font-mono text-ink">{`${rc.rulePack.id} v${rc.rulePack.version}`}</span>
            <PackStatusBadge status={rc.rulePack.status} unverifiedLabel={tCommon("unverified")} />
            <span>{`${t("ev.effective")}: ${rc.rulePack.effectiveFrom}`}</span>
          </p>
          <p className="text-xs text-ink-soft">{`${t("ev.citation")}: ${rc.rulePack.citation}`}</p>
        </div>
      ),
    });
    rows.push({
      label: t("ev.arithmetic"),
      body: (
        <ul className="tabular-nums">
          {bill && (
            <li>
              {t("ev.chargedOnTaxable", {
                taxable: rupees(bill.taxable),
                rate: pct(rc.printedRate),
                tax: rupees(rc.printedTax),
              })}
            </li>
          )}
          <li>{t("ev.atRateList", { rate: pct(rc.ruleRate), tax: rupees(rc.ruleTax) })}</li>
        </ul>
      ),
    });
    rows.push({
      label: t("ev.card"),
      body: (
        <PlainAssessmentSummary
          extracted={!!bill}
          matched={true}
          ruleVerified={rc.rulePack.status === "VERIFIED"}
          approvalText={
            item.closed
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
                <dt className="text-ink-soft">{t("ev.approval")}</dt>
                <dd>{item.closed ? `${item.closed.by}, ${item.closed.on} ${item.closed.time}` : t("ev.noApproval")}</dd>
              </dl>
            )
          }
        />
      ),
    });
    rows.push({
      label: t("ev.notes"),
      body: (
        <ul className="list-disc space-y-0.5 pl-4">
          {rc.caNotes.map((n, idx) => (
            <li key={idx}>{n}</li>
          ))}
        </ul>
      ),
    });
  }

  const lineageResolved = item.kind === "decision" ? !!item.decision : !!item.closed;
  const lineageRuleUnverified =
    item.kind === "rate"
      ? item.rateCase.rulePack.status !== "VERIFIED"
      : (trace?.creditConfirmed.packs ?? []).some((p) => p.status !== "VERIFIED") || (trace?.creditConfirmed.packs ?? []).length === 0;

  return (
    <div>
      <CaseLineageStrip
        hasBill={!!bill}
        isResolved={lineageResolved}
        ruleUnverified={lineageRuleUnverified}
      />
      <dl lang="en" className="divide-y divide-slate-200">
        {rows.map((r) => (
          <div key={r.label} className="grid gap-1 px-4 py-3 md:grid-cols-[8.5rem_minmax(0,1fr)]">
            <dt className="text-xs font-medium text-ink-soft">{r.label}</dt>
            <dd className="min-w-0">{r.body}</dd>
          </div>
        ))}
      </dl>
    </div>
  );
}

function PackStatusBadge({ status, unverifiedLabel }: { status: PackRef["status"] | string; unverifiedLabel: string }) {
  const verified = status === "VERIFIED";
  return (
    <span
      className={cn(
        "rounded-sm border px-1.5 py-0.5 text-[0.7rem] font-medium",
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
  item: Extract<CaWorkspaceItem, { kind: "decision" }>;
  acting: boolean;
  onDecide: (option: string, note: string) => Promise<void>;
}) {
  const { t, d, personName } = usePassportHelpers();
  const [option, setOption] = useState(initialCaDecisionOption);
  const [note, setNote] = useState("");

  if (item.decision) {
    const label = item.flag.options.find((o) => o.id === item.decision?.option)?.label ?? item.decision.option;
    return (
      <div className="space-y-1 px-3 py-2">
        <p lang="en" className="font-medium">
          {label}
        </p>
        {item.decision.note && <p className="text-ink-soft">“{item.decision.note}”</p>}
        <p className="text-xs text-settled">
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
      className="space-y-2 px-3 py-2"
      onSubmit={(e) => {
        e.preventDefault();
        if (!canSubmitCaDecision(option, acting)) return;
        void onDecide(option, note.trim());
      }}
    >
      <fieldset className="space-y-1" lang="en" disabled={acting}>
        {item.flag.options.map((o) => (
          <label key={o.id} className="flex items-start gap-2">
            <input
              type="radio"
              name={`decision-${item.flag.id}`}
              value={o.id}
              checked={option === o.id}
              onChange={() => setOption(o.id)}
              className="mt-1"
            />
            <span>{o.label}</span>
          </label>
        ))}
      </fieldset>
      <label className="block">
        <span className="text-xs text-ink-soft">{t("decision.note")}</span>
        <textarea
          value={note}
          disabled={acting}
          onChange={(e) => setNote(e.target.value)}
          rows={2}
          className="mt-0.5 w-full rounded border border-ink/25 p-1.5 disabled:opacity-50"
        />
      </label>
      <button
        type="submit"
        disabled={!canSubmitCaDecision(option, acting)}
        className="min-h-10 rounded bg-ink px-3 py-1.5 text-white hover:bg-ink/90 disabled:opacity-40"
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
  item: Extract<CaWorkspaceItem, { kind: "rate" }>;
  acting: boolean;
  onClose: (note: string) => Promise<void>;
}) {
  const { t, d, personName } = usePassportHelpers();
  const [note, setNote] = useState("");
  const [emptyError, setEmptyError] = useState(false);

  if (item.status === "closed") {
    return (
      <div className="space-y-1 px-3 py-2">
        {item.closedNote && <p lang="en" className="text-ink-soft">“{item.closedNote}”</p>}
        {item.closed && (
          <p className="text-xs text-settled">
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
      className="space-y-2 px-3 py-2"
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
        <span className="text-xs text-ink-soft">{t("release.note")}</span>
        <textarea
          value={note}
          disabled={acting}
          onChange={(e) => {
            setNote(e.target.value);
            if (emptyError && e.target.value.trim()) setEmptyError(false);
          }}
          placeholder={t("release.notePlaceholder")}
          rows={3}
          className="mt-0.5 w-full rounded border border-ink/25 p-1.5 disabled:opacity-50"
        />
      </label>
      {emptyError && (
        <p role="alert" className="text-xs text-red-ink">
          {t("release.noteRequired")}
        </p>
      )}
      <button
        type="submit"
        disabled={acting}
        className="min-h-10 rounded bg-ink px-3 py-1.5 text-white hover:bg-ink/90 disabled:opacity-40"
      >
        {t("release.submit")}
      </button>
    </form>
  );
}

function SignOff({
  allDecided,
  realSignOff,
  storySignOff,
  after2b,
  govDate,
  monthLabel,
  acting,
  onSignOff,
}: {
  allDecided: boolean;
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
      <p className="px-3 py-2 text-settled">
        {t("signoff.done", { name: personName(realSignOff.by), date: d(realSignOff.on), time: realSignOff.time })}
      </p>
    );
  }
  if (storySignOff) {
    return (
      <p className="px-3 py-2 text-settled">
        {t("signoff.done", { name: personName(storySignOff.by), date: d(storySignOff.on), time: "" })} ({t("signoff.story")})
      </p>
    );
  }
  if (!after2b) {
    return <p className="px-3 py-2 text-ink-soft">{t("signoff.before2b", { date: govDate })}</p>;
  }
  return (
    <form
      className="space-y-2 px-3 py-2"
      onSubmit={(e) => {
        e.preventDefault();
        void onSignOff(note.trim());
      }}
    >
      {!allDecided && <p className="text-red-ink">{t("signoff.needs")}</p>}
      <label className="block">
        <span className="text-xs text-ink-soft">{t("signoff.note")}</span>
        <textarea
          value={note}
          disabled={acting}
          onChange={(e) => setNote(e.target.value)}
          rows={2}
          className="mt-0.5 w-full rounded border border-ink/25 p-1.5 disabled:opacity-50"
        />
      </label>
      <button
        type="submit"
        disabled={acting || !allDecided}
        className="min-h-10 rounded bg-ink px-3 py-1.5 text-white hover:bg-ink/90 disabled:opacity-40"
      >
        {t("signoff.button", { month: monthLabel })}
      </button>
    </form>
  );
}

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
    <div className="divide-y divide-ink/10" lang="en">
      {sections.map((sec) => (
        <div key={sec.label} className="px-4 py-3">
          <div className="flex items-baseline justify-between gap-2">
            <h3 className="font-medium text-ink">{sec.label}</h3>
            <span className="figures font-semibold tabular-nums">{rupees(sec.figure.value)}</span>
          </div>
          {sec.figure.lines.length === 0 ? (
            <p className="mt-1 text-xs text-ink-soft">{t("traceSection.empty")}</p>
          ) : (
            <ul className="mt-2 divide-y divide-ink/6 rounded border border-ink/10 bg-[#fbfcfa]">
              {sec.figure.lines.map((line, idx) => {
                const taxes = nonZeroTaxParts(line);
                return (
                  <li key={`${line.ref}-${idx}`} className="flex flex-wrap items-start justify-between gap-2 px-3 py-1.5 text-xs">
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
            <div className="mt-1.5 flex flex-wrap gap-2 text-xs text-ink-soft">
              {sec.figure.packs.map((pack) => (
                <span key={`${pack.id}-${pack.version}`} className="inline-flex items-center gap-1">
                  <span className="font-mono">{`${pack.id} v${pack.version}`}</span>
                  <PackStatusBadge status={pack.status} unverifiedLabel={tCommon("unverified")} />
                </span>
              ))}
            </div>
          )}
        </div>
      ))}
    </div>
  );
}

function StatusChip({ status, label }: { status: string; label: string }) {
  const tone =
    status === "closed" || status === "decided"
      ? "border-settled/40 bg-settled/10 text-settled"
      : status === "held" || status === "heldForCa"
        ? "border-amber/40 bg-amber-soft/70 text-amber"
        : "border-slate-300 bg-slate-50 text-ink-soft";
  return <span className={cn("inline-block rounded-sm border px-1.5 py-0.5 text-[0.7rem] font-medium", tone)}>{label}</span>;
}
