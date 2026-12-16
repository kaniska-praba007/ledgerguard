"use client";

import { useEffect, useState, ViewTransition } from "react";
import { useLocale, useTranslations } from "next-intl";
import { Phone } from "lucide-react";
import { StatusIcon, SupplierIcon } from "@/components/icons/vocab";
import {
  billById,
  caseById,
  caseHref,
  isChaseClosed,
  liveCallChosen,
  liveMessageStatus,
  personById,
  supplierById,
  supplierSaidEvent,
  useStory,
} from "@/lib/story/repo";
import { calendarDate } from "@/lib/story/calendar";
import { formatStoryDate, rupees } from "@/lib/story/format";
import { cn } from "cn";
import { AgentTraceSheet } from "./AgentTraceSheet";
import { CaseNotFound } from "./CaseNotFound";
import { ChaseTimeline } from "./ChaseTimeline";
import { CompareBars } from "./CompareBars";
import { CountdownRing } from "./CountdownRing";
import { Figure } from "./Figure";
import { KaavalSays } from "./KaavalSays";
import { SampleMark } from "./SampleMark";
import { SentCheck } from "./SentCheck";
import { Sheet } from "./Sheet";
import { StoryButton, StoryLink } from "./StoryButton";
import { WhyButton } from "./WhyDrawer";

/** Whole days from one ISO date to another (calendar arithmetic, not money). */
function daysBetween(from: string, to: string): number {
  return Math.round((Date.parse(`${to}T00:00:00Z`) - Date.parse(`${from}T00:00:00Z`)) / 86_400_000);
}

/** O3: the chase card. One bill, the ₹ at stake, the days left, and one tap (signature moment 1). */
export function ChaseScreen({ caseId }: { caseId: string }) {
  const t = useTranslations("story.chase");
  const tKhata = useTranslations("story.khata");
  const tSend = useTranslations("story.send");
  const tCommon = useTranslations("story.common");
  const locale = useLocale();
  const { story, state, acting, act, mockActive } = useStory();
  const { month } = story;
  const [callOpen, setCallOpen] = useState(false);
  const [traceOpen, setTraceOpen] = useState(false);
  // Opened from a Story mode link (?trace=1): keep the page usable so the tour's Next still works.
  const [traceFromLink, setTraceFromLink] = useState(false);
  useEffect(() => {
    if (typeof window !== "undefined" && new URLSearchParams(window.location.search).get("trace") === "1") {
      const id = window.setTimeout(() => {
        setTraceFromLink(true);
        setTraceOpen(true);
      }, 0);
      return () => window.clearTimeout(id);
    }
  }, []);
  const found = caseById(story, caseId);
  if (found?.kind !== "supplier_chase") return <CaseNotFound />;
  const chase = found;
  const bill = billById(story, chase.billId);
  const supplier = supplierById(story, chase.supplierId);
  const d = (iso: string, style: "weekday" | "day" = "weekday") => formatStoryDate(iso, locale, style);

  const amount = rupees(chase.amountAtStake);
  const round = chase.stage === "chase_now" ? 1 : 2;
  const msg = liveMessageStatus(story, state, chase.id, round, mockActive);
  const callChosen = liveCallChosen(story, state, chase.id, mockActive);
  const supplierSaid = supplierSaidEvent(chase);
  const closed = isChaseClosed(chase);
  const daysLeft = Math.max(0, daysBetween(story.asOf, chase.fixBy));
  // The window runs from the day Kaaval found it to the supplier's deadline.
  const windowDays = chase.stage === "chase_now" ? daysBetween(calendarDate(story, "kaaval_check"), chase.fixBy) : daysBetween(calendarDate(story, "supplier_cutoff"), chase.fixBy);

  const say = closed ? (
    <KaavalSays tone="good" actions={<StoryLink href={caseHref.closed(chase.id)} variant="secondary">{tKhata("act.seeHow")}</StoryLink>}>
      {tKhata("say.back", { amount, supplier: supplier.name })}
    </KaavalSays>
  ) : supplierSaid ? (
    <KaavalSays>
      {supplierSaid.note.toLowerCase().includes("wrong")
        ? t("say.supplierWrong", { date: d(chase.checkOn) })
        : t("say.supplierAdded", { date: d(chase.checkOn) })}
    </KaavalSays>
  ) : msg.sent ? (
    <KaavalSays>{t("say.sent", { date: d(chase.checkOn) })}</KaavalSays>
  ) : chase.stage === "chase_now" ? (
    <KaavalSays tone="alert">{t("say.now", { supplier: supplier.name, billNo: bill.invoiceNumber, date: d(chase.fixBy) })}</KaavalSays>
  ) : (
    <KaavalSays>{t("say.missed", { supplier: supplier.name, date: d(calendarDate(story, "supplier_cutoff"), "day") })}</KaavalSays>
  );

  return (
    <div className="mx-auto max-w-5xl pt-3 @3xl/app:grid @3xl/app:grid-cols-[minmax(0,1.1fr)_minmax(0,0.9fr)] @3xl/app:gap-10 @3xl/app:pt-6">
      <div className="space-y-4">
        {say}

        {/* The bill, as a torn slip pinned to the page; the same object as the khata chip. */}
        <ViewTransition name={`case-${chase.id}`} share="morph" default="none">
          <article data-tour="chase-card" className="relative mx-4 border border-ink/15 bg-white px-4 pt-5 pb-4 shadow-[0_1px_0_var(--paper-edge)] [mask-image:radial-gradient(circle_at_6px_0,transparent_4px,black_4.5px)] [mask-size:12px_100%] [mask-repeat:repeat-x] @3xl/app:mx-0">
            <div className="flex items-start justify-between gap-2">
              <div className="min-w-0">
                <p className="flex items-center gap-1.5 text-sm text-ink-soft">
                  <SupplierIcon className="size-4" />
                  <span className="truncate">{supplier.name}</span>
                </p>
                <h1 className="mt-0.5 text-xl font-semibold">{t("title", { billNo: bill.invoiceNumber })}</h1>
                <p className="text-sm text-ink-soft">
                  {t("billTotal", { date: d(bill.invoiceDate, "day"), total: rupees(bill.total) })}
                </p>
              </div>
              {story.business.sample && <SampleMark className="mt-1 shrink-0" />}
            </div>
            <div className="mt-3 flex items-center justify-between gap-3 border-t border-dashed border-ink/20 pt-3">
              <div>
                <p className={cn("flex flex-wrap items-center gap-2 text-sm", closed ? "text-settled" : "text-red-ink")}>
                  <span>{t("stuck")}</span>
                  <WhyButton caseId={chase.id} className="text-ink-soft" />
                  <button
                    type="button"
                    data-tour="agent-trace"
                    onClick={() => {
                      setTraceFromLink(false);
                      setTraceOpen(true);
                    }}
                    aria-haspopup="dialog"
                    className="inline-flex min-h-8 items-center gap-1 text-xs font-medium text-navy underline decoration-navy/35 underline-offset-4 hover:decoration-navy focus-visible:ring-2 focus-visible:ring-brass focus-visible:outline-none"
                  >
                    {tCommon("seeTrace")}
                  </button>
                </p>
                <Figure
                  id={`chase-${chase.id}`}
                  value={chase.amountAtStake}
                  className={cn("text-[2.6rem] leading-tight font-bold", closed ? "text-settled line-through decoration-2" : "text-red-ink")}
                />
              </div>
              {!closed && (
                <CountdownRing daysLeft={daysLeft} totalDays={windowDays} label={t("daysLeft", { days: daysLeft })} />
              )}
            </div>
          </article>
        </ViewTransition>

        {chase.stage === "chase_now" && (
          <section className="mx-4 @3xl/app:mx-0" aria-labelledby="compare-title">
            <h2 id="compare-title" className="mb-2 text-sm text-ink-soft">
              {t("compareTitle")}
            </h2>
            <CompareBars
              rows={[
                { id: "fixed", label: t("ifAdded", { date: d(chase.fixBy, "day") }), amount: month.toPayIfFixed, tone: "good" },
                { id: "not", label: t("ifNot"), amount: month.toPay, tone: "plain" },
              ]}
            />
          </section>
        )}

        {!closed && supplierSaid && (
          <p className="mx-4 flex flex-wrap items-center gap-2 rounded-lg border border-brass/30 bg-white px-3 py-2 text-sm text-ink @3xl/app:mx-0">
            <StatusIcon state="waiting" className="size-4 shrink-0" />
            <span>
              {supplierSaid.note.toLowerCase().includes("wrong")
                ? t("supplierSaidWrong", { date: d(supplierSaid.at, "day") })
                : t("supplierSaidAdded", { date: d(supplierSaid.at, "day") })}
            </span>
            <span className="rounded-sm border border-dashed border-ink/40 px-1 text-[0.7rem] text-ink-soft">
              {tCommon("simulated")}
            </span>
          </p>
        )}

        {!closed && (
          <div className="mx-4 space-y-3 @3xl/app:mx-0">
            {msg.approved && !msg.opened && (
              <p className="text-sm font-medium text-settled">
                {tSend("approvedBy", {
                  name: personById(story, msg.approved.by)?.name ?? msg.approved.by,
                  date: d(msg.approved.on, "day"),
                  time: msg.approved.time || "—",
                })}
              </p>
            )}
            {!msg.sent && (
              <div className="flex flex-wrap items-center gap-2">
                <StoryLink href={caseHref.send(chase.id, round)} className="min-h-12 px-5 text-base">
                  {msg.approved ? tSend("open") : round === 1 ? t("send") : t("second")}
                </StoryLink>
                <StoryButton variant="quiet" onClick={() => setCallOpen(true)}>
                  <Phone className="size-4" />
                  {t("call")}
                </StoryButton>
              </div>
            )}
            <SentCheck caseId={chase.id} round={round} />
          </div>
        )}
      </div>

      <ChaseTimeline chase={chase} compact className="mx-4 mt-6 @3xl/app:mx-0 @3xl/app:mt-0" />

      <Sheet open={callOpen} onClose={() => setCallOpen(false)} title={t("callTitle")}>
        <ol className="list-decimal space-y-2 pl-5 text-lg leading-relaxed">
          <li>{t("callLine1", { billNo: bill.invoiceNumber, date: d(bill.invoiceDate, "day"), total: rupees(bill.total) })}</li>
          <li>{t("callLine2", { deadline: d(chase.fixBy) })}</li>
          <li>{t("callLine3")}</li>
        </ol>
        {callChosen ? (
          <p className="mt-4 text-settled">{t("calledNote", { date: d(callChosen.on, "day"), time: callChosen.time })}</p>
        ) : (
          <StoryButton
            className="mt-4 min-h-12"
            disabled={acting}
            onClick={() => void act({ type: "call_chosen", caseId: chase.id })}
          >
            {t("called")}
          </StoryButton>
        )}
      </Sheet>
      <AgentTraceSheet
        open={traceOpen}
        modal={!traceFromLink}
        onClose={() => {
          setTraceOpen(false);
          setTraceFromLink(false);
        }}
        target={{ kind: "case", caseId: chase.id }}
      />
    </div>
  );
}
