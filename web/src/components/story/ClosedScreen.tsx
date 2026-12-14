"use client";

import { useLocale, useTranslations } from "next-intl";
import { GovListIcon } from "@/components/icons/vocab";
import { billById, caseById, caseHref, isChaseClosed, supplierById, useStory } from "@/lib/story/repo";
import { formatStoryDate, rupees } from "@/lib/story/format";
import { AgentTraceTrigger } from "./AgentTraceSheet";
import { CaseNotFound } from "./CaseNotFound";
import { ChaseTimeline } from "./ChaseTimeline";
import { KaavalMascot } from "./KaavalMascot";
import { KaavalSays } from "./KaavalSays";
import { SampleMark } from "./SampleMark";
import { StoryLink } from "./StoryButton";
import { WhyButton } from "./WhyDrawer";

/**
 * O7: until the government's record shows the bill, this is the case's timeline. On that day
 * it becomes "₹9,000 credit is back ✓" (signature moment 5), with the history underneath.
 */
export function ClosedScreen({ caseId }: { caseId: string }) {
  const t = useTranslations("story.closed");
  const tKhata = useTranslations("story.khata");
  const locale = useLocale();
  const { story } = useStory();
  const found = caseById(story, caseId);
  if (found?.kind !== "supplier_chase") return <CaseNotFound />;
  const chase = found;
  const bill = billById(story, chase.billId);
  const supplier = supplierById(story, chase.supplierId);
  const amount = rupees(chase.amountAtStake);
  const d = (iso: string, style: "weekday" | "day" = "day") => formatStoryDate(iso, locale, style);

  if (!isChaseClosed(chase)) {
    return (
      <div className="mx-auto max-w-2xl space-y-5 pt-3 @3xl/app:pt-6">
        <KaavalSays tone="alert" pose="watch" actions={<StoryLink href={caseHref.open(chase.id)} variant="secondary">{tKhata("chips.bill", { billNo: bill.invoiceNumber, supplier: supplier.name })}</StoryLink>}>
          {t("notYet", { date: d(chase.checkOn, "weekday") })}
        </KaavalSays>
        <ChaseTimeline chase={chase} compact className="mx-4" />
      </div>
    );
  }

  return (
    <div className="mx-auto max-w-2xl pt-6 @3xl/app:pt-10">
      <section data-tour="closed-headline" className="px-5 text-center" aria-labelledby="closed-headline">
        <KaavalMascot variant="verified" size="lg" className="mx-auto mb-3" />
        {/* The ✓ of the headline draws itself; it is the only tick on the screen. */}
        <h1 id="closed-headline" className="text-[1.75rem] leading-tight font-bold text-balance text-settled">
          {t("headline", { amount })}{" "}
          <svg viewBox="0 0 40 40" className="inline-block size-10 -translate-y-1 align-middle" role="img" aria-label="✓">
            <circle cx="20" cy="20" r="18" fill="currentColor" opacity="0.12" />
            <path d="M11 21l6 6 13-14" fill="none" stroke="currentColor" strokeWidth="4" strokeLinecap="round" strokeLinejoin="round" className="draw-check" />
          </svg>
        </h1>
        <p className="mt-3 text-lg">
          {t("sub", { amount })}
        </p>
      </section>

      <details className="mx-6 mt-8">
        <summary className="cursor-pointer text-sm text-ink-soft underline underline-offset-4">{t("how")}</summary>
        <ChaseTimeline chase={chase} showTitle={false} className="mt-3" />
      </details>

      <p className="mx-6 mt-6 flex flex-wrap items-center gap-2 border-t border-ink/15 pt-4 text-sm text-ink-soft">
        <GovListIcon className="size-4" />
        {t("proof", { date: d(chase.verifiedOn!) })}
        {story.business.sample && <SampleMark />}
        <WhyButton caseId={chase.id} />
        <AgentTraceTrigger target={{ kind: "case", caseId: chase.id }} className="text-xs" />
      </p>

      <p className="mx-6 mt-6">
        <StoryLink href="/khata" variant="secondary">{t("back")}</StoryLink>
      </p>
    </div>
  );
}
