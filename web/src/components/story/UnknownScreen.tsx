"use client";

import { useLocale, useTranslations } from "next-intl";
import { stampNow, updateStoryState } from "@/lib/mock/story/store";
import type { OwnerImsChoice } from "@/lib/story/types";
import { useStory } from "@/lib/story/use-story";
import { formatStoryDate, rupees } from "@/lib/story/format";
import { KaavalSays } from "./KaavalSays";
import { SampleMark } from "./SampleMark";
import { StoryButton } from "./StoryButton";

const DONE_KEY: Record<OwnerImsChoice, "doneReject" | "donePending" | "doneMine"> = {
  reject: "doneReject",
  pending: "donePending",
  mine: "doneMine",
};

/**
 * O4: a record on Ramesh's GSTIN that matches no bill, caught before the 14th, when silence
 * would count as acceptance (signature moment 2). The owner decides; Lakshmi acts on the portal.
 */
export function UnknownScreen() {
  const t = useTranslations("story.unknown");
  const tKhata = useTranslations("story.khata");
  const locale = useLocale();
  const { story, state } = useStory();
  const record = story.unknownRecord;
  const d = (iso: string, style: "weekday" | "day" = "weekday") => formatStoryDate(iso, locale, style);

  if (!record) {
    return (
      <div className="pt-3">
        <KaavalSays tone="good">{t("nothing")}</KaavalSays>
      </div>
    );
  }

  const choose = (choice: OwnerImsChoice) =>
    updateStoryState((s) => ({ unknownChoice: { ...stampNow("ramesh", s.date), choice } }));
  const decided = state.unknownChoice;

  return (
    <div className="space-y-4 pt-3">
      <KaavalSays tone={decided ? "calm" : "alert"}>{tKhata("say.unknown", { amount: rupees(record.tax) })}</KaavalSays>

      {/* The record as it sits on the GST system: someone else's bill, on Ramesh's number. */}
      <article className="mx-4 border-2 border-dashed border-red-ink/50 bg-white px-4 py-3">
        <div className="flex items-start justify-between gap-2">
          <h1 className="text-lg font-semibold">
            {t("recordTitle", { item: t("item"), tax: rupees(record.tax) })}
          </h1>
          <SampleMark className="mt-1 shrink-0" />
        </div>
        <p className="text-sm">{t("recordValue", { taxable: rupees(record.taxable) })}</p>
        <p className="mt-2 text-sm text-ink-soft">
          {t("from", { supplier: t("seller", { town: record.supplierTown }), gstin: record.supplierGstinMasked })}
        </p>
        <p className="mt-1 font-medium text-red-ink">{t("noBill")}</p>
        <p className="mt-2 text-xs text-ink-soft">{t("seenIn", { date: d(record.seenOn, "day") })}</p>
      </article>

      {!decided && (
        <p className="mx-4 text-[0.95rem]">
          {record.status === "deemed_accepted"
            ? t("deemed", { date: d(record.deemedAcceptOn, "day") })
            : t("deadline", { date: d(record.deemedAcceptOn) })}
        </p>
      )}

      {decided ? (
        <section role="status" className="mx-4 space-y-2 border-l-4 border-settled bg-white/55 px-4 py-3">
          <p>{t(DONE_KEY[decided.choice], { date: d(decided.on, "day"), time: decided.time })}</p>
          <p className="text-sm text-ink-soft">{t("portalNote")}</p>
          <StoryButton variant="quiet" className="-ml-2" onClick={() => updateStoryState(() => ({ unknownChoice: undefined }))}>
            {t("change")}
          </StoryButton>
        </section>
      ) : (
        <section className="mx-4 space-y-3">
          <p className="text-sm text-ink-soft">{t("recommend")}</p>
          <div className="flex flex-col gap-2">
            <StoryButton onClick={() => choose("reject")}>{t("reject")}</StoryButton>
            <StoryButton variant="secondary" onClick={() => choose("pending")}>{t("pending")}</StoryButton>
            <StoryButton variant="secondary" onClick={() => choose("mine")}>{t("mine")}</StoryButton>
          </div>
          <p className="text-xs text-ink-soft">{t("portalNote")}</p>
        </section>
      )}
    </div>
  );
}
