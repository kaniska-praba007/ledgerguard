"use client";

import { useState } from "react";
import { useLocale, useTranslations } from "next-intl";
import {
  CheckCircle2,
  ClipboardList,
  Download,
  FileSearch,
  FileText,
  GitCompareArrows,
  ListChecks,
  MessageSquare,
  Printer,
  Scale,
  ShieldCheck,
} from "lucide-react";
import { Link } from "@/i18n/navigation";
import { LOCALE_NAMES } from "@/components/LanguageSwitcher";
import { StatusIcon } from "@/components/icons/vocab";
import { supplierMessage } from "@/lib/mock/story/supplier-messages";
import {
  classifyCaLogEntry,
  classifySourceLabel,
  formatReconAmounts,
  reconBillKind,
  resolveSupplierFollowUp,
  uploadKindKey,
} from "@/lib/story/ca-display";
import { formatStoryDate, pct, rupees } from "@/lib/story/format";
import {
  billById,
  isChaseClosed,
  liveMessageStatus,
  personById,
  rateCases,
  stuckCase,
  supplierById,
  unknownCases,
  useStory,
} from "@/lib/story/repo";
import type { StorySnapshot } from "@/lib/story/types";
import { cn } from "cn";
import { BillImage } from "./BillImage";
import { SampleMark } from "./SampleMark";

export type CaWorkspaceView = "review" | "reconciliation" | "trace" | "audit";

export interface CaLogEntry {
  at: string;
  time?: string;
  text: string;
  by?: string;
}

/** Slim single-row CA work desk header strip with business info, inline KPIs, /pack link, and Sign off. */
export function CaDeskTopStrip({
  story,
  monthLabel,
  asOfLabel,
  heldCount,
  awaitingCaCount,
  signed,
  signOffLine,
  canSignOff,
  disabledReason,
  acting,
  onOpenSignOff,
}: {
  story: StorySnapshot;
  monthLabel: string;
  asOfLabel: string;
  heldCount: number;
  awaitingCaCount: number;
  signed: boolean;
  signOffLine: string | null;
  canSignOff: boolean;
  disabledReason: string | null;
  acting: boolean;
  onOpenSignOff: () => void;
}) {
  const t = useTranslations("story.passport");
  const tCommon = useTranslations("story.common");

  return (
    <section
      aria-label={t("kpi.financialTitle")}
      className="rounded-xl border border-slate-200 bg-white px-4 py-2.5 shadow-xs"
    >
      <div className="flex flex-col gap-2.5 xl:flex-row xl:items-center xl:justify-between xl:gap-3">
        {/* Identity & period */}
        <div className="min-w-0 xl:shrink-0">
          <div className="flex flex-wrap items-center gap-1.5 xl:flex-nowrap">
            <h1 className="font-display text-base font-semibold leading-tight text-navy sm:text-lg">
              {story.business.name}
            </h1>
            {story.business.sample && (
              <span className="shrink-0 rounded-sm border border-brass px-1.5 py-0.5 text-[0.65rem] font-semibold text-brass">
                {tCommon("sample")}
              </span>
            )}
          </div>
          <p className="mt-0.5 text-xs text-ink-soft tabular-nums">
            <span className="font-mono">{story.business.gstin}</span>
            {" · "}
            {monthLabel}
            {" · "}
            {t("strip.asOf", { date: asOfLabel })}
          </p>
        </div>

        {/* Inline financial & queue counters (zero browser math) */}
        <div className="flex flex-wrap items-center gap-x-3 gap-y-1 border-y border-slate-100 py-1.5 text-xs xl:flex-nowrap xl:border-y-0 xl:py-0">
          <div className="whitespace-nowrap">
            <span className="text-ink-soft">{t("strip.payable")}: </span>
            <span className="figures font-semibold text-ink">{rupees(story.month.toPay)}</span>
          </div>
          <div className="whitespace-nowrap">
            <span className="text-ink-soft">{t("strip.matched2b")}: </span>
            <span className="figures font-semibold text-settled">{rupees(story.month.creditConfirmed)}</span>
          </div>
          <div className="whitespace-nowrap">
            <span className="text-ink-soft">{t("strip.creditWaiting")}: </span>
            <span className="figures font-semibold text-amber">{rupees(story.month.stuck)}</span>
          </div>
          <div className="whitespace-nowrap">
            <span className="text-ink-soft">{t("strip.held")}: </span>
            <span className="figures font-semibold text-ink">{heldCount}</span>
          </div>
          <span
            className={cn(
              "inline-flex shrink-0 items-center whitespace-nowrap rounded-full border px-2.5 py-0.5 text-xs font-semibold tabular-nums",
              awaitingCaCount > 0
                ? "border-amber/40 bg-amber-soft/70 text-amber"
                : "border-settled/35 bg-settled/10 text-settled"
            )}
          >
            {t("strip.awaitingYou", { count: awaitingCaCount })}
          </span>
        </div>

        {/* CA pack link + Sign-off status & action */}
        <div className="no-print flex flex-wrap items-center gap-2 xl:shrink-0">
          <Link
            href="/pack"
            className="inline-flex min-h-9 items-center gap-1.5 rounded-lg border border-slate-300 bg-white px-3 text-xs font-medium text-ink transition-colors hover:bg-slate-50 focus-visible:ring-2 focus-visible:ring-brass focus-visible:outline-none"
          >
            <FileText className="size-3.5 text-navy" aria-hidden="true" />
            <span>{t("strip.caPackLink")}</span>
          </Link>

          {signed ? (
            <span className="inline-flex min-h-9 items-center gap-1.5 rounded-lg border border-settled/35 bg-settled/10 px-3 text-xs font-semibold text-settled">
              <CheckCircle2 className="size-3.5 shrink-0" aria-hidden="true" />
              <span>{signOffLine ?? t("statusSigned")}</span>
            </span>
          ) : (
            <div className="flex flex-col items-start gap-0.5 xl:items-end">
              <button
                type="button"
                disabled={acting || !canSignOff}
                onClick={onOpenSignOff}
                title={disabledReason ?? undefined}
                className="inline-flex min-h-9 items-center rounded-lg bg-navy px-3 text-xs font-medium text-paper transition-colors hover:bg-navy/90 focus-visible:ring-2 focus-visible:ring-brass focus-visible:outline-none disabled:cursor-not-allowed disabled:opacity-45"
              >
                {t("strip.signOff", { month: monthLabel })}
              </button>
              {disabledReason && (
                <span className="text-[0.68rem] leading-tight text-amber">{disabledReason}</span>
              )}
            </div>
          )}
        </div>
      </div>
    </section>
  );
}

/** Tabs placed directly above the desk workspace: Review (default) · Reconciliation · Figure trace · Audit. */
export function CaDeskTabs({
  activeView,
  onSelectView,
  awaitingCaCount,
  billsCount,
}: {
  activeView: CaWorkspaceView;
  onSelectView: (v: CaWorkspaceView) => void;
  awaitingCaCount: number;
  billsCount: number;
}) {
  const t = useTranslations("story.passport");
  const tabs: { id: CaWorkspaceView; label: string; Icon: typeof Scale; count?: number }[] = [
    { id: "review", label: t("tabs.review"), Icon: Scale, count: awaitingCaCount },
    { id: "reconciliation", label: t("tabs.reconciliation"), Icon: GitCompareArrows, count: billsCount },
    { id: "trace", label: t("tabs.trace"), Icon: ListChecks },
    { id: "audit", label: t("tabs.audit"), Icon: ClipboardList },
  ];

  return (
    <nav
      aria-label={t("tabs.navLabel")}
      role="tablist"
      className="no-print flex flex-wrap items-center gap-1.5 rounded-xl border border-slate-200 bg-white px-2.5 py-2"
    >
      {tabs.map(({ id, label, Icon, count }) => {
        const active = activeView === id;
        return (
          <button
            key={id}
            type="button"
            role="tab"
            aria-selected={active}
            onClick={() => onSelectView(id)}
            className={cn(
              "inline-flex min-h-9 items-center gap-1.5 rounded-lg px-3 text-sm font-medium transition-colors focus-visible:ring-2 focus-visible:ring-brass focus-visible:outline-none",
              active ? "bg-navy text-paper" : "text-ink-soft hover:bg-slate-100 hover:text-ink"
            )}
          >
            <Icon className="size-4 shrink-0" aria-hidden="true" />
            <span>{label}</span>
            {typeof count === "number" && (
              <span
                className={cn(
                  "rounded-full px-1.5 py-0.5 text-[0.68rem] font-semibold tabular-nums",
                  active ? "bg-brass text-navy" : "bg-slate-100 text-ink-soft"
                )}
              >
                {count}
              </span>
            )}
          </button>
        );
      })}
    </nav>
  );
}

/** Visual Document & Exception Lineage Strip for the CA Evidence panel. */
export function CaseLineageStrip({
  hasBill,
  isResolved,
  ruleUnverified,
}: {
  hasBill: boolean;
  isResolved: boolean;
  ruleUnverified: boolean;
}) {
  const t = useTranslations("story.passport");
  const steps = [
    { label: t("lineage.original"), state: hasBill ? ("done" as const) : ("queued" as const) },
    { label: t("lineage.extracted"), state: hasBill ? ("done" as const) : ("queued" as const) },
    { label: t("lineage.gstnCheck"), state: "done" as const },
    { label: t("lineage.kaavalAssessment"), state: ruleUnverified ? ("approval" as const) : ("escalated" as const) },
    { label: t("lineage.caDetermination"), state: isResolved ? ("done" as const) : ("escalated" as const) },
  ];
  return (
    <div className="border-b border-slate-200 bg-slate-50/80 px-4 py-2.5">
      <p className="text-[0.68rem] font-semibold tracking-wide text-ink-soft uppercase">
        {t("lineage.heading")}
      </p>
      <ol className="mt-1.5 flex flex-wrap items-center gap-1.5 text-xs">
        {steps.map((step, i) => (
          <li key={step.label} className="inline-flex items-center gap-1.5">
            <span className="inline-flex items-center gap-1 rounded-full border border-slate-200 bg-white px-2 py-0.5 font-medium text-ink">
              <StatusIcon state={step.state} className="size-3.5" />
              <span>{step.label}</span>
            </span>
            {i < steps.length - 1 && <span className="text-ink-soft" aria-hidden="true">{"→"}</span>}
          </li>
        ))}
      </ol>
    </div>
  );
}

/** Tab 2: Secure 2-View Document Vault (Original vs Processed) driven strictly by story.bills & story.uploads. */
export function CaDocumentsPanel({ story }: { story: StorySnapshot }) {
  const t = useTranslations("story.passport");
  const tCommon = useTranslations("story.common");
  const locale = useLocale();
  const [selectedBillId, setSelectedBillId] = useState(story.bills[0]?.id ?? "");
  const [docMode, setDocMode] = useState<"original" | "processed">("original");
  const d = (iso: string) => formatStoryDate(iso, locale, "day");
  const plainSource = (raw?: string) => {
    const k = classifySourceLabel(raw);
    return k ? t(`plain.sourceKind.${k}`) : (raw ?? "");
  };
  const selectedBill = story.bills.find((b) => b.id === selectedBillId) ?? story.bills[0];

  return (
    <div className="space-y-4">
      <div className="grid gap-4 lg:grid-cols-[20rem_minmax(0,1fr)]">
        {/* Left: Purchase Bills + GSTN Uploads Inventory */}
        <section className="rounded-xl border border-slate-200 bg-white p-3">
          <div className="flex items-center justify-between border-b border-slate-100 pb-2">
            <h2 className="text-sm font-semibold text-ink">{t("docs.billsHeading", { count: story.bills.length })}</h2>
            {story.business.sample && <SampleMark />}
          </div>
          <ul className="mt-2 divide-y divide-slate-100">
            {story.bills.map((b) => {
              const sup = supplierById(story, b.supplierId);
              const active = selectedBill?.id === b.id;
              return (
                <li key={b.id}>
                  <button
                    type="button"
                    onClick={() => setSelectedBillId(b.id)}
                    className={cn(
                      "flex w-full items-start justify-between gap-2 rounded-lg px-2.5 py-2 text-left transition-colors",
                      active ? "bg-navy text-paper" : "hover:bg-slate-50"
                    )}
                  >
                    <div className="min-w-0">
                      <p className="truncate text-sm font-medium">
                        {`#${b.invoiceNumber} · ${sup.name}`}
                      </p>
                      <p className={cn("text-xs", active ? "text-paper/75" : "text-ink-soft")}>
                        {d(b.invoiceDate)} · {plainSource(b.source)}
                      </p>
                    </div>
                    <span className="figures shrink-0 text-sm font-semibold">{rupees(b.total)}</span>
                  </button>
                </li>
              );
            })}
          </ul>

          <h3 className="mt-4 border-t border-slate-100 pt-3 text-xs font-semibold tracking-wide text-ink-soft uppercase">
            {t("docs.statementsHeading", { count: story.uploads.length })}
          </h3>
          <ul className="mt-1.5 space-y-1.5 text-xs">
            {story.uploads.map((u) => (
              <li key={u.id} className="rounded-lg border border-slate-200 bg-slate-50/70 px-2.5 py-1.5">
                <p className="font-medium text-ink">{u.fileName ?? u.id}</p>
                <p className="text-ink-soft">{`${u.at ? d(u.at) : "—"} · ${t(`plain.uploadKinds.${uploadKindKey(u.kind)}`)}`}</p>
              </li>
            ))}
          </ul>
        </section>

        {/* Right: Clean 2-View Inspector (Original vs Processed) */}
        {selectedBill && (
          <section className="overflow-hidden rounded-xl border border-slate-200 bg-white">
            <div className="flex flex-wrap items-center justify-between gap-3 border-b border-slate-200 bg-slate-50/70 px-4 py-3">
              <div>
                <h2 className="text-base font-semibold text-ink">
                  {selectedBill.invoiceNumber} · {supplierById(story, selectedBill.supplierId).name}
                </h2>
                <p className="text-xs text-ink-soft">
                  {d(selectedBill.invoiceDate)} · {selectedBill.placeOfSupply} ·{" "}
                  {selectedBill.badge === "SAMPLE" ? tCommon("sample") : tCommon("userUploaded")}
                </p>
              </div>
              <div className="inline-flex rounded-lg border border-slate-200 bg-white p-0.5" role="tablist">
                <button
                  type="button"
                  role="tab"
                  aria-selected={docMode === "original"}
                  onClick={() => setDocMode("original")}
                  className={cn(
                    "rounded-md px-3 py-1.5 text-xs font-medium",
                    docMode === "original" ? "bg-navy text-paper" : "text-ink-soft hover:text-ink"
                  )}
                >
                  {t("docs.originalView")}
                </button>
                <button
                  type="button"
                  role="tab"
                  aria-selected={docMode === "processed"}
                  onClick={() => setDocMode("processed")}
                  className={cn(
                    "rounded-md px-3 py-1.5 text-xs font-medium",
                    docMode === "processed" ? "bg-navy text-paper" : "text-ink-soft hover:text-ink"
                  )}
                >
                  {t("docs.processedView")}
                </button>
              </div>
            </div>

            <div className="p-4">
              {docMode === "original" ? (
                <div className="grid gap-4 md:grid-cols-[16rem_minmax(0,1fr)]">
                  <BillImage src={selectedBill.imageUrl} title={`Invoice ${selectedBill.invoiceNumber}`} height={240} />
                  <dl className="space-y-2 text-sm">
                    <div>
                      <dt className="text-xs text-ink-soft">{t("docs.sourceChannel")}</dt>
                      <dd className="font-medium text-ink">
                        {plainSource(selectedBill.source)} ·{" "}
                        {selectedBill.badge === "SAMPLE" ? tCommon("sample") : tCommon("userUploaded")}
                      </dd>
                    </div>
                    <div>
                      <dt className="text-xs text-ink-soft">{t("ev.sha")}</dt>
                      <dd className="mt-0.5 break-all rounded border border-slate-200 bg-slate-50 px-2 py-1 font-mono text-xs text-ink">
                        {selectedBill.sha256}
                      </dd>
                    </div>
                    <div>
                      <dt className="text-xs text-ink-soft">{t("docs.immutabilityNote")}</dt>
                      <dd className="text-xs text-ink-soft">{t("docs.immutabilityDetail")}</dd>
                    </div>
                  </dl>
                </div>
              ) : (
                <div className="space-y-4">
                  <div className="grid gap-3 rounded-lg border border-slate-200 bg-slate-50/70 p-3 text-sm sm:grid-cols-3">
                    <div>
                      <p className="text-xs text-ink-soft">{t("ev.taxable")}</p>
                      <p className="figures font-semibold">{rupees(selectedBill.taxable)}</p>
                    </div>
                    <div>
                      <p className="text-xs text-ink-soft">{"CGST / SGST / IGST"}</p>
                      <p className="figures font-semibold">
                        {selectedBill.igst !== "0.00"
                          ? `IGST ${rupees(selectedBill.igst)}`
                          : `${rupees(selectedBill.cgst)} + ${rupees(selectedBill.sgst)}`}
                      </p>
                    </div>
                    <div>
                      <p className="text-xs text-ink-soft">{t("docs.invoiceTotal")}</p>
                      <p className="figures font-semibold">{rupees(selectedBill.total)}</p>
                    </div>
                  </div>

                  <table className="w-full text-sm tabular-nums">
                    <thead className="border-b border-slate-200 text-xs text-ink-soft">
                      <tr className="text-left">
                        <th className="py-1.5 font-medium">{t("ev.hsn")}</th>
                        <th className="py-1.5 font-medium">{t("ev.desc")}</th>
                        <th className="py-1.5 text-right font-medium">{t("ev.qty")}</th>
                        <th className="py-1.5 text-right font-medium">{t("ev.taxable")}</th>
                      </tr>
                    </thead>
                    <tbody className="divide-y divide-slate-100">
                      {selectedBill.lines.map((l, idx) => (
                        <tr key={`${l.hsn}-${idx}`}>
                          <td className="py-2 font-mono text-xs">{l.hsn}</td>
                          <td className="py-2">{l.description}</td>
                          <td className="py-2 text-right">{l.quantity} {l.unit}</td>
                          <td className="py-2 text-right">{rupees(l.taxable)}</td>
                        </tr>
                      ))}
                    </tbody>
                  </table>
                </div>
              )}
            </div>
          </section>
        )}
      </div>
    </div>
  );
}

/** Tab 3: Reconciliation Matrix (Books vs GSTR-2B / IMS records across every invoice & exception). */
export function CaReconciliationPanel({ story }: { story: StorySnapshot }) {
  const t = useTranslations("story.passport");
  const locale = useLocale();
  const chase = stuckCase(story);
  const closed = !!chase && isChaseClosed(chase);
  const rate = rateCases(story)[0];
  const unknown = unknownCases(story)[0];
  const d = (iso: string) => formatStoryDate(iso, locale, "day");

  return (
    <section className="overflow-hidden rounded-xl border border-slate-200 bg-white">
      <div className="flex flex-wrap items-center justify-between gap-2 border-b border-slate-200 bg-slate-50/70 px-4 py-3">
        <div>
          <h2 className="text-base font-semibold text-ink">{t("recon.title")}</h2>
          <p className="text-xs text-ink-soft">{t("recon.subtitle")}</p>
        </div>
        <span className="rounded-full border border-slate-200 bg-white px-2.5 py-0.5 text-xs text-ink-soft">
          {t("matchingNoteShort")}
        </span>
      </div>

      <div className="overflow-x-auto">
        <table className="w-full text-sm">
          <thead className="border-b border-slate-200 bg-slate-50 text-left text-xs text-ink-soft">
            <tr>
              <th className="px-4 py-2.5 font-medium">{t("recon.record")}</th>
              <th className="px-4 py-2.5 font-medium">{t("recon.supplier")}</th>
              <th className="px-4 py-2.5 font-medium">{t("recon.gstnStatus")}</th>
              <th className="px-4 py-2.5 text-right font-medium">{t("recon.taxAmount")}</th>
            </tr>
          </thead>
          <tbody className="divide-y divide-slate-100">
            {story.bills.map((b) => {
              const sup = supplierById(story, b.supplierId);
              const kind = reconBillKind(b, {
                chaseBillId: chase?.billId,
                rateBillId: rate?.billId,
                proposals: story.proposals,
              });
              const { totalText, taxText } = formatReconAmounts(b, rupees);
              const statusPill =
                kind === "chase"
                  ? closed
                    ? { label: t("recon.matchedRecovered"), state: "done" as const }
                    : { label: t("recon.missing2b"), state: "approval" as const }
                  : kind === "rate"
                    ? {
                        label: rate?.status === "closed" ? t("recon.caClosed") : t("recon.heldRate", { printed: pct(rate.printedRate), rule: pct(rate.ruleRate) }),
                        state: "escalated" as const,
                      }
                    : kind === "gstin_held"
                      ? { label: t("recon.in2bHeldGstin"), state: "escalated" as const }
                      : { label: t("recon.matched2b"), state: "done" as const };
              return (
                <tr key={b.id}>
                  <td className="px-4 py-3">
                    <p className="font-medium text-ink">{`#${b.invoiceNumber}`}</p>
                    <p className="text-xs text-ink-soft">{d(b.invoiceDate)}</p>
                  </td>
                  <td className="px-4 py-3 text-ink">{sup.name}</td>
                  <td className="px-4 py-3">
                    <span className="inline-flex items-center gap-1.5 rounded-full border border-slate-200 bg-slate-50 px-2.5 py-0.5 text-xs font-medium">
                      <StatusIcon state={statusPill.state} className="size-3.5" />
                      <span>{statusPill.label}</span>
                    </span>
                  </td>
                  <td className="figures px-4 py-3 text-right font-semibold">
                    {totalText}
                    <span className="block text-[0.7rem] font-normal text-ink-soft">{taxText}</span>
                  </td>
                </tr>
              );
            })}
            {unknown && (
              <tr className="bg-amber-soft/20">
                <td className="px-4 py-3">
                  <p className="font-medium text-ink">{t("recon.imsOnlyTitle")}</p>
                  <p className="text-xs text-ink-soft">{d(unknown.seenOn)} · {unknown.seenIn}</p>
                </td>
                <td className="px-4 py-3 text-ink">{unknown.supplierLabel}</td>
                <td className="px-4 py-3">
                  <span className="inline-flex items-center gap-1.5 rounded-full border border-stamp/30 bg-stamp/10 px-2.5 py-0.5 text-xs font-medium text-stamp">
                    <StatusIcon state={unknown.portalDone ? "done" : "escalated"} className="size-3.5" />
                    <span>{unknown.portalDone ? t("recon.imsActed") : t("recon.imsReview")}</span>
                  </span>
                </td>
                <td className="figures px-4 py-3 text-right font-semibold text-amber">
                  {rupees(unknown.tax)}
                </td>
              </tr>
            )}
          </tbody>
        </table>
      </div>
    </section>
  );
}

/** Tab 4: Chronological Audit Trail + Honest Supplier Messaging Pipeline + Export/Print. */
export function CaAuditAndCommsPanel({
  story,
  log,
  onExportJson,
  onPrint,
}: {
  story: StorySnapshot;
  log: CaLogEntry[];
  onExportJson?: () => void;
  onPrint?: () => void;
}) {
  const t = useTranslations("story.passport");
  const locale = useLocale();
  const { state, mockActive } = useStory();
  const chase = stuckCase(story);
  const d = (iso: string) => formatStoryDate(iso, locale, "day");
  const chaseSupplier = chase ? supplierById(story, chase.supplierId) : null;
  const followUp =
    chase && chaseSupplier
      ? resolveSupplierFollowUp({
          asOf: story.asOf,
          chase,
          proposals: story.proposals,
          supplierLang: chaseSupplier.lang,
          fallbackChase1: supplierMessage("chase-1", chaseSupplier.lang),
          fallbackChase2: supplierMessage("chase-2", chaseSupplier.lang),
        })
      : null;
  const msgStatus = chase ? liveMessageStatus(story, state, chase.id, followUp?.round ?? 1, mockActive) : {};
  const chaseBill = chase ? billById(story, chase.billId) : null;

  const pipelineSteps = chase
    ? [
        { label: t("comms.stepDetected"), state: "done" as const, meta: chaseBill ? `#${chaseBill.invoiceNumber}` : "" },
        { label: t("comms.stepDrafted"), state: "done" as const, meta: LOCALE_NAMES[chaseSupplier?.lang ?? "kn"] },
        {
          label: t("comms.stepApproved"),
          state: msgStatus.opened || msgStatus.sent ? ("done" as const) : ("approval" as const),
          meta: msgStatus.opened ? `${d(msgStatus.opened.on)} ${msgStatus.opened.time}` : t("comms.pendingOwner"),
        },
        {
          label: t("comms.stepDispatched"),
          state: msgStatus.sent ? ("done" as const) : ("queued" as const),
          meta: msgStatus.sent ? `${d(msgStatus.sent.on)} ${msgStatus.sent.time}` : t("comms.viaClickToChat"),
        },
        {
          label: t("comms.stepVerified"),
          state: isChaseClosed(chase) ? ("done" as const) : ("queued" as const),
          meta: chase.verifiedOn ? d(chase.verifiedOn) : t("comms.awaiting2b"),
        },
      ]
    : [];

  return (
    <div className="space-y-4">
      {(onExportJson || onPrint) && (
        <div className="no-print flex flex-wrap items-center justify-end gap-2">
          {onExportJson && (
            <button
              type="button"
              onClick={onExportJson}
              className="inline-flex min-h-9 items-center gap-1.5 rounded-lg border border-slate-300 bg-white px-3 text-xs font-medium text-ink transition-colors hover:bg-slate-50 focus-visible:ring-2 focus-visible:ring-brass focus-visible:outline-none"
            >
              <Download className="size-3.5" aria-hidden="true" />
              <span>{t("export.json")}</span>
            </button>
          )}
          {onPrint && (
            <button
              type="button"
              onClick={onPrint}
              className="inline-flex min-h-9 items-center gap-1.5 rounded-lg border border-slate-300 bg-white px-3 text-xs font-medium text-ink transition-colors hover:bg-slate-50 focus-visible:ring-2 focus-visible:ring-brass focus-visible:outline-none"
            >
              <Printer className="size-3.5" aria-hidden="true" />
              <span>{t("export.print")}</span>
            </button>
          )}
        </div>
      )}
      <div className="grid gap-4 lg:grid-cols-2">
      {/* Honest Messaging Lifecycle Panel */}
      <section className="rounded-xl border border-slate-200 bg-white p-4">
        <div className="flex items-center justify-between gap-2 border-b border-slate-100 pb-2.5">
          <h2 className="flex items-center gap-2 text-sm font-semibold text-ink">
            <MessageSquare className="size-4 text-settled" aria-hidden="true" />
            <span>{t("comms.title")}</span>
          </h2>
          <span className="rounded-full border border-slate-200 bg-slate-50 px-2 py-0.5 text-[0.68rem] text-ink-soft">
            {t("comms.boundaryTag")}
          </span>
        </div>

        {chase && chaseSupplier && (
          <div className="mt-3 space-y-3">
            <p className="text-xs text-ink-soft">
              {chaseSupplier.name} · {chaseBill?.invoiceNumber} · <span className="figures font-semibold text-ink">{rupees(chase.amountAtStake)}</span>
            </p>
            <ol className="space-y-2">
              {pipelineSteps.map((s) => (
                <li key={s.label} className="flex items-center justify-between gap-2 rounded-lg border border-slate-100 bg-slate-50/70 px-3 py-2 text-xs">
                  <span className="flex items-center gap-2 font-medium text-ink">
                    <StatusIcon state={s.state} className="size-4" />
                    <span>{s.label}</span>
                  </span>
                  <span className="text-ink-soft tabular-nums">{s.meta}</span>
                </li>
              ))}
            </ol>
            {followUp && (
              <div
                className={cn(
                  "rounded-lg border p-3 text-xs",
                  followUp.expired
                    ? "border-amber/40 bg-amber-soft/35"
                    : "border-settled/25 bg-[#f0f9f4]"
                )}
              >
                <div className="flex flex-wrap items-center justify-between gap-2">
                  <p className={cn("font-medium", followUp.expired ? "text-amber" : "text-settled")}>
                    {followUp.factLine}
                  </p>
                  {followUp.expired ? (
                    <span className="rounded-sm border border-amber/45 bg-amber-soft px-1.5 py-0.5 text-[0.68rem] font-semibold text-amber">
                      {t("comms.expiredOn", { date: d(followUp.deadline) })}
                    </span>
                  ) : followUp.round === 2 ? (
                    <span className="rounded-sm border border-settled/35 bg-white px-1.5 py-0.5 text-[0.68rem] font-semibold text-settled">
                      {t("comms.newerReminder")}
                    </span>
                  ) : null}
                </div>
                <p className="mt-1 text-ink" lang={followUp.lang}>{`“${followUp.body}”`}</p>
              </div>
            )}
            <p className="flex items-center gap-1.5 text-[0.72rem] text-ink-soft">
              <ShieldCheck className="size-3.5 shrink-0 text-settled" aria-hidden="true" />
              <span>{t("comms.honestNote")}</span>
            </p>
          </div>
        )}
      </section>

      {/* Immutable Compliance Audit Log */}
      <section className="rounded-xl border border-slate-200 bg-white p-4">
        <div className="flex items-center justify-between gap-2 border-b border-slate-100 pb-2.5">
          <h2 className="flex items-center gap-2 text-sm font-semibold text-ink">
            <FileSearch className="size-4 text-navy" aria-hidden="true" />
            <span>{t("log.title")}</span>
          </h2>
          <span className="text-xs text-ink-soft tabular-nums">{log.length}</span>
        </div>
        <ol className="mt-2 max-h-[26rem] divide-y divide-slate-100 overflow-y-auto text-xs">
          {log.map((e, i) => {
            const formatted = classifyCaLogEntry(e.text);
            const label =
              formatted.kind === "unknownDecided"
                ? t(`plain.unknownDecided.${formatted.choice}`)
                : formatted.text;
            return (
              <li key={`${e.at}-${i}`} className="grid grid-cols-[4.75rem_1fr] gap-2 py-2">
                <span className="tabular-nums text-ink-soft">
                  {d(e.at)}
                  {e.time && <span className="block text-[0.68rem]">{e.time}</span>}
                </span>
                <span className="text-ink">
                  {label}
                  {e.by && (
                    <span className="text-ink-soft"> · {personById(story, e.by)?.name ?? e.by}</span>
                  )}
                </span>
              </li>
            );
          })}
        </ol>
      </section>
      </div>
    </div>
  );
}

/** Plain-language review readiness strip (replaces internal L1 / EXCEPTION jargon). */
export function PlainAssessmentSummary({
  extracted,
  matched,
  ruleVerified,
  approvalText,
  technicalCard,
}: {
  extracted: boolean;
  matched: boolean;
  ruleVerified: boolean;
  approvalText: string;
  technicalCard: React.ReactNode;
}) {
  const t = useTranslations("story.passport");
  return (
    <div className="space-y-2.5">
      <div className="grid gap-2 sm:grid-cols-2">
        <div className="flex items-center justify-between rounded-lg border border-slate-200 bg-slate-50/70 px-2.5 py-1.5 text-xs">
          <span className="text-ink-soft">{t("assessment.extraction")}</span>
          <span className="inline-flex items-center gap-1 font-medium text-settled">
            <CheckCircle2 className="size-3.5" aria-hidden="true" />
            {extracted ? t("assessment.complete") : t("assessment.pending")}
          </span>
        </div>
        <div className="flex items-center justify-between rounded-lg border border-slate-200 bg-slate-50/70 px-2.5 py-1.5 text-xs">
          <span className="text-ink-soft">{t("assessment.matching")}</span>
          <span className={cn("font-medium", matched ? "text-settled" : "text-amber")}>
            {matched ? t("assessment.confirmed") : t("assessment.needsReview")}
          </span>
        </div>
        <div className="flex items-center justify-between rounded-lg border border-slate-200 bg-slate-50/70 px-2.5 py-1.5 text-xs">
          <span className="text-ink-soft">{t("assessment.ruleStatus")}</span>
          <span className={cn("font-medium", ruleVerified ? "text-settled" : "text-amber")}>
            {ruleVerified ? t("assessment.verified") : t("assessment.unverified")}
          </span>
        </div>
        <div className="flex items-center justify-between rounded-lg border border-slate-200 bg-slate-50/70 px-2.5 py-1.5 text-xs">
          <span className="text-ink-soft">{t("assessment.autoDecision")}</span>
          <span className="font-medium text-ink">{t("assessment.none")}</span>
        </div>
      </div>
      <p className="text-xs text-ink-soft">{approvalText}</p>
      <details className="rounded-lg border border-slate-200 bg-slate-50/50 px-2.5 py-1.5 text-xs">
        <summary className="cursor-pointer font-medium text-ink-soft hover:text-ink">
          {t("assessment.technicalRecord")}
        </summary>
        <div className="mt-2">{technicalCard}</div>
      </details>
    </div>
  );
}
