"use client";

import { useMemo, useState } from "react";
import { useLocale, useTranslations } from "next-intl";
import { Check, CheckCircle2, FileText, FileUp, ReceiptText } from "lucide-react";
import { Link } from "@/i18n/navigation";
import { calendarDate } from "@/lib/story/calendar";
import { reconBillKind, uploadKindKey } from "@/lib/story/ca-display";
import { deriveBookkeeperDeskSummary } from "@/lib/story/bookkeeper-desk";
import { formatStoryDate, rupees } from "@/lib/story/format";
import {
  billById,
  messageStatus,
  personById,
  rateCases,
  stuckCase,
  supplierById,
  unknownCases,
  useStory,
} from "@/lib/story/repo";
import type { DataBadge, UploadRecord } from "@/lib/story/types";
import { cn } from "cn";
import { BookkeeperVoiceAssistant } from "./BookkeeperVoiceAssistant";
import { useKaavalFeedback } from "./KaavalFeedbackProvider";

type FindingKey =
  | "billsSet"
  | "billsRate"
  | "imsMissing"
  | "imsUnknown"
  | "nov2bCredit"
  | "nov2bMissing"
  | "dec2bPresent";

/** Which translated findings belong to which sample upload (figures from the fixtures). */
const FINDINGS: Record<string, { key: FindingKey; amount?: string }[]> = {
  "upload-bills-nov": [{ key: "billsSet" }, { key: "billsRate" }],
  "upload-ims-nov": [{ key: "imsMissing", amount: "9000.00" }],
  "upload-ims-nov-refresh": [{ key: "imsUnknown", amount: "7200.00" }],
  "upload-2b-nov": [
    { key: "nov2bCredit", amount: "59000.00" },
    { key: "nov2bMissing", amount: "9000.00" },
  ],
  "upload-2b-dec": [{ key: "dec2bPresent", amount: "9000.00" }],
};

interface LocalFile {
  name: string;
  size: number;
  sha256: string;
}

async function sha256Hex(file: File): Promise<string> {
  const digest = await crypto.subtle.digest("SHA-256", await file.arrayBuffer());
  return Array.from(new Uint8Array(digest), (b) => b.toString(16).padStart(2, "0")).join("");
}

/** M1: Lakshmi's redesigned Bookkeeper Desk — slim strip, grouped uploads, action queue, and Kaaval Voice & Insights. */
export function UploadsScreen() {
  const t = useTranslations("story.bookkeeper");
  const tShell = useTranslations("story.shell");
  const tCommon = useTranslations("story.common");
  const locale = useLocale();
  const { story, state, act, acting, killSwitch } = useStory();
  const feedback = useKaavalFeedback();
  const [files, setFiles] = useState<LocalFile[]>([]);

  const summary = useMemo(() => {
    const chaseCase = stuckCase(story);
    const rateCase = rateCases(story)[0];
    const gstinHeldBill =
      story.bills.find(
        (b) =>
          reconBillKind(b, {
            chaseBillId: chaseCase?.billId,
            rateBillId: rateCase?.billId,
            proposals: story.proposals,
          }) === "gstin_held"
      ) ?? null;
    const decidedFlagIds = new Set(Object.keys(state.caDecisions));
    return deriveBookkeeperDeskSummary(story, { killSwitch, gstinHeldBill, decidedFlagIds });
  }, [story, state.caDecisions, killSwitch]);

  const d = (iso: string, style: "weekday" | "day" = "day") => formatStoryDate(iso, locale, style);
  const month = (period: string) => formatStoryDate(`${period}-01`, locale, "month");
  const monthLabel = month(story.month.period);

  /** A name always comes with its role, so nobody has to guess who Lakshmi is. */
  const personName = (id?: string) => {
    const p = personById(story, id);
    return p ? tShell("nameWithRole", { name: p.name, role: tShell(`roles.${p.role}`) }) : "";
  };

  const onFiles = async (list: FileList | null) => {
    if (!list) return;
    const added = await Promise.all(
      Array.from(list).map(async (f) => ({ name: f.name, size: f.size, sha256: await sha256Hex(f) }))
    );
    setFiles((prev) => [...prev, ...added]);
    if (added[0]) feedback?.notifyPracticeUpload(added[0].name);
  };

  const chase = stuckCase(story);
  const rec = unknownCases(story)[0] ?? null;
  const chaseBill = chase ? billById(story, chase.billId) : undefined;
  const chaseSupplier = chase ? supplierById(story, chase.supplierId) : undefined;
  const chaseMsg = chase ? messageStatus(state, chase.id, 1) : {};
  const chaseStatus = !chase
    ? ""
    : chase.stage === "closed"
      ? t("chaseClosed", { date: d(chase.verifiedOn!) })
      : chase.stage === "missed"
        ? t("chaseMissed", { date: d(calendarDate(story, "supplier_cutoff")) })
        : chaseMsg.opened
          ? t("chaseOpened", { date: d(chaseMsg.opened.on) })
          : t("chaseNotYet", { date: d(chase.fixBy, "weekday") });

  const uploadedRows = story.uploads.filter((u) => !u.roadmap && !!u.at && story.asOf >= u.at);
  const upcomingRows = story.uploads.filter((u) => u.roadmap || !u.at || story.asOf < u.at);
  const queueTotal = 2 + (rec ? 1 : 0) + (summary.gstinHeldBill ? 1 : 0);

  return (
    <div className="space-y-4 text-sm">
      {/* Slim one-row summary & quick links strip */}
      <section
        aria-label={t("title", { client: story.business.name })}
        className="rounded-xl border border-slate-200 bg-white px-4 py-2.5 shadow-xs"
      >
        <div className="flex flex-col gap-2.5 xl:flex-row xl:items-center xl:justify-between xl:gap-3">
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
              {t("strip.asOf", { date: d(story.asOf) })}
            </p>
          </div>

          <div className="flex flex-wrap items-center gap-x-3 gap-y-1 border-y border-slate-100 py-1.5 text-xs xl:flex-nowrap xl:border-y-0 xl:py-0">
            <div className="whitespace-nowrap">
              <span className="text-ink-soft">{t("strip.statements")}: </span>
              <span className="figures font-semibold text-ink">
                {t("strip.statementsCount", {
                  uploaded: summary.uploadedStatements,
                  expected: summary.expectedStatements,
                })}
              </span>
            </div>
            <div className="whitespace-nowrap">
              <span className="text-ink-soft">{t("strip.billsChecked")}: </span>
              <span className="figures font-semibold text-ink">{summary.billsCount}</span>
            </div>
            <div className="whitespace-nowrap">
              <span className="text-ink-soft">{t("strip.held")}: </span>
              <span className="figures font-semibold text-ink">{summary.heldCount}</span>
            </div>
            <span
              className={cn(
                "inline-flex shrink-0 items-center whitespace-nowrap rounded-full border px-2.5 py-0.5 text-xs font-semibold tabular-nums",
                summary.needsBookkeeperCount > 0
                  ? "border-amber/40 bg-amber-soft/70 text-amber"
                  : "border-settled/35 bg-settled/10 text-settled"
              )}
            >
              {t("strip.needsYou", { count: summary.needsBookkeeperCount })}
            </span>
          </div>

          <div className="no-print flex flex-wrap items-center gap-2 xl:shrink-0">
            <Link
              href="/bills"
              className="inline-flex min-h-9 items-center gap-1.5 rounded-lg border border-slate-300 bg-white px-3 text-xs font-medium text-ink transition-colors hover:bg-slate-50 focus-visible:ring-2 focus-visible:ring-brass focus-visible:outline-none"
            >
              <ReceiptText className="size-3.5 text-navy" aria-hidden="true" />
              <span>{t("strip.viewBills")}</span>
            </Link>
            <Link
              href="/pack"
              className="inline-flex min-h-9 items-center gap-1.5 rounded-lg border border-slate-300 bg-white px-3 text-xs font-medium text-ink transition-colors hover:bg-slate-50 focus-visible:ring-2 focus-visible:ring-brass focus-visible:outline-none"
            >
              <FileText className="size-3.5 text-navy" aria-hidden="true" />
              <span>{t("strip.caPack")}</span>
            </Link>
          </div>
        </div>
      </section>

      {/* Main 2-column workspace: Uploads / Statements (left) + Action Queue + Ask Kaaval Voice & Insights (right) */}
      <div className="grid gap-4 lg:grid-cols-[minmax(0,1.35fr)_minmax(21rem,1fr)]">
        {/* Left: Monthly returns & uploaded files */}
        <section aria-labelledby="uploads-title" className="space-y-3">
          <div className="flex items-baseline justify-between gap-2">
            <h2 id="uploads-title" className="font-display text-base font-semibold text-navy">
              {t("sections.returnsHeading")}
            </h2>
            <span className="text-xs text-ink-soft tabular-nums">
              {t("strip.statementsCount", {
                uploaded: uploadedRows.length,
                expected: summary.expectedStatements,
              })}
            </span>
          </div>

          <ul className="space-y-2.5">
            {uploadedRows.map((u) => renderUploadCard(u, true))}
            {upcomingRows.map((u) => renderUploadCard(u, false))}
            {files.map((f) => (
              <li
                key={f.sha256 + f.name}
                className="flex flex-col justify-between gap-2 rounded-xl border border-slate-200 bg-white px-4 py-3 shadow-xs sm:flex-row sm:items-start"
              >
                <div className="min-w-0">
                  <p className="font-medium text-ink">{f.name}</p>
                  <p className="text-xs text-ink-soft">{t("addedNote")}</p>
                  <p className="mt-1 text-xs text-ink-soft">
                    {t("fingerprint")}: <span className="font-mono break-all">{f.sha256}</span>
                  </p>
                </div>
                <Badge badge="USER_UPLOADED" />
              </li>
            ))}
          </ul>

          <label className="flex cursor-pointer flex-col justify-between gap-3 rounded-xl border border-dashed border-slate-300 bg-white/80 px-4 py-3.5 transition-colors hover:bg-white focus-within:ring-2 focus-within:ring-brass sm:flex-row sm:items-center">
            <div className="min-w-0 space-y-0.5">
              <span className="flex items-center gap-2 text-sm font-medium text-ink">
                <FileUp className="size-4 text-navy" aria-hidden="true" />
                <span>{t("addTitle")}</span>
              </span>
              <span className="block text-xs text-ink-soft">{t("addHint")}</span>
            </div>
            <input type="file" multiple className="sr-only" onChange={(e) => onFiles(e.target.files)} />
            <span className="inline-flex min-h-9 shrink-0 items-center rounded-lg border border-slate-300 bg-white px-3 text-xs font-medium text-ink hover:bg-slate-50">
              {t("addButton")}
            </span>
          </label>
        </section>

        {/* Right: Bookkeeper Action Queue + Ask Kaaval Voice & Insights */}
        <aside className="space-y-4 self-start">
          <section
            aria-labelledby="todo-title"
            className="overflow-hidden rounded-xl border border-slate-200 bg-white shadow-xs"
          >
            <div className="border-b border-slate-200 bg-slate-50 px-4 py-2.5">
              <h2 id="todo-title" className="text-sm font-semibold text-ink">
                {t("sections.queueHeading", { count: queueTotal })}
              </h2>
            </div>

            <div className="divide-y divide-slate-200">
              {/* Group 1: Needs bookkeeper action */}
              <div>
                <p className="bg-slate-50/70 px-4 py-1.5 text-[0.68rem] font-semibold tracking-wide text-ink-soft uppercase">
                  {t("sections.needsActionLabel")}
                </p>
                <div className="divide-y divide-slate-100">
                  {rec && (
                    <div data-tour="portal-action" className="space-y-2 px-4 py-3 text-xs">
                      <p className="font-medium text-ink">{t("imsItem", { amount: rupees(rec.tax) })}</p>
                      {rec.decided && rec.decision ? (
                        <>
                          <p className="text-ink-soft">{t("imsOwnerSaid", { choice: rec.decision })}</p>
                          {rec.portalDone ? (
                            <p className="flex items-center gap-1 font-medium text-settled">
                              <Check className="size-4 shrink-0" aria-hidden="true" />
                              <span>
                                {t("imsDoneNote", {
                                  name: personName(rec.portalDone.by),
                                  date: d(rec.portalDone.on),
                                  time: rec.portalDone.time ?? "",
                                })}
                              </span>
                            </p>
                          ) : (
                            <div className="flex flex-wrap items-center justify-between gap-2 pt-0.5">
                              <span className="text-ink-soft">{t("imsPortal")}</span>
                              <button
                                type="button"
                                disabled={acting}
                                onClick={() => void act({ type: "portal_action_recorded", caseId: rec.id })}
                                className="inline-flex min-h-9 items-center rounded-lg bg-navy px-3 text-xs font-medium text-paper transition-colors hover:bg-navy/90 focus-visible:ring-2 focus-visible:ring-brass focus-visible:outline-none disabled:opacity-45"
                              >
                                {t("imsDone")}
                              </button>
                            </div>
                          )}
                        </>
                      ) : (
                        <p className="text-amber">
                          {rec.status === "deemed_accepted"
                            ? t("imsDeemed", { date: d(rec.deemedAcceptOn) })
                            : t("imsAwaiting", { date: d(rec.deemedAcceptOn, "weekday") })}
                        </p>
                      )}
                    </div>
                  )}

                  {summary.gstinHeldBill && (
                    <div className="px-4 py-3">
                      <div className="rounded-xl border border-amber/45 bg-amber-soft/35 p-3 text-xs">
                        <div className="flex items-baseline justify-between gap-2">
                          <span className="font-semibold text-ink">
                            {t("a117.title", {
                              billNo: summary.gstinHeldBill.invoiceNumber,
                              supplier: supplierById(story, summary.gstinHeldBill.supplierId).name,
                            })}
                          </span>
                          <span className="figures shrink-0 font-semibold text-ink">
                            {rupees(summary.gstinHeldBill.total)}
                          </span>
                        </div>
                        <div className="mt-1.5 flex flex-wrap gap-1.5">
                          <span className="rounded-sm border border-amber/40 bg-white px-1.5 py-0.5 text-[0.68rem] font-medium text-amber">
                            {t("a117.gstinFailed")}
                          </span>
                          <span className="rounded-sm border border-slate-300 bg-white px-1.5 py-0.5 text-[0.68rem] font-medium text-ink-soft">
                            {t("a117.bookkeeperConfirm")}
                          </span>
                        </div>
                        <p className="mt-1.5 text-ink-soft">{t("a117.hint")}</p>
                      </div>
                    </div>
                  )}

                  {!rec && !summary.gstinHeldBill && (
                    <p className="px-4 py-3 text-xs text-ink-soft">{t("sections.allClearDesk")}</p>
                  )}
                </div>
              </div>

              {/* Group 2: Tracking with owner or CA */}
              <div>
                <p className="bg-slate-50/70 px-4 py-1.5 text-[0.68rem] font-semibold tracking-wide text-ink-soft uppercase">
                  {t("sections.trackingLabel")}
                </p>
                <ul className="divide-y divide-slate-100 text-xs">
                  {chase && chaseBill && chaseSupplier && (
                    <li className="px-4 py-2.5">
                      <p className="font-medium text-ink">
                        {t("chaseItem", {
                          billNo: chaseBill.invoiceNumber,
                          supplier: chaseSupplier.name,
                          amount: rupees(chase.amountAtStake),
                        })}
                      </p>
                      <p className={cn("mt-0.5", chase.stage === "closed" ? "text-settled" : "text-ink-soft")}>
                        {chaseStatus}
                      </p>
                    </li>
                  )}
                  <li className="px-4 py-2.5">
                    <p className="text-ink-soft">{t("rateItem")}</p>
                  </li>
                </ul>
              </div>
            </div>
          </section>

          <BookkeeperVoiceAssistant />
        </aside>
      </div>
    </div>
  );

  function renderUploadCard(u: UploadRecord, done: boolean) {
    if (u.roadmap) {
      return (
        <li
          key={u.id}
          className="flex flex-col justify-between gap-2 rounded-xl border border-slate-200 bg-slate-50/60 px-4 py-3 text-ink-soft sm:flex-row sm:items-start"
        >
          <div className="min-w-0">
            <p className="font-medium text-ink">{t(`kinds.${u.kind}`)}</p>
            <p className="mt-0.5 text-xs">{t("comingSoonBody")}</p>
          </div>
          <span className="self-start rounded-full border border-slate-300 bg-white px-2.5 py-0.5 text-[0.7rem] font-medium text-ink-soft">
            {t("comingSoon")}
          </span>
        </li>
      );
    }

    return (
      <li
        key={u.id}
        className={cn(
          "rounded-xl border border-slate-200 px-4 py-3 shadow-xs",
          done ? "bg-white" : "bg-slate-50/70 text-ink-soft"
        )}
      >
        <div className="flex flex-wrap items-start justify-between gap-2 sm:flex-nowrap">
          <div className="min-w-0">
            <p className="font-medium text-ink">
              {t(`kinds.${uploadKindKey(u.kind)}`)}{" "}
              {u.period && (
                <span className="font-normal text-ink-soft">
                  {t("forMonth", { month: month(u.period) })}
                </span>
              )}
            </p>
            <p className="mt-0.5 text-xs text-ink-soft">
              {done
                ? t("uploadedBy", { date: d(u.at!), name: personName(u.by) })
                : t("expected", { date: d(u.at!, "weekday") })}
              {done && u.fileName && <span className="ml-2 font-mono">{u.fileName}</span>}
            </p>
          </div>

          <div className="flex shrink-0 items-center gap-1.5">
            {done ? (
              <span className="inline-flex items-center gap-1 rounded-full border border-settled/35 bg-settled/10 px-2.5 py-0.5 text-[0.7rem] font-semibold text-settled">
                <CheckCircle2 className="size-3" aria-hidden="true" />
                <span>{t("statuses.uploaded")}</span>
              </span>
            ) : (
              <span className="inline-flex items-center rounded-full border border-slate-300 bg-white px-2.5 py-0.5 text-[0.7rem] font-medium text-ink-soft">
                {t("statuses.upcoming")}
              </span>
            )}
            {done && u.badge && <Badge badge={u.badge} />}
          </div>
        </div>

        {done && (FINDINGS[u.id] ?? []).length > 0 && (
          <ul className="mt-2 list-disc space-y-0.5 pl-4 text-xs text-ink-soft">
            {(FINDINGS[u.id] ?? []).map((f) => (
              <li key={f.key}>{t(`findings.${f.key}`, { amount: f.amount ? rupees(f.amount) : "" })}</li>
            ))}
          </ul>
        )}
      </li>
    );
  }
}

function Badge({ badge }: { badge: DataBadge }) {
  const t = useTranslations("story.common");
  return (
    <span
      className={cn(
        "self-start rounded-sm border border-dashed px-1.5 py-0.5 text-[0.68rem] font-semibold",
        badge === "SAMPLE" ? "border-brass text-brass" : "border-stamp text-stamp"
      )}
    >
      {badge === "SAMPLE" ? t("sample") : t("userUploaded")}
    </span>
  );
}
