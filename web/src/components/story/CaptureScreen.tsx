"use client";

import { useState } from "react";
import { useLocale, useTranslations } from "next-intl";
import { Check, ChevronDown, Mic } from "lucide-react";
import { voiceScriptFor } from "@/lib/mock/story/voice-scripts";
import type { Lang } from "@/lib/story/types";
import { act, billById, rateCases, supplierById, useStory } from "@/lib/story/repo";
import { formatStoryDate, pct, rupees } from "@/lib/story/format";
import { BillImage } from "./BillImage";
import { KaavalSays } from "./KaavalSays";
import { StoryButton } from "./StoryButton";

/**
 * O2: capture read-back. Photo + voice become one bill; nothing is saved until the owner taps ✓.
 * Amounts come from the photo only. This bill (hosur-004) charges cement at the old 28%.
 */
export function CaptureScreen({ billId }: { billId?: string }) {
  const t = useTranslations("story.capture");
  const tCommon = useTranslations("story.common");
  const locale = useLocale() as Lang;
  const { story, state } = useStory();
  const bill = billById(story, billId ?? story.latestCapture?.billId ?? story.bills[0].id);
  const rateCase = rateCases(story).find((c) => c.billId === bill.id);
  const supplier = supplierById(story, bill.supplierId);
  const line = bill.lines[0];
  const [fixing, setFixing] = useState(false);
  const voice = voiceScriptFor("/capture", story);
  const d = (iso: string) => formatStoryDate(iso, locale, "day");
  const saved = state.captureConfirmed;

  const fields: { label: string; value: string; figure?: boolean }[] = [
    { label: t("supplier"), value: `${supplier.name}, ${supplier.city}` },
    { label: t("item"), value: t("itemValue", { item: line.description, qty: line.quantity }) },
    { label: t("billDate"), value: d(bill.invoiceDate) },
    { label: t("taxable"), value: rupees(bill.taxable), figure: true },
    { label: t("gst"), value: t("gstValue", { amount: rupees(bill.igst), rate: pct(line.igstRate) }), figure: true },
    { label: t("total"), value: rupees(bill.total), figure: true },
  ];

  return (
    <div className="mx-auto max-w-2xl space-y-4 pt-3 @3xl/app:pt-6">
      <KaavalSays>{t("kaaval")}</KaavalSays>

      <div className="mx-4 grid grid-cols-[7rem_1fr] gap-3">
        <div>
          <p className="mb-1 text-xs text-ink-soft">{t("photoLabel")}</p>
          <a href={bill.imageUrl} target="_blank" rel="noopener noreferrer">
            <BillImage src={bill.imageUrl} title={`${bill.invoiceNumber} ${supplier.name}`} height={150} />
          </a>
        </div>
        <div>
          <p className="mb-1 flex items-center gap-1 text-xs text-ink-soft">
            <Mic className="size-3" />
            {t("voiceLabel")}
            <span className="rounded-sm border border-dashed border-current px-1">{tCommon("simulated")}</span>
          </p>
          {voice && (
            <p lang={locale === "en" ? "en" : `${locale}-Latn`} className="italic leading-relaxed">
              “{voice.transcript[locale]}”
            </p>
          )}
        </div>
      </div>

      {/* The read-back card: what Kaaval understood, field by field. */}
      <section className="mx-4 border border-ink/15 bg-white" aria-labelledby="readback-title">
        <h1 id="readback-title" className="border-b border-ink/10 px-4 py-2 font-semibold">
          {t("readbackTitle")}
        </h1>
        <dl className="divide-y divide-ink/10">
          {fields.map((f) => (
            <div key={f.label} className="flex items-baseline justify-between gap-3 px-4 py-1.5">
              <dt className="text-sm text-ink-soft">{f.label}</dt>
              <dd className={f.figure ? "figures text-xl" : "text-right"}>{f.value}</dd>
            </div>
          ))}
        </dl>
        <p className="px-4 pt-1 pb-2 text-xs text-ink-soft">{t("amountsNote")}</p>

        {/* Bill says 28%, rule says 18%: held, not counted. */}
        {rateCase && (
        <div className="border-t-2 border-red-ink/60 bg-red-ink/5 px-4 py-3">
          <p className="font-semibold text-red-ink">
            {t("flagTitle", { printed: pct(rateCase.printedRate), rule: pct(rateCase.ruleRate) })}
          </p>
          <p className="mt-1 text-[0.95rem]">
            {t("flagBody", { rule: pct(rateCase.ruleRate), date: formatStoryDate(rateCase.rulePack.effectiveFrom, locale, "full"), supplier: supplier.name })}
          </p>
          <details className="group mt-2">
            <summary className="flex cursor-pointer list-none items-center gap-1 text-sm text-ink-soft hover:text-ink">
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
      </section>

      {saved ? (
        <p role="status" className="mx-4 flex gap-2 border-l-4 border-settled bg-white/55 px-4 py-3">
          <Check className="mt-0.5 size-5 shrink-0 text-settled" />
          <span>
            {t("saved", { date: d(saved.on), time: saved.time })}{" "}
            <span className="text-sm text-ink-soft">{t("originalKept")}</span>
          </span>
        </p>
      ) : (
        <div className="mx-4 space-y-2">
          <div className="flex flex-wrap gap-2">
            <StoryButton onClick={() => act({ type: "capture_confirmed", billId: bill.id })}>
              {t("confirm")}
            </StoryButton>
            <StoryButton variant="secondary" aria-expanded={fixing} onClick={() => setFixing((f) => !f)}>
              {t("fix")}
            </StoryButton>
          </div>
          {fixing && <p className="text-sm text-ink-soft">{t("fixHelp")}</p>}
        </div>
      )}
    </div>
  );
}
