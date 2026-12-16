"use client";

import { useEffect, useMemo, useState } from "react";
import { useLocale, useTranslations } from "next-intl";
import { ArrowLeft, Download, ExternalLink, Mail, MessageCircle, Printer, Send, Share2 } from "lucide-react";
import { Link } from "@/i18n/navigation";
import { KaavalIcon } from "@/components/icons/vocab";
import { LanguageSwitcher } from "@/components/LanguageSwitcher";
import { SessionHeaderControls } from "@/components/session/SessionHeaderControls";
import { useRoleGuard } from "@/components/session/useRoleGuard";
import {
  auditVerifyUrl,
  fetchAuditVerify,
  fetchFigureTrace,
  type AuditVerifyOut,
  type FigureTrace,
  type LiveCaFlag,
  type LiveRateCase,
  StoryApiError,
  type TraceLine,
} from "@/lib/api/story";
import { useHydrated } from "@/lib/browser-store";
import { HOME_BY_ROLE } from "@/lib/session/session";
import {
  buildCaCaseLog,
  deriveAuditChainId,
  downloadCaPackJson,
  resolveCaSignOff,
} from "@/lib/story/ca-pack";
import { formatStoryDate, pct, rupees } from "@/lib/story/format";
import {
  billById,
  isChaseClosed,
  liveMessageStatus,
  personById,
  rateCases,
  stuckCase,
  supplierById,
  supplierSaidEvent,
  unknownCases,
  useStory,
  useStoryStatus,
} from "@/lib/story/repo";
import type { Money, StorySnapshot } from "@/lib/story/types";
import { cn } from "cn";
import { ComplianceLine } from "./ComplianceLine";
import { HeaderDate } from "./HeaderDate";
import { LiveSnapshotBoundary } from "./LiveSnapshotBoundary";
import { SampleMark } from "./SampleMark";
import { KillSwitchBanner, StoryLoading, StoryStatusBanner } from "./StoryStates";

/** Removes repo-internal references (P5 tags, research section refs, file paths) from pack text. */
function stripInternalCodes(text: string): string {
  return text
    .replace(/\s*\(P\d+\)\s*/g, " ")
    .replace(/\s*\([^)]*\.(?:md|json|ts|tsx|py)\)/gi, "")
    .replace(/\bR\d+\s*§\s*[\d.]+(?:,\s*P\d+)?(?:\s*step\s*\d+)?\s*(?:worked example)?/g, "")
    .replace(/\b([a-z]+)_([a-z_]+)\b/g, (m) => m.replace(/_/g, " "))
    .replace(/^[\s·,:;-]+|[\s·,:;-]+$/g, "")
    .replace(/\s{2,}/g, " ")
    .trim();
}

function nonZeroTaxParts(line: TraceLine): { label: "IGST" | "CGST" | "SGST"; amount: Money }[] {
  const parts: { label: "IGST" | "CGST" | "SGST"; amount: Money }[] = [];
  if (line.igst !== "0.00" && line.igst !== "0") parts.push({ label: "IGST", amount: line.igst });
  if (line.cgst !== "0.00" && line.cgst !== "0") parts.push({ label: "CGST", amount: line.cgst });
  if (line.sgst !== "0.00" && line.sgst !== "0") parts.push({ label: "SGST", amount: line.sgst });
  return parts;
}

function buildMockTrace(story: StorySnapshot): FigureTrace {
  const { month, bills } = story;
  const chase = stuckCase(story);
  const rate = rateCases(story)[0];
  const gstinBill = bills.find((b) => b.id === "hosur-007" || b.invoiceNumber === "A-117");
  const unknown = unknownCases(story)[0];
  const matchedBills = bills.filter(
    (b) => b.id !== chase?.billId && b.id !== rate?.billId && b.id !== gstinBill?.id
  );

  const creditLines: TraceLine[] = matchedBills.map((b) => {
    const sup = supplierById(story, b.supplierId);
    return {
      ref: b.id,
      kind: "bill",
      label: `${b.invoiceNumber} · ${sup.name}`,
      igst: b.igst,
      cgst: b.cgst,
      sgst: b.sgst,
      included: true,
      reason: b.source,
    };
  });

  if (rate) {
    const bill = billById(story, rate.billId);
    const sup = supplierById(story, bill.supplierId);
    creditLines.push({
      ref: bill.id,
      kind: "hold",
      label: `${bill.invoiceNumber} · ${sup.name}`,
      igst: rate.printedTax,
      cgst: "0.00",
      sgst: "0.00",
      included: false,
      reason: `${pct(rate.printedRate)} vs ${pct(rate.ruleRate)}`,
    });
  }

  if (gstinBill) {
    const sup = supplierById(story, gstinBill.supplierId);
    creditLines.push({
      ref: gstinBill.id,
      kind: "hold",
      label: `${gstinBill.invoiceNumber} · ${sup.name}`,
      igst: gstinBill.igst,
      cgst: gstinBill.cgst,
      sgst: gstinBill.sgst,
      included: false,
      reason: "GSTIN check",
    });
  }

  if (unknown && !(unknown.portalDone && unknown.decision === "reject")) {
    creditLines.push({
      ref: unknown.id,
      kind: "return_record",
      label: `${unknown.supplierLabel} (${unknown.seenIn})`,
      igst: unknown.tax,
      cgst: "0.00",
      sgst: "0.00",
      included: false,
      reason: unknown.seenIn,
    });
  }

  const stuckLines: TraceLine[] = [];
  if (chase) {
    const bill = billById(story, chase.billId);
    const sup = supplierById(story, chase.supplierId);
    stuckLines.push({
      ref: bill.id,
      kind: "bill",
      label: `${bill.invoiceNumber} · ${sup.name}`,
      igst: chase.amountAtStake,
      cgst: "0.00",
      sgst: "0.00",
      included: true,
      reason: chase.stage,
    });
  }

  return {
    period: month.period,
    asOf: story.asOf,
    basis: month.basis,
    taxCollected: {
      value: month.taxCollected,
      lines: [
        {
          ref: `sales:${month.period}`,
          kind: "sale",
          label: month.period,
          igst: month.taxCollected,
          cgst: "0.00",
          sgst: "0.00",
          included: true,
          reason: month.source,
        },
      ],
      packs: [],
    },
    creditConfirmed: {
      value: month.creditConfirmed,
      lines: creditLines,
      packs: [],
    },
    stuck: {
      value: month.stuck,
      lines: stuckLines,
      packs: [],
    },
    toPay: {
      value: month.toPay,
      lines: [
        {
          ref: `setoff:${month.period}`,
          kind: "setoff_step",
          label: month.period,
          igst: month.toPay,
          cgst: "0.00",
          sgst: "0.00",
          included: true,
          reason: month.source,
        },
      ],
      packs: [],
    },
    toPayIfFixed: { value: month.toPayIfFixed, lines: [], packs: [] },
    creditIfFixed: { value: month.creditIfFixed, lines: [], packs: [] },
  };
}

/**
 * Printable A4 + 390px-friendly "Ready for your CA" summary pack (/[locale]/pack).
 * Visible to owner, family, bookkeeper, and CA. Uses useStory() + fetchFigureTrace() only,
 * zero browser maths, no GSTR-3B table numbers.
 */
export function CaPackScreen() {
  const t = useTranslations("story.pack");
  const { me, killSwitch } = useStoryStatus();
  useRoleGuard(["owner", "family", "bookkeeper", "ca"]);

  const backHref = HOME_BY_ROLE[me?.role ?? "owner"];

  return (
    <div className="flex min-h-dvh flex-1 flex-col bg-paper text-ink print:bg-white">
      <ComplianceLine />
      {killSwitch && <KillSwitchBanner />}

      <header className="no-print relative z-30 border-b border-paper-edge bg-surface/95 backdrop-blur">
        <div className="mx-auto flex max-w-4xl flex-wrap items-center justify-between gap-2 px-3 py-2.5 sm:px-5">
          <div className="flex min-w-0 items-center gap-2">
            <Link
              href={backHref}
              aria-label={t("back")}
              className="inline-flex min-h-10 min-w-10 shrink-0 items-center justify-center rounded-full text-ink-soft hover:bg-navy/5 hover:text-ink focus-visible:ring-2 focus-visible:ring-brass focus-visible:outline-none"
            >
              <ArrowLeft className="size-5" aria-hidden="true" />
            </Link>
            {/* TODO(mascot): small 2D head-only mark for document view (no poses). */}
            <KaavalIcon className="size-6 shrink-0" />
            <span className="font-display truncate text-base font-semibold text-navy">
              {t("navTitle")}
            </span>
          </div>
          <div className="flex flex-wrap items-center gap-2">
            <HeaderDate responsive className="text-xs text-ink-soft sm:text-sm" />
            <SessionHeaderControls compact className="hidden sm:flex" />
            <LanguageSwitcher />
          </div>
        </div>
      </header>

      <main className="mx-auto w-full max-w-4xl flex-1 px-3 pt-4 pb-16 sm:px-5 print:max-w-none print:px-0 print:py-0">
        <LiveSnapshotBoundary>
          <CaPackDocument />
        </LiveSnapshotBoundary>
      </main>
    </div>
  );
}

function CaPackDocument() {
  const t = useTranslations("story.pack");
  const tApp = useTranslations("app");
  const tPassport = useTranslations("story.passport");
  const locale = useLocale();
  const hydrated = useHydrated();
  const { story, state, businessId, effectivePersonId, resetGeneration, mockActive } = useStory();

  const [traceNonce, setTraceNonce] = useState(0);
  const [loadedTrace, setLoadedTrace] = useState<{ key: string; data: FigureTrace } | null>(null);
  const [traceError, setTraceError] = useState<{ key: string; err: StoryApiError | Error } | null>(null);

  const [loadedAudit, setLoadedAudit] = useState<{ chain: string; data: AuditVerifyOut } | null>(null);
  const [auditError, setAuditError] = useState<{ chain: string; message: string } | null>(null);

  const traceKey = !mockActive
    ? `${businessId}|${resetGeneration}|${effectivePersonId}|${story.month.period}|${story.asOf}|${traceNonce}`
    : "";

  const auditChainId = useMemo(
    () => (!mockActive ? deriveAuditChainId(story) : null),
    [mockActive, story]
  );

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

  useEffect(() => {
    if (mockActive || !auditChainId) return;
    let cancelled = false;
    fetchAuditVerify(auditChainId)
      .then((data) => {
        if (!cancelled) {
          setLoadedAudit({ chain: auditChainId, data });
          setAuditError(null);
        }
      })
      .catch((err: unknown) => {
        if (!cancelled) {
          setAuditError({
            chain: auditChainId,
            message: err instanceof Error ? err.message : "Unavailable",
          });
        }
      });
    return () => {
      cancelled = true;
    };
  }, [mockActive, auditChainId]);

  const liveTrace = !mockActive && loadedTrace?.key === traceKey ? loadedTrace.data : null;
  const activeTraceError = !mockActive && traceError?.key === traceKey ? traceError.err : null;
  const traceLoading = !mockActive && !liveTrace && !activeTraceError;
  const effectiveTrace = mockActive ? buildMockTrace(story) : liveTrace;

  const auditResult = auditChainId && loadedAudit?.chain === auditChainId ? loadedAudit.data : null;
  const activeAuditError = auditChainId && auditError?.chain === auditChainId ? auditError.message : null;
  const auditLoading = !mockActive && Boolean(auditChainId) && !auditResult && !activeAuditError;

  const log = useMemo(
    () => buildCaCaseLog(story, state, mockActive),
    [story, state, mockActive]
  );

  const { activeSignOff } = resolveCaSignOff(story, state, mockActive);
  const { month } = story;
  const monthLabel = formatStoryDate(`${month.period}-01`, locale, "month");
  const d = (iso: string) => formatStoryDate(iso, locale, "day");
  const personName = (id?: string) => personById(story, id)?.name ?? id ?? "";

  const chase = stuckCase(story);
  const chaseBill = chase ? billById(story, chase.billId) : null;
  const chaseSupplier = chase ? supplierById(story, chase.supplierId) : null;
  const chaseClosed = Boolean(chase && isChaseClosed(chase));
  const chaseSupplierSaid = chase ? supplierSaidEvent(chase) : undefined;

  const unknown = unknownCases(story)[0] ?? null;

  const caDecisions: { id: string; title: string; option: string; note: string; by: string; on: string; time: string }[] = [];
  const openHeldItems: { id: string; title: string; amount: Money; status: string }[] = [];

  for (const rawFlag of story.caFlags) {
    const flag = rawFlag as LiveCaFlag;
    const decision = mockActive ? (state.caDecisions[flag.id] ?? null) : (flag.decision ?? null);
    const bill =
      story.bills.find((b) => b.id === "sms-007") ??
      story.bills.find((b) => b.id.startsWith("sms-") && b.tax === flag.amount) ??
      null;
    const title = bill ? `${tPassport("tilesBillTitle")} (${bill.invoiceNumber})` : stripInternalCodes(flag.title);
    if (decision) {
      const optionLabel = flag.options?.find((o) => o.id === decision.option)?.label;
      caDecisions.push({
        id: flag.id,
        title,
        // "Not blocked: keep the credit" -> "Not blocked"; never show the raw option id.
        option: optionLabel ? optionLabel.split(":")[0].trim() : decision.option.replace(/_/g, " "),
        note: decision.note,
        by: personName(decision.by),
        on: d(decision.on),
        time: decision.time,
      });
    } else {
      openHeldItems.push({
        id: flag.id,
        title,
        amount: flag.amount,
        status: t("statusHeldForCa"),
      });
    }
  }

  for (const rawRate of rateCases(story)) {
    const rate = rawRate as LiveRateCase;
    const bill = billById(story, rate.billId) ?? null;
    const sup = bill ? story.suppliers.find((s) => s.id === bill.supplierId) : undefined;
    const title = bill ? `${bill.invoiceNumber} · ${sup?.name ?? bill.supplierId}` : rate.id;
    const mockClosed = mockActive ? state.caseClosed?.[rate.id] : undefined;
    const closed = mockClosed
      ? { by: mockClosed.by, on: mockClosed.on, time: mockClosed.time }
      : rate.passportClosed;
    const note = mockClosed?.note ?? rate.events?.find((e) => e.kind === "closed")?.note ?? "";
    if (Boolean(mockClosed) || rate.status === "closed") {
      if (closed) {
        caDecisions.push({
          id: rate.id,
          title,
          option: t("rateClosedLabel"),
          note,
          by: personName(closed.by),
          on: d(closed.on),
          time: closed.time,
        });
      }
    } else {
      openHeldItems.push({
        id: rate.id,
        title,
        amount: rate.printedTax,
        status: t("statusRateHeld", { printed: pct(rate.printedRate), rule: pct(rate.ruleRate) }),
      });
    }
  }

  // Add A-117 (GSTIN check) to Held items still open
  const gstinProposal = (story.proposals ?? []).find(
    (p) => p.kind === "confirm_reading" && p.question?.field === "supplier_gstin"
  );
  const gstinBill =
    story.bills.find((b) => b.id === (gstinProposal?.question?.billId ?? "hosur-007")) ??
    story.bills.find((b) => b.invoiceNumber === "A-117") ??
    null;
  const correctedChase = gstinBill
    ? (story.proposals ?? []).find((p) => p.kind === "send_chase" && p.params?.billId === gstinBill.id)
    : undefined;
  const correctedSent = gstinBill
    ? Boolean(liveMessageStatus(story, state, `gstin-${gstinBill.id}`, 1, mockActive).sent)
    : false;
  if (gstinBill && !correctedSent) {
    const sup = supplierById(story, gstinBill.supplierId);
    openHeldItems.push({
      id: `gstin-${gstinBill.id}`,
      title: `${gstinBill.invoiceNumber} · ${sup.name}`,
      amount: gstinBill.tax,
      status:
        gstinProposal?.status === "pending"
          ? t("statusBookkeeperGstin")
          : correctedChase?.status === "pending"
            ? t("statusOwnerCorrectedBill")
            : gstinProposal
              ? t("statusCorrectedBillSent")
              : t("statusBookkeeperGstin"),
    });
  }

  if (unknown && !(unknown.portalDone && unknown.decision === "reject")) {
    openHeldItems.push({
      id: unknown.id,
      title: t("imsTilesTitle"),
      amount: unknown.tax,
      status:
        unknown.status === "awaiting_owner"
          ? t("statusAwaitingOwner")
          : unknown.decision === "pending"
            ? t("statusHeldForCa")
            : t("statusWithBookkeeper"),
    });
  }

  // Group FigureTrace lines by figure (included lines per figure, and excluded lines in Kept out)
  const keptOutLines: TraceLine[] = [];
  if (effectiveTrace) {
    const seenKeptOut = new Set<string>();
    for (const line of [
      ...effectiveTrace.creditConfirmed.lines,
      ...effectiveTrace.stuck.lines,
    ]) {
      if (line.included) continue;
      const key = `${line.ref}:${line.label}:${line.reason}`;
      if (seenKeptOut.has(key)) continue;
      seenKeptOut.add(key);
      keptOutLines.push(line);
    }
  }

  const figureRows: {
    key: "taxCollected" | "creditConfirmed" | "stuck" | "toPay";
    label: string;
    value: Money;
    lines: TraceLine[];
    toneClass: string;
  }[] = [
    {
      key: "taxCollected",
      label: t("figures.taxCollected"),
      value: effectiveTrace ? effectiveTrace.taxCollected.value : month.taxCollected,
      lines: effectiveTrace ? effectiveTrace.taxCollected.lines.filter((l) => l.included) : [],
      toneClass: "text-ink",
    },
    {
      key: "creditConfirmed",
      label: t("figures.creditConfirmed"),
      value: effectiveTrace ? effectiveTrace.creditConfirmed.value : month.creditConfirmed,
      lines: effectiveTrace ? effectiveTrace.creditConfirmed.lines.filter((l) => l.included) : [],
      toneClass: "text-settled",
    },
    {
      key: "stuck",
      // After the late bill shows in a later GSTR-2B it is no longer "waiting".
      label: chaseClosed ? t("figures.stuckMoved") : t("figures.stuck"),
      value: effectiveTrace ? effectiveTrace.stuck.value : month.stuck,
      lines: effectiveTrace ? effectiveTrace.stuck.lines.filter((l) => l.included) : [],
      toneClass: "text-amber",
    },
    {
      key: "toPay",
      label: t("figures.toPay"),
      value: effectiveTrace ? effectiveTrace.toPay.value : month.toPay,
      lines: effectiveTrace ? effectiveTrace.toPay.lines.filter((l) => l.included) : [],
      toneClass: "text-navy",
    },
  ];

  // Build localized share payload
  const pageUrl = hydrated && typeof window !== "undefined" ? window.location.href : "";
  const signOffText = activeSignOff
    ? t("signedOffLine", {
        name: personName(activeSignOff.by),
        date: d(activeSignOff.on),
        time: activeSignOff.time || "—",
      })
    : t("notSignedOff");
  const businessWithTag = story.business.sample
    ? t("shareBusinessSample", { business: story.business.name })
    : story.business.name;
  const shareSummary = chase && chaseBill
    ? t(chaseClosed ? "shareMessageMoved" : "shareMessage", {
        month: monthLabel,
        business: businessWithTag,
        toPay: rupees(month.toPay),
        waiting: rupees(chase.amountAtStake),
        billNo: chaseBill.invoiceNumber,
        signOff: signOffText,
      })
    : t("shareMessageNoChase", {
        month: monthLabel,
        business: businessWithTag,
        toPay: rupees(month.toPay),
        signOff: signOffText,
      });
  const shareFull = pageUrl ? `${shareSummary} · ${pageUrl}` : shareSummary;
  const canWebShare =
    hydrated && typeof navigator !== "undefined" && typeof navigator.share === "function";

  return (
    <div className="space-y-4">
      {/* Action & Share bar (hidden on print) */}
      <div data-tour="ca-pack-actions" className="no-print space-y-2">
        <div className="flex flex-wrap items-center justify-between gap-2">
          {/* Share row */}
          <div className="flex flex-wrap items-center gap-1.5">
            {canWebShare && (
              <button
                type="button"
                onClick={() => {
                  void navigator.share({
                    title: t("title", { month: monthLabel }),
                    text: shareSummary,
                    url: pageUrl,
                  }).catch(() => {});
                }}
                className="inline-flex min-h-10 items-center gap-1.5 rounded-lg border border-ink/25 bg-surface px-3 text-sm font-medium text-ink hover:bg-ink/5"
              >
                <Share2 className="size-4" aria-hidden="true" />
                {t("shareNative")}
              </button>
            )}
            <a
              href={`https://wa.me/?text=${encodeURIComponent(shareFull)}`}
              target="_blank"
              rel="noopener noreferrer"
              className="inline-flex min-h-10 items-center gap-1.5 rounded-lg border border-ink/25 bg-surface px-3 text-sm font-medium text-ink hover:bg-ink/5"
            >
              <MessageCircle className="size-4 text-settled" aria-hidden="true" />
              {t("shareWhatsapp")}
            </a>
            <a
              href={`https://t.me/share/url?url=${encodeURIComponent(pageUrl)}&text=${encodeURIComponent(shareSummary)}`}
              target="_blank"
              rel="noopener noreferrer"
              className="inline-flex min-h-10 items-center gap-1.5 rounded-lg border border-ink/25 bg-surface px-3 text-sm font-medium text-ink hover:bg-ink/5"
            >
              <Send className="size-4 text-navy" aria-hidden="true" />
              {t("shareTelegram")}
            </a>
            <a
              href={`mailto:?subject=${encodeURIComponent(t("title", { month: monthLabel }))}&body=${encodeURIComponent(shareFull)}`}
              className="inline-flex min-h-10 items-center gap-1.5 rounded-lg border border-ink/25 bg-surface px-3 text-sm font-medium text-ink hover:bg-ink/5"
            >
              <Mail className="size-4 text-ink-soft" aria-hidden="true" />
              {t("shareEmail")}
            </a>
          </div>

          <div className="flex flex-wrap items-center gap-2">
            <button
              type="button"
              onClick={() =>
                downloadCaPackJson({
                  story,
                  trace: liveTrace,
                  caseLog: log,
                  signedOff: activeSignOff,
                })
              }
              className="inline-flex min-h-10 items-center gap-1.5 rounded-lg border border-ink/25 bg-surface px-3.5 text-sm font-medium text-ink hover:bg-ink/5"
            >
              <Download className="size-4" aria-hidden="true" />
              {t("downloadJson")}
            </button>
            <button
              type="button"
              onClick={() => window.print()}
              className="inline-flex min-h-10 items-center gap-1.5 rounded-lg bg-navy px-4 text-sm font-medium text-paper hover:bg-navy/90"
            >
              <Printer className="size-4" aria-hidden="true" />
              {t("print")}
            </button>
          </div>
        </div>
        <p className="text-right text-xs text-ink-soft">{t("printTip")}</p>
      </div>

      {/* Single printable A4 / 390px document */}
      <article className="print-sheet space-y-5 rounded-2xl border border-paper-edge bg-surface p-4 shadow-xs sm:p-7 print:rounded-none print:border-0 print:bg-white print:p-0 print:shadow-none">
        {/* Document Header */}
        <header className="space-y-2 border-b border-paper-edge pb-4">
          <div className="flex flex-wrap items-start justify-between gap-2">
            <div className="flex items-center gap-2.5">
              {/* TODO(mascot): small 2D head-only mark for document view (no poses). */}
              <KaavalIcon className="size-6 shrink-0" />
              <h1 className="font-display text-xl font-semibold text-navy sm:text-2xl">
                {t("title", { month: monthLabel })}
              </h1>
            </div>
            {story.business.sample && <SampleMark />}
          </div>
          <div className="flex flex-wrap gap-x-4 gap-y-1 text-xs text-ink-soft sm:text-sm">
            <span className="font-medium text-ink">{story.business.name}</span>
            <span className="font-mono">{story.business.gstin}</span>
            <span>{t("periodLabel", { month: monthLabel })}</span>
            <span>{t("asOfLabel", { date: d(story.asOf) })}</span>
          </div>
          <p className="inline-block rounded border border-dashed border-ink/30 bg-paper px-2 py-0.5 text-xs font-medium text-ink-soft print:bg-white">
            {tApp("complianceBadge")}
          </p>
        </header>

        {/* 1. FigureTrace grouped by figure */}
        <section aria-labelledby="pack-figures-heading" className="space-y-3">
          <div className="flex flex-wrap items-baseline justify-between gap-2">
            <h2 id="pack-figures-heading" className="text-sm font-semibold tracking-wide text-ink-soft uppercase">
              {t("figuresHeading")}
            </h2>
            <span className="text-xs text-ink-soft">
              {month.basis === "final_2b" ? t("basisFinal") : t("basisEstimate")}
            </span>
          </div>

          {traceLoading && <StoryLoading className="px-0 py-2" />}
          {!traceLoading && activeTraceError && (
            <StoryStatusBanner error={activeTraceError} onRetry={() => setTraceNonce((n) => n + 1)} compact />
          )}

          <div className="space-y-3">
            {figureRows.map((row) => (
              <div key={row.key} className="rounded-xl border border-paper-edge bg-paper/45 p-3 print:break-inside-avoid print:bg-white">
                <div className="flex items-baseline justify-between gap-3">
                  <span className="text-sm font-semibold text-ink">{row.label}</span>
                  <span className={cn("figures text-lg font-bold", row.toneClass)}>{rupees(row.value)}</span>
                </div>
                {row.lines.length > 0 && (
                  <ul className="mt-2 divide-y divide-ink/10 border-t border-ink/10 text-xs">
                    {row.lines.map((line, idx) => {
                      const taxes = nonZeroTaxParts(line);
                      return (
                        <li key={`${line.ref}-${idx}`} className="flex flex-wrap items-baseline justify-between gap-2 py-1.5">
                          <div className="min-w-0 flex-1">
                            <span className="font-medium text-ink">{stripInternalCodes(line.label)}</span>
                            {line.reason && stripInternalCodes(line.reason) && (
                              <span className="ml-1.5 text-ink-soft">· {stripInternalCodes(line.reason)}</span>
                            )}
                          </div>
                          <div className="flex items-center gap-2">
                            {taxes.map((part) => (
                              <span key={part.label} className="figures text-ink">
                                {part.label} {rupees(part.amount)}
                              </span>
                            ))}
                          </div>
                        </li>
                      );
                    })}
                  </ul>
                )}
              </div>
            ))}
          </div>

          {/* Kept out of the numbers */}
          {keptOutLines.length > 0 && (
            <div className="rounded-xl border border-amber/35 bg-amber-soft/20 p-3 print:break-inside-avoid print:bg-white">
              <h3 className="text-xs font-semibold tracking-wide text-amber uppercase">
                {t("keptOutHeading")}
              </h3>
              <ul className="mt-2 divide-y divide-amber/20 text-xs">
                {keptOutLines.map((line, idx) => {
                  const taxes = nonZeroTaxParts(line);
                  return (
                    <li key={`${line.ref}-kept-${idx}`} className="flex flex-wrap items-baseline justify-between gap-2 py-1.5">
                      <div className="min-w-0 flex-1">
                        <span className="font-semibold text-ink">{stripInternalCodes(line.label)}</span>
                        {line.reason && stripInternalCodes(line.reason) && (
                          <span className="ml-1.5 text-ink-soft">· {stripInternalCodes(line.reason)}</span>
                        )}
                      </div>
                      <div className="flex items-center gap-2">
                        {taxes.map((part) => (
                          <span key={part.label} className="figures text-ink">
                            {part.label} {rupees(part.amount)}
                          </span>
                        ))}
                      </div>
                    </li>
                  );
                })}
              </ul>
            </div>
          )}
        </section>

        {/* 2. Credit Waiting (0457) */}
        {chase && chaseBill && chaseSupplier && (
          <section aria-labelledby="pack-waiting-heading" className="space-y-2 border-t border-paper-edge pt-4 print:break-inside-avoid">
            <h2 id="pack-waiting-heading" className="text-sm font-semibold tracking-wide text-ink-soft uppercase">
              {chaseClosed ? t("creditMovedHeading") : t("creditWaitingHeading")}
            </h2>
            <div className="flex flex-wrap items-start justify-between gap-3 rounded-xl border border-paper-edge bg-paper/45 p-3 print:bg-white">
              <div className="space-y-0.5 text-sm">
                <p className="font-semibold text-ink">
                  {t("chaseBillLine", { billNo: chaseBill.invoiceNumber, supplier: chaseSupplier.name })}
                </p>
                <p className="text-xs text-ink-soft">
                  {chaseClosed && chase.verifiedOn
                    ? t("chaseVerified", { date: d(chase.verifiedOn) })
                    : chaseSupplierSaid
                      ? t("chaseSupplierReplied", { date: d(chaseSupplierSaid.at) })
                      : chase.stage === "missed"
                        ? t("chaseMissed", { date: d(chase.fixBy) })
                        : t("chaseOpen", { date: d(chase.fixBy) })}
                </p>
              </div>
              <span className={cn("figures text-base font-bold", chaseClosed ? "text-settled" : "text-amber")}>
                {rupees(chase.amountAtStake)}
              </span>
            </div>
          </section>
        )}

        {/* 3. CA Decisions + 4. Held Items Still Open */}
        <div className="grid gap-4 border-t border-paper-edge pt-4 sm:grid-cols-2">
          <section aria-labelledby="pack-decisions-heading" className="space-y-2 print:break-inside-avoid">
            <h2 id="pack-decisions-heading" className="text-sm font-semibold tracking-wide text-ink-soft uppercase">
              {t("caDecisionsHeading")}
            </h2>
            {caDecisions.length === 0 ? (
              <p className="text-xs text-ink-soft">{t("noCaDecisions")}</p>
            ) : (
              <ul className="space-y-2">
                {caDecisions.map((dec) => (
                  <li key={dec.id} className="rounded-xl border border-paper-edge bg-paper/45 p-3 text-xs print:bg-white">
                    <p className="font-semibold text-ink">{dec.title}</p>
                    <p className="mt-0.5 font-medium text-settled">
                      {t("decisionMeta", {
                        option: dec.option,
                        name: dec.by,
                        date: dec.on,
                        time: dec.time || "—",
                      })}
                    </p>
                    {dec.note && <p className="mt-1 text-ink-soft">{dec.note}</p>}
                  </li>
                ))}
              </ul>
            )}
          </section>

          <section aria-labelledby="pack-held-heading" className="space-y-2 print:break-inside-avoid">
            <h2 id="pack-held-heading" className="text-sm font-semibold tracking-wide text-ink-soft uppercase">
              {t("heldItemsHeading")}
            </h2>
            {openHeldItems.length === 0 ? (
              <p className="text-xs text-settled">{t("noHeldItems")}</p>
            ) : (
              <ul className="space-y-2">
                {openHeldItems.map((item) => (
                  <li key={item.id} className="flex items-start justify-between gap-2 rounded-xl border border-amber/35 bg-amber-soft/25 p-3 text-xs print:bg-white">
                    <div>
                      <p className="font-semibold text-ink">{item.title}</p>
                      <p className="mt-0.5 text-amber">{item.status}</p>
                    </div>
                    <span className="figures shrink-0 font-semibold text-ink">{rupees(item.amount)}</span>
                  </li>
                ))}
              </ul>
            )}
          </section>
        </div>

        {/* 5. Sign-off & 6. Audit Status */}
        <section aria-labelledby="pack-signoff-heading" className="grid gap-3 border-t border-paper-edge pt-4 sm:grid-cols-2 print:break-inside-avoid">
          <div>
            <h2 id="pack-signoff-heading" className="text-xs font-semibold tracking-wide text-ink-soft uppercase">
              {t("signOffHeading")}
            </h2>
            <p className={cn("mt-1 text-sm font-semibold", activeSignOff ? "text-settled" : "text-ink-soft")}>
              {signOffText}
            </p>
          </div>
          <div>
            <h2 className="text-xs font-semibold tracking-wide text-ink-soft uppercase">
              {t("auditHeading")}
            </h2>
            {mockActive || !auditChainId ? (
              <p className="mt-1 text-xs text-ink-soft">{t("auditLiveOnly")}</p>
            ) : auditLoading ? (
              <p className="mt-1 text-xs text-ink-soft">{t("auditChecking")}</p>
            ) : auditResult ? (
              <p className="mt-1 flex flex-wrap items-center gap-2 text-xs">
                <span className={cn("font-semibold", auditResult.ok ? "text-settled" : "text-red-ink")}>
                  {auditResult.ok
                    ? t("auditOk", { events: auditResult.events })
                    : t("auditBroken", {
                        seq: auditResult.firstBreak?.seq ?? 0,
                        reason: auditResult.firstBreak?.reason ?? "unknown",
                      })}
                </span>
                <a
                  href={auditVerifyUrl(auditChainId)}
                  target="_blank"
                  rel="noopener noreferrer"
                  className="inline-flex items-center gap-1 text-ink underline decoration-ink/30 underline-offset-4 hover:decoration-ink"
                >
                  {t("auditLink")}
                  <ExternalLink className="size-3" aria-hidden="true" />
                </a>
              </p>
            ) : (
              <p className="mt-1 flex flex-wrap items-center gap-2 text-xs text-ink-soft">
                <span>{t("auditUnavailable")}</span>
                <a
                  href={auditVerifyUrl(auditChainId)}
                  target="_blank"
                  rel="noopener noreferrer"
                  className="inline-flex items-center gap-1 text-ink underline decoration-ink/30 underline-offset-4 hover:decoration-ink"
                >
                  {t("auditLink")}
                  <ExternalLink className="size-3" aria-hidden="true" />
                </a>
              </p>
            )}
          </div>
        </section>

        {/* Footer */}
        <footer className="border-t border-paper-edge pt-3 text-xs font-medium text-ink-soft">
          {t("footer")}
        </footer>
      </article>
    </div>
  );
}
