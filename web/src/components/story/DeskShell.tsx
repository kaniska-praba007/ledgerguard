"use client";

import { useLocale, useTranslations } from "next-intl";
import { Link, usePathname } from "@/i18n/navigation";
import { LanguageSwitcher } from "@/components/LanguageSwitcher";
import { isMockActive } from "@/lib/env";
import { PASSPORT_ID } from "@/lib/mock/story/fixtures";
import { useStory } from "@/lib/story/use-story";
import { formatStoryDate } from "@/lib/story/format";
import { cn } from "cn";
import { DemoControl } from "./DemoControl";
import { LampGlyph } from "./LampGlyph";
import { MockGate } from "./MockGate";
import { PersonaSwitch, type Persona } from "./PersonaSwitch";

/** Desktop frame for the munim's and CA's screens: plain, dense, same ink. */
export function DeskShell({ persona, children }: { persona: Exclude<Persona, "owner">; children: React.ReactNode }) {
  const t = useTranslations("story.shell");
  const tApp = useTranslations("app");
  const tCommon = useTranslations("story.common");
  const locale = useLocale();
  const pathname = usePathname();
  const { story } = useStory();

  const links =
    persona === "munim"
      ? [
          { href: "/munim/uploads", label: t("navUploads") },
          { href: "/", label: t("navBills") },
        ]
      : [{ href: `/ca/passport/${PASSPORT_ID}`, label: t("navPassport") }];

  return (
    <div className="flex min-h-dvh flex-1 flex-col bg-[#fbfcfa] text-ink">
      <div className="no-print bg-bahi-deep px-4 py-1 text-[0.72rem] text-paper">
        <div className="mx-auto flex max-w-7xl flex-wrap items-center gap-x-2">
          <span className="font-medium">{tApp("complianceBadge")}</span>
          <span className="rounded-sm border border-dashed border-paper/60 px-1">{tCommon("sampleData")}</span>
        </div>
      </div>
      <header className="border-b border-ink/10 bg-white">
        <div className="mx-auto flex max-w-7xl flex-wrap items-center justify-between gap-3 px-4 py-2.5">
          <div className="flex items-center gap-5">
            <div className="flex items-center gap-2">
              <LampGlyph className="size-5" />
              <span className="font-semibold">LedgerGuard</span>
              <span className="text-sm text-ink-soft">
                {story.business.name} · {story.business.gstin}
              </span>
            </div>
            <nav className="flex gap-1 text-sm">
              {links.map((l) => {
                const active = l.href === "/" ? pathname === "/" : pathname.startsWith(l.href);
                return (
                  <Link
                    key={l.href}
                    href={l.href}
                    aria-current={active ? "page" : undefined}
                    className={cn(
                      "rounded px-2 py-1",
                      active ? "bg-ink/8 font-medium text-ink" : "text-ink-soft hover:text-ink"
                    )}
                  >
                    {l.label}
                  </Link>
                );
              })}
            </nav>
          </div>
          <div className="no-print flex flex-wrap items-center gap-3">
            <span className="text-sm tabular-nums text-ink-soft">
              {formatStoryDate(story.asOf, locale, "weekday")}
            </span>
            <PersonaSwitch current={persona} tone="desk" />
            <LanguageSwitcher />
          </div>
        </div>
      </header>
      <main className="mx-auto w-full max-w-7xl flex-1 px-4 pt-5 pb-16">
        <MockGate>{children}</MockGate>
      </main>
      {isMockActive() && <DemoControl className="right-4 bottom-4 items-end" />}
    </div>
  );
}
