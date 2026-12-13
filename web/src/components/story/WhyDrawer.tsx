"use client";

import { useState } from "react";
import { useTranslations } from "next-intl";
import { HelpCircle } from "lucide-react";
import { caseById, useStory } from "@/lib/story/repo";
import { rupees } from "@/lib/story/format";
import { cn } from "cn";
import { KaavalSheet } from "./KaavalSheet";
import { WhyContent } from "./WhyContent";

/** "Why?" on any number: opens the evidence chain as a bottom sheet over the current screen. */
export function WhyButton({ caseId, className, label }: { caseId: string; className?: string; label?: string }) {
  const t = useTranslations("story.common");
  const tWhy = useTranslations("story.why");
  const { story } = useStory();
  const [open, setOpen] = useState(false);
  const found = caseById(story, caseId);
  const amount = found && "amountAtStake" in found ? rupees(found.amountAtStake) : "";

  return (
    <>
      <button
        type="button"
        onClick={() => setOpen(true)}
        aria-haspopup="dialog"
        className={cn(
          "inline-flex min-h-8 items-center gap-1 rounded-full px-2 text-sm underline decoration-current/40 underline-offset-4 outline-none hover:decoration-current focus-visible:ring-2 focus-visible:ring-brass",
          className
        )}
      >
        <HelpCircle className="size-3.5" />
        {label ?? t("why")}
      </button>
      <KaavalSheet open={open} onClose={() => setOpen(false)} title={tWhy("title", { amount })} pose="audit">
        <WhyContent caseId={caseId} showTitle={false} />
      </KaavalSheet>
    </>
  );
}
