"use client";

import { useLocale, useTranslations } from "next-intl";
import { ChevronDown } from "lucide-react";
import { billById, caseById, supplierById, useStory } from "@/lib/story/repo";
import { calendarDate } from "@/lib/story/calendar";
import { CaseNotFound } from "./CaseNotFound";
import { formatStoryDate, pct, rupees } from "@/lib/story/format";
import { BillImage } from "./BillImage";

/**
 * O5: why ₹9,000 is stuck, in plain language: bill → line → the government's list → rule →
 * arithmetic. Section references sit under "For your CA" (decision 5, 10 Dec).
 */
export function WhyContent({ caseId, headingId }: { caseId: string; headingId?: string }) {
  const t = useTranslations("story.why");
  const tCommon = useTranslations("story.common");
  const locale = useLocale();
  const { story } = useStory();
  const { month } = story;
  const found = caseById(story, caseId);
  if (found?.kind !== "supplier_chase") return <CaseNotFound />;
  const chase = found;
  const bill = billById(story, chase.billId);
  const supplier = supplierById(story, chase.supplierId);
  const line = bill.lines[0];
  const d = (iso: string) => formatStoryDate(iso, locale, "day");

  const listOn = calendarDate(story, "gov_list");
  const checkedOn = calendarDate(story, "kaaval_check");
  const after2b = story.asOf >= listOn;
  const closed = chase.stage === "closed";

  const steps: { title: string; body: React.ReactNode }[] = [
    {
      title: t("step1Title"),
      body: (
        <>
          <p>
            {t("step1Body", {
              supplier: supplier.name,
              date: d(bill.invoiceDate),
              taxable: rupees(bill.taxable),
              gst: rupees(bill.igst),
            })}
          </p>
          <a href={bill.imageUrl} target="_blank" rel="noopener noreferrer" className="mt-2 block" aria-label={t("openBill")}>
            <BillImage src={bill.imageUrl} title={`${t("step1Title")} ${bill.invoiceNumber}`} height={150} />
          </a>
        </>
      ),
    },
    {
      title: t("step2Title"),
      body: (
        <p>
          {t("step2Body", {
            item: line.description,
            qty: line.quantity,
            unitPrice: rupees(line.unitPrice),
            taxable: rupees(line.taxable),
            rate: pct(line.igstRate),
            gst: rupees(line.igst),
          })}
        </p>
      ),
    },
    {
      title: t("step3Title"),
      body: closed ? (
        <>
          <p>{t("step3Present", { date: d(chase.verifiedOn!) })}</p>
          <p className="mt-1 text-sm text-ink-soft">{t("checkedAgainst", { source: t("source2b", { date: d(chase.verifiedOn!) }) })}</p>
        </>
      ) : (
        <>
          <p>
            {t("step3Missing", { date: d(checkedOn) })}
            {after2b && <> {t("step3Missing2B", { date: d(listOn) })}</>}
          </p>
          <p className="mt-1 text-sm text-ink-soft">
            {t("checkedAgainst", {
              source: after2b ? t("source2b", { date: d(listOn) }) : t("sourceIms", { date: d(checkedOn) }),
            })}
          </p>
        </>
      ),
    },
    { title: t("step4Title"), body: <p>{t("step4Body")}</p> },
    {
      title: t("step5Title"),
      body: (
        <div className="figures text-lg leading-relaxed">
          <p>
            {t("step5Now", { tax: rupees(month.taxCollected), credit: rupees(month.creditConfirmed), toPay: rupees(month.toPay) })}
          </p>
          <p className="text-settled">
            {t("step5IfFixed", {
              tax: rupees(month.taxCollected),
              creditIfFixed: rupees(month.creditIfFixed),
              toPayIfFixed: rupees(month.toPayIfFixed),
            })}
          </p>
        </div>
      ),
    },
  ];

  return (
    <div>
      <h2 id={headingId} className="text-xl font-semibold">
        {t("title", { amount: rupees(chase.amountAtStake) })}
      </h2>
      {/* A real sequence: each step leads to the next. */}
      <ol className="mt-3 space-y-4">
        {steps.map((s, i) => (
          <li key={s.title} className="grid grid-cols-[1.75rem_1fr] gap-x-2">
            <span className="figures text-xl leading-6 font-semibold text-brass" aria-hidden="true">
              {i + 1}
            </span>
            <div>
              <h3 className="font-semibold">{s.title}</h3>
              <div className="mt-0.5 text-[0.95rem] leading-relaxed">{s.body}</div>
            </div>
          </li>
        ))}
      </ol>

      <details className="group mt-5 border-t border-ink/15 pt-3">
        <summary className="flex cursor-pointer list-none items-center gap-1 text-sm font-medium text-ink-soft hover:text-ink">
          <ChevronDown className="size-4 transition-transform group-open:rotate-180" />
          {tCommon("forYourCa")}
        </summary>
        <p className="mt-2 text-xs text-ink-soft">{t("caIntro")}</p>
        <ul lang="en" className="mt-1 list-disc space-y-1 pl-5 text-sm">
          {chase.caNotes.map((n) => (
            <li key={n}>{n}</li>
          ))}
        </ul>
      </details>
    </div>
  );
}
