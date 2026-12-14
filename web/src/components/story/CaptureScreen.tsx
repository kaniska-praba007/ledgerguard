"use client";

import { useState, ViewTransition } from "react";
import { useLocale, useTranslations } from "next-intl";
import { Camera, ChevronDown, Mic } from "lucide-react";
import { StatusIcon, SupplierIcon } from "@/components/icons/vocab";
import { isMockActive } from "@/lib/env";
import { voiceScriptFor } from "@/lib/mock/story/voice-scripts";
import type { Lang } from "@/lib/story/types";
import { billById, caseHref, liveCaptureSaved, liveMessageStatus, personByRole, rateCases, supplierById, useStory } from "@/lib/story/repo";
import { formatStoryDate, pct, rupees } from "@/lib/story/format";
import { cn } from "cn";
import { AgentTraceTrigger } from "./AgentTraceSheet";
import { BillImage } from "./BillImage";
import { useKaavalFeedback } from "./KaavalFeedbackProvider";
import { KaavalSays } from "./KaavalSays";
import { SentCheck } from "./SentCheck";
import { StoryButton, StoryLink, stickyActionsClass } from "./StoryButton";

/**
 * O2: capture read-back, and the rate-mismatch case built on it. Photo + voice become one bill;
 * nothing is saved until the owner says the reading is right. This bill (hosur-004) charges
 * cement at 28%; the rule pack says 18% but is still UNVERIFIED, and the screen says so.
 */
export function CaptureScreen({ billId, wantFor }: { billId?: string; wantFor?: string }) {
  if (wantFor) return <PhotoWanted />;
  return <ReadBack billId={billId} />;
}

function ReadBack({ billId }: { billId?: string }) {
  const t = useTranslations("story.capture");
  const tCommon = useTranslations("story.common");
  const locale = useLocale() as Lang;
  const { story, state, acting, act } = useStory();
  const bill = billById(story, billId ?? story.latestCapture?.billId ?? story.bills[0].id);
  const rateCase = rateCases(story).find((c) => c.billId === bill.id);
  const supplier = supplierById(story, bill.supplierId);
  const family = personByRole(story, "family");
  const line = bill.lines[0];
  const [fixing, setFixing] = useState(false);
  const [zoom, setZoom] = useState(false);
  const voice = isMockActive() ? voiceScriptFor("/capture", story) : null;
  const d = (iso: string) => formatStoryDate(iso, locale, "day");
  const saved = liveCaptureSaved(story, state);
  const asked = rateCase ? liveMessageStatus(story, state, rateCase.id, 1) : {};

  const say = asked.sent
    ? t("sayAsked")
    : saved && rateCase
      ? t("saySaved", { supplier: supplier.name })
      : t("say", { name: family?.name ?? "" });

  return (
    <div className="mx-auto max-w-2xl space-y-4 pt-3 @3xl/app:pt-6">
      <KaavalSays tone={rateCase && !saved ? "alert" : "calm"} pose="audit">{say}</KaavalSays>

      <ViewTransition name={`case-${rateCase?.id ?? bill.id}`} share="morph" default="none">
        <section className="mx-4 overflow-hidden border border-ink/15 bg-white" aria-labelledby="readback-title">
          {/* Bill says 28%, the rate list says 18%: the one thing to see first. */}
          {rateCase && (
            <div className="flex flex-wrap items-center gap-x-3 gap-y-1 border-b-2 border-amber/50 bg-amber-soft/55 px-4 py-2.5">
              <p className="figures text-lg font-bold text-amber">
                {t("flag", { printed: pct(rateCase.printedRate), rule: pct(rateCase.ruleRate) })}
              </p>
              {rateCase.rulePack.status !== "VERIFIED" && (
                <span className="rounded-sm border border-dashed border-amber/60 px-1.5 text-xs font-medium text-amber">{tCommon("unverified")}</span>
              )}
              <p className="w-full text-sm text-ink-soft">{t("heldNote")}</p>
            </div>
          )}

          <div className="grid grid-cols-[6.5rem_1fr] gap-3 p-3">
            <button
              type="button"
              onClick={() => setZoom(true)}
              aria-label={`${t("photoLabel")}: ${tCommon("zoom")}`}
              className="self-start outline-none focus-visible:ring-2 focus-visible:ring-brass"
            >
              <BillImage src={bill.imageUrl} title={`${bill.invoiceNumber} ${supplier.name}`} height={130} scale={0.3} />
            </button>
            <div className="min-w-0">
              <p className="flex items-center gap-1.5 text-sm text-ink-soft">
                <SupplierIcon className="size-4" />
                <span className="truncate">{supplier.name}</span>
              </p>
              <h1 id="readback-title" className="font-semibold">
                {t("itemValue", { item: line.description, qty: line.quantity })}
              </h1>
              <p className="text-sm text-ink-soft">
                {bill.invoiceNumber} · {d(bill.invoiceDate)}
              </p>
            </div>
          </div>

          <dl className="divide-y divide-ink/10 border-t border-ink/10">
            {[
              { label: t("taxable"), value: rupees(bill.taxable) },
              { label: t("gst"), value: t("gstValue", { amount: rupees(bill.igst), rate: pct(line.igstRate) }) },
              { label: t("total"), value: rupees(bill.total) },
            ].map((f) => (
              <div key={f.label} className="flex items-baseline justify-between gap-3 px-4 py-1.5">
                <dt className="text-sm text-ink-soft">{f.label}</dt>
                <dd className="figures text-lg">{f.value}</dd>
              </div>
            ))}
          </dl>
          <p className="flex items-center gap-1.5 px-4 pb-2 text-xs text-ink-soft">
            <Camera className="size-3.5" aria-hidden="true" />
            {t("fromPhoto")}
          </p>
        </section>
      </ViewTransition>

      {!saved ? (
        <div className={cn("space-y-2 px-4", stickyActionsClass)}>
          <div className="grid grid-cols-2 gap-2">
            <StoryButton className="min-h-12" disabled={acting} onClick={() => void act({ type: "capture_confirmed", billId: bill.id })}>
              {t("confirm")}
            </StoryButton>
            <StoryButton variant="secondary" className="min-h-12" aria-expanded={fixing} onClick={() => setFixing((f) => !f)}>
              {t("fix")}
            </StoryButton>
          </div>
          {fixing && <p className="pop-in text-sm text-ink-soft">{t("fixHelp", { name: family?.name ?? "" })}</p>}
        </div>
      ) : (
        <div className="mx-4 space-y-3">
          <p role="status" className="flex items-center gap-2 text-settled">
            <StatusIcon state="done" />
            {t("saved", { date: d(saved.on), time: saved.time })}
          </p>
          {rateCase && !asked.opened && !asked.sent && (
            <StoryLink href={caseHref.send(rateCase.id)} className="min-h-12 px-5">
              {t("ask", { supplier: supplier.name })}
            </StoryLink>
          )}
          {rateCase && asked.opened && <SentCheck caseId={rateCase.id} round={1} />}
          {rateCase && asked.sent && (
            <p className="flex items-center gap-2 text-ink-soft">
              <StatusIcon state="waiting" />
              {t("asked", { date: d(asked.sent.on) })}
            </p>
          )}
        </div>
      )}

      {voice && (
        <details className="group mx-4 border-t border-ink/15 pt-2">
          <summary className="flex min-h-9 cursor-pointer list-none items-center gap-1.5 text-sm text-ink-soft hover:text-ink">
            <ChevronDown className="size-4 transition-transform group-open:rotate-180" />
            <Mic className="size-4" />
            {t("voiceLabel")}
            <span className="rounded-sm border border-dashed border-current px-1 text-xs">{tCommon("simulated")}</span>
          </summary>
          <p lang={locale === "en" ? "en" : `${locale}-Latn`} className="mt-1 italic leading-relaxed">
            “{voice.transcript[locale]}”
          </p>
        </details>
      )}

      {rateCase && (
        <div className="mx-4 space-y-2 border-t border-ink/15 pt-2">
          <AgentTraceTrigger target={{ kind: "case", caseId: rateCase.id }} />
          <details className="group">
          <summary className="flex min-h-9 cursor-pointer list-none items-center gap-1 text-sm text-ink-soft hover:text-ink">
            <ChevronDown className="size-4 transition-transform group-open:rotate-180" />
            {tCommon("forYourCa")}
          </summary>
          <ul lang="en" className="mt-1 list-disc space-y-1 pl-5 text-sm">
            {rateCase.caNotes.map((n) => (
              <li key={n}>{n}</li>
            ))}
          </ul>
          </details>
        </div>
      )}

      {zoom && (
        <button
          type="button"
          onClick={() => setZoom(false)}
          aria-label={tCommon("close")}
          className="pop-in fixed inset-0 z-50 flex items-center justify-center bg-ink/70 p-4"
        >
          <BillImage src={bill.imageUrl} title={`${bill.invoiceNumber} ${supplier.name}`} height={560} scale={0.75} className={cn("w-full max-w-lg")} />
        </button>
      )}
    </div>
  );
}

/** "Yes, it's mine" on the tiles record: Kaaval asks for the bill's photo to match it. */
function PhotoWanted() {
  const t = useTranslations("story.capture.want");
  const tCommon = useTranslations("story.common");
  const feedback = useKaavalFeedback();
  const [picked, setPicked] = useState<string | null>(null);
  return (
    <div className="mx-auto max-w-2xl space-y-4 pt-3 @3xl/app:pt-6">
      <KaavalSays pose="audit">{picked ? t("got") : t("say")}</KaavalSays>
      <div className="mx-4 space-y-2">
        <label className="inline-flex min-h-14 cursor-pointer items-center gap-2 rounded-full bg-bahi px-6 text-lg font-medium text-white shadow-[0_2px_0_var(--bahi-deep)] focus-within:ring-2 focus-within:ring-brass">
          <Camera className="size-6" />
          {t("button")}
          <input
            type="file"
            accept="image/*"
            capture="environment"
            className="sr-only"
            onChange={(e) => {
              const name = e.target.files?.[0]?.name ?? null;
              setPicked(name);
              if (name) feedback?.notifyPracticeUpload(name);
            }}
          />
        </label>
        {picked && <p className="pop-in text-sm text-ink-soft">{picked}</p>}
        <p className="text-xs text-ink-soft">
          {t("note")} <span className="rounded-sm border border-dashed border-current px-1">{tCommon("simulated")}</span>
        </p>
      </div>
    </div>
  );
}
