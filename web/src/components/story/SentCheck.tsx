"use client";

import { useState } from "react";
import { useLocale, useTranslations } from "next-intl";
import { StatusIcon } from "@/components/icons/vocab";
import { formatStoryDate } from "@/lib/story/format";
import { liveMessageStatus, useStory } from "@/lib/story/repo";
import { StoryButton } from "./StoryButton";

/**
 * After WhatsApp opens we can't see whether the message went, so we ask once: "Sent it?"
 * "Yes" is recorded with who and when; "Not yet" just puts the question away.
 */
export function SentCheck({ caseId, round }: { caseId: string; round: 1 | 2 }) {
  const t = useTranslations("story.send");
  const locale = useLocale();
  const { story, state, acting, act, mockActive } = useStory();
  const [later, setLater] = useState(false);
  const { opened, sent } = liveMessageStatus(story, state, caseId, round, mockActive);

  if (sent) {
    return (
      <p role="status" className="flex items-center gap-2 text-settled">
        <StatusIcon state="done" />
        {t("sentNote", { date: formatStoryDate(sent.on, locale, "day"), time: sent.time })}
      </p>
    );
  }
  if (!opened || later) return null;
  return (
    <div role="group" aria-label={t("sentQ")} className="pop-in rounded-lg border border-ink/15 bg-white p-3">
      <p className="font-semibold">{t("sentQ")}</p>
      <div className="mt-2 grid grid-cols-2 gap-2">
        <StoryButton
          className="min-h-12"
          disabled={acting}
          onClick={() => void act({ type: "message_sent", caseId, round })}
        >
          {t("sentYes")}
        </StoryButton>
        <StoryButton variant="secondary" className="min-h-12" disabled={acting} onClick={() => setLater(true)}>
          {t("sentNo")}
        </StoryButton>
      </div>
    </div>
  );
}
