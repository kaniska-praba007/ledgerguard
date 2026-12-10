"use client";

import { useTranslations } from "next-intl";
import { isMockActive } from "@/lib/env";

/** Story screens read offline fixtures until the API is wired; outside mock mode they say so. */
export function MockGate({ children }: { children: React.ReactNode }) {
  const t = useTranslations("story.shell");
  if (isMockActive()) return <>{children}</>;
  return (
    <div className="mx-auto max-w-md p-6 text-ink">
      <h1 className="text-lg font-semibold">{t("mockOnlyTitle")}</h1>
      <p className="mt-2 text-sm text-ink-soft">{t("mockOnlyBody")}</p>
    </div>
  );
}
