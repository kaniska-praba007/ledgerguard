"use client";

import { useTranslations } from "next-intl";
import { KaavalSays } from "./KaavalSays";
import { StoryLink } from "./StoryButton";

/** A case id that isn't in this month's data: say so and offer the way home. No dead end. */
export function CaseNotFound() {
  const t = useTranslations("story.common");
  return (
    <div className="pt-3">
      <KaavalSays actions={<StoryLink href="/khata" variant="secondary">{t("backHome")}</StoryLink>}>{t("notFound")}</KaavalSays>
    </div>
  );
}
