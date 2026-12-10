"use client";

import { useTranslations } from "next-intl";
import { Link } from "@/i18n/navigation";
import type { AppLocale } from "@/i18n/routing";
import { PASSPORT_ID } from "@/lib/mock/story/fixtures";
import { cn } from "cn";

export type Persona = "owner" | "munim" | "ca";

/** Each persona opens in their own language; the language switcher still works after that. */
const PERSONAS: { id: Persona; href: string; locale: AppLocale }[] = [
  { id: "owner", href: "/khata", locale: "ta" },
  { id: "munim", href: "/munim/uploads", locale: "ta" },
  { id: "ca", href: `/ca/passport/${PASSPORT_ID}`, locale: "en" },
];

export function PersonaSwitch({
  current,
  tone = "paper",
  showLabel = true,
}: {
  current: Persona;
  tone?: "paper" | "desk";
  showLabel?: boolean;
}) {
  const t = useTranslations("story.shell");
  return (
    <nav aria-label={t("personaLabel")} className="flex flex-wrap items-center gap-1 text-xs">
      {showLabel && (
        <span className={cn("mr-1", tone === "paper" ? "text-paper/70" : "text-ink-soft")}>{t("personaLabel")}</span>
      )}
      {PERSONAS.map((p) => {
        const active = p.id === current;
        return (
          <Link
            key={p.id}
            href={p.href}
            locale={p.locale}
            aria-current={active ? "page" : undefined}
            className={cn(
              "rounded-full px-2.5 py-1 font-medium transition-colors outline-none focus-visible:ring-2 focus-visible:ring-brass",
              tone === "paper"
                ? active
                  ? "bg-paper text-bahi"
                  : "text-paper/85 hover:bg-paper/15"
                : active
                  ? "bg-ink text-white"
                  : "text-ink-soft hover:bg-ink/5"
            )}
          >
            {t(`persona.${p.id}`)}
          </Link>
        );
      })}
    </nav>
  );
}
