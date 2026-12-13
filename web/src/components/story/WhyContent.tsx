"use client";

import { useState } from "react";
import { useLocale, useTranslations } from "next-intl";
import { ChevronDown } from "lucide-react";
import { CoinIcon, GovListIcon, StatusIcon, SupplierIcon, type StatusState } from "@/components/icons/vocab";
import { billById, caseById, isChaseClosed, supplierById, useStory } from "@/lib/story/repo";
import { calendarDate } from "@/lib/story/calendar";
import { formatStoryDate, rupees } from "@/lib/story/format";
import type { Money } from "@/lib/story/types";
import { cn } from "cn";
import { BillImage } from "./BillImage";
import { CaseNotFound } from "./CaseNotFound";
import { KaavalMascot } from "./KaavalMascot";

/**
 * O5: why ₹9,000 is stuck, as a chain the owner can follow by its icons: the supplier → the
 * government's list → his money. Then the sum as blocks, the bill, and what Kaaval does next.
 * Rule references sit under "For your CA"; nothing here states eligibility (AGENTS.md rule 6).
 */
export function WhyContent({ caseId, headingId, showTitle = true }: { caseId: string; headingId?: string; showTitle?: boolean }) {
  const t = useTranslations("story.why");
  const tCommon = useTranslations("story.common");
  const locale = useLocale();
  const { story } = useStory();
  const { month } = story;
  const [zoom, setZoom] = useState(false);
  const found = caseById(story, caseId);
  if (found?.kind !== "supplier_chase") return <CaseNotFound />;
  const chase = found;
  const bill = billById(story, chase.billId);
  const supplier = supplierById(story, chase.supplierId);
  const d = (iso: string, style: "weekday" | "day" = "day") => formatStoryDate(iso, locale, style);
  const amount = rupees(chase.amountAtStake);

  const listOn = calendarDate(story, "gov_list");
  const closed = isChaseClosed(chase);
  const listOut = story.asOf >= listOn;

  const chain: { key: string; Icon: typeof SupplierIcon; text: string; state: StatusState }[] = closed
    ? [
        { key: "supplier", Icon: SupplierIcon, text: t("supplierAdded", { supplier: supplier.name, date: d(chase.fixedOn!) }), state: "done" },
        { key: "gov", Icon: GovListIcon, text: t("govPresent", { date: d(chase.verifiedOn!) }), state: "done" },
        { key: "money", Icon: CoinIcon, text: t("moneyBack", { amount }), state: "done" },
      ]
    : [
        { key: "supplier", Icon: SupplierIcon, text: t("supplierMissing", { supplier: supplier.name, billNo: bill.invoiceNumber }), state: "failed" },
        {
          key: "gov",
          Icon: GovListIcon,
          text: listOut ? t("govMissing", { date: d(listOn) }) : t("govWaiting"),
          state: listOut ? "failed" : "waiting",
        },
        { key: "money", Icon: CoinIcon, text: t("moneyWaiting", { amount }), state: "waiting" },
      ];

  return (
    <div>
      {showTitle && (
        <h2 id={headingId} className="text-xl font-semibold">
          {t("title", { amount })}
        </h2>
      )}

      {/* The chain: each link causes the next. */}
      <ol className="mt-3">
        {chain.map((c, i) => (
          <li key={c.key} className="relative grid grid-cols-[2.5rem_1fr] items-center gap-3 pb-4 last:pb-0">
            {i < chain.length - 1 && <span aria-hidden="true" className="absolute top-10 bottom-0 left-[1.2rem] w-0.5 bg-ink/15" />}
            <span
              className={cn(
                "relative flex size-10 items-center justify-center rounded-full border-2 bg-paper",
                c.state === "done" && "border-settled text-settled",
                c.state === "failed" && "border-red-ink text-red-ink",
                c.state === "waiting" && "border-brass text-ink"
              )}
            >
              <c.Icon />
              <StatusIcon state={c.state} className="absolute -right-1.5 -bottom-1 size-4 ring-2 ring-paper" />
            </span>
            <span className="text-[1.02rem] leading-snug">{c.text}</span>
          </li>
        ))}
      </ol>

      {/* The sum, as blocks: what he pays now, and with the bill. */}
      <div className="mt-5 space-y-3">
        {sumRow({ label: t("now"), tax: month.taxCollected, credit: month.creditConfirmed, toPay: month.toPay })}
        {!closed &&
          sumRow({
            label: t("withBill", { billNo: bill.invoiceNumber }),
            tax: month.taxCollected,
            credit: month.creditIfFixed,
            toPay: month.toPayIfFixed,
            good: true,
          })}
      </div>

      {/* The bill itself. A tap shows it large enough to read. */}
      <button
        type="button"
        onClick={() => setZoom((z) => !z)}
        aria-expanded={zoom}
        className="mt-5 block w-full text-left outline-none focus-visible:ring-2 focus-visible:ring-brass"
      >
        <span className="mb-1 flex items-baseline justify-between text-sm text-ink-soft">
          {t("bill", { billNo: bill.invoiceNumber })}
          <span className="text-xs">{tCommon("zoom")}</span>
        </span>
        <BillImage
          src={bill.imageUrl}
          title={t("bill", { billNo: bill.invoiceNumber })}
          height={zoom ? 520 : 140}
          scale={zoom ? 0.8 : 0.42}
          className="transition-[height] duration-300"
        />
      </button>

      {!closed && (
        <p className="mt-5 flex items-start gap-2 border-l-4 border-brass bg-white/55 px-3 py-2">
          <KaavalMascot variant="audit" size="sm" className="mt-0.5 shrink-0" />
          {t("next", { date: d(chase.checkOn, "weekday") })}
        </p>
      )}

      <details className="group mt-5 border-t border-ink/15 pt-3">
        <summary className="flex min-h-9 cursor-pointer list-none items-center gap-1 text-sm font-medium text-ink-soft hover:text-ink">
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

  function sumRow({ label, tax, credit, toPay, good }: { label: string; tax: Money; credit: Money; toPay: Money; good?: boolean }) {
    return (
      <div>
        <p className={cn("mb-1 text-sm", good ? "text-settled" : "text-ink-soft")}>{label}</p>
        <div className="grid grid-cols-[1fr_auto_1fr_auto_1fr] items-center gap-1.5 text-center">
          <Block value={tax} caption={t("tax")} />
          <span className="figures text-xl text-ink-soft" aria-hidden="true">−</span>
          <Block value={credit} caption={t("credit")} />
          <span className="figures text-xl text-ink-soft" aria-hidden="true">=</span>
          <Block value={toPay} caption={t("toPay")} strong good={good} />
        </div>
      </div>
    );
  }
}

function Block({ value, caption, strong, good }: { value: Money; caption: string; strong?: boolean; good?: boolean }) {
  return (
    <span
      className={cn(
        "rounded-md border px-1 py-1.5",
        strong ? (good ? "border-settled bg-settled/10 text-settled" : "border-ink bg-white") : "border-ink/15 bg-white/60"
      )}
    >
      <span className={cn("figures block text-[1.05rem] leading-tight", strong && "font-bold")}>{rupees(value)}</span>
      <span className="block text-xs text-ink-soft">{caption}</span>
    </span>
  );
}
