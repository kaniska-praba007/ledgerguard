"use client";

import { useLocale, useTranslations } from "next-intl";
import { billById, caseById, caseHref, useStory } from "@/lib/story/repo";
import { formatStoryDate, rupees } from "@/lib/story/format";
import { CaseNotFound } from "./CaseNotFound";
import { KaavalSays } from "./KaavalSays";
import { SampleMark } from "./SampleMark";
import { StoryLink } from "./StoryButton";
import { WhyButton } from "./WhyDrawer";

/** O7: "₹9,000 credit is back ✓", proven from the government's own record (signature moment 5). */
export function ClosedScreen({ caseId }: { caseId: string }) {
  const t = useTranslations("story.closed");
  const locale = useLocale();
  const { story } = useStory();
  const found = caseById(story, caseId);
  if (found?.kind !== "supplier_chase") return <CaseNotFound />;
  const chase = found;
  const bill = billById(story, chase.billId);
  const amount = rupees(chase.amountAtStake);
  const d = (iso: string, style: "weekday" | "day" = "day") => formatStoryDate(iso, locale, style);

  if (chase.stage !== "closed") {
    return (
      <div className="space-y-3 pt-3">
        <KaavalSays actions={<StoryLink href={caseHref.open(chase.id)} variant="secondary">{t("seeBill")}</StoryLink>}>
          {t("notYet", { billNo: bill.invoiceNumber })} {t("nextCheck", { date: d(chase.checkOn, "weekday") })}
        </KaavalSays>
      </div>
    );
  }

  return (
    <div className="mx-auto max-w-2xl pt-6">
      <section className="px-5 text-center" aria-labelledby="closed-headline">
        <svg viewBox="0 0 40 40" className="mx-auto size-16 text-settled" aria-hidden="true">
          <circle cx="20" cy="20" r="18" fill="none" stroke="currentColor" strokeWidth="2" opacity="0.25" />
          <path d="M11 21l6 6 13-14" fill="none" stroke="currentColor" strokeWidth="3.5" strokeLinecap="round" strokeLinejoin="round" className="draw-check" />
        </svg>
        <h1 id="closed-headline" className="mt-2 text-3xl leading-tight font-bold text-settled tabular-nums">
          {t("headline", { amount })}
        </h1>
        <p className="mt-2 text-lg">{t("sub", { amount })}</p>
      </section>

      <p className="mx-6 mt-5 border-y border-ink/15 py-3 text-center text-[1.05rem]">
        {t("historyLine", { chased: d(chase.chasedOn), fixed: d(chase.fixedOn!), verified: d(chase.verifiedOn!) })}
      </p>

      <section className="mx-4 mt-6 space-y-2 border-l-4 border-settled bg-white/55 px-4 py-3 text-[0.95rem]">
        <p>
          {t("proof", { date: d(chase.verifiedOn!), billNo: bill.invoiceNumber, amount })} <SampleMark />
        </p>
        <p className="text-ink-soft">{t("claimIn", { date: d(chase.claimReturnDue, "weekday") })}</p>
        <WhyButton caseId={chase.id} className="-ml-2 text-ink-soft" />
      </section>
    </div>
  );
}
