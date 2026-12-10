"use client";

import { useLocale, useTranslations } from "next-intl";
import { BookOpen, Camera } from "lucide-react";
import { Link, usePathname } from "@/i18n/navigation";
import { LanguageSwitcher } from "@/components/LanguageSwitcher";
import { isMockActive } from "@/lib/env";
import { useStory } from "@/lib/story/use-story";
import { formatStoryDate } from "@/lib/story/format";
import { cn } from "cn";
import { DemoControl } from "./DemoControl";
import { MicButton } from "./MicButton";
import { MockGate } from "./MockGate";
import { PersonaSwitch } from "./PersonaSwitch";

/**
 * The owner's phone: one khata page lying on the bahi-khata's red cloth.
 * On a phone the page fills the screen; on a laptop the cloth shows around it.
 */
export function OwnerShell({ children }: { children: React.ReactNode }) {
  const t = useTranslations("story.shell");
  const tApp = useTranslations("app");
  const tCommon = useTranslations("story.common");
  const locale = useLocale();
  const pathname = usePathname();
  const { story } = useStory();

  return (
    <div className="bahi-cloth flex min-h-dvh flex-1 justify-center">
      <div className="flex w-full max-w-[28rem] flex-col bg-paper text-ink shadow-[0_0_0_1px_var(--bahi-deep),0_20px_60px_-20px_rgb(0_0_0/0.6)]">
        {/* Always visible: what this is and isn't (AGENTS.md non-negotiable 4). */}
        <div className="no-print bg-bahi-deep px-3 pt-1.5 pb-2 text-paper">
          <p className="flex flex-wrap items-center gap-x-2 text-[0.7rem] leading-5">
            <span className="font-medium">{tApp("complianceBadge")}</span>
            <span className="rounded-sm border border-dashed border-paper/60 px-1">
              {tCommon("sampleData")}
            </span>
          </p>
          <div className="mt-1.5 flex flex-wrap items-center justify-between gap-2">
            <PersonaSwitch current="owner" showLabel={false} />
            <LanguageSwitcher className="border-paper/25 bg-paper/10 [&_button]:text-paper/80 [&_button[aria-pressed=true]]:bg-paper [&_button[aria-pressed=true]]:text-bahi" />
          </div>
        </div>

        <header className="flex items-end justify-between gap-3 border-b border-paper-edge px-4 pt-3 pb-2">
          <div className="flex items-center gap-2">
            <div className="leading-tight">
              <p className="text-base font-semibold">{t("kaavalName")}</p>
              <p className="text-xs text-ink-soft">
                {story.business.name}, {story.business.town}
              </p>
            </div>
          </div>
          <p className="text-base text-ink-soft" aria-live="polite">
            {formatStoryDate(story.asOf, locale, "weekday")}
          </p>
        </header>

        <main className="flex-1 pb-28">
          <MockGate>{children}</MockGate>
        </main>

        <nav className="no-print sticky bottom-0 grid grid-cols-3 items-center border-t border-paper-edge bg-paper/95 px-2 pt-1 pb-[max(0.5rem,env(safe-area-inset-bottom))] backdrop-blur">
          <OwnerNavLink href="/khata" active={pathname.startsWith("/khata")} icon={<BookOpen className="size-5" />}>
            {t("navKhata")}
          </OwnerNavLink>
          <div className="flex justify-center">
            {isMockActive() && <MicButton />}
          </div>
          <OwnerNavLink href="/capture" active={pathname.startsWith("/capture")} icon={<Camera className="size-5" />}>
            {t("navCapture")}
          </OwnerNavLink>
        </nav>
      </div>
      {isMockActive() && <DemoControl className="bottom-24 left-3" />}
    </div>
  );
}

function OwnerNavLink({
  href,
  active,
  icon,
  children,
}: {
  href: string;
  active: boolean;
  icon: React.ReactNode;
  children: React.ReactNode;
}) {
  return (
    <Link
      href={href}
      aria-current={active ? "page" : undefined}
      className={cn(
        "flex flex-col items-center gap-0.5 rounded-md py-1.5 text-xs font-medium outline-none focus-visible:ring-2 focus-visible:ring-brass",
        active ? "text-bahi" : "text-ink-soft hover:text-ink"
      )}
    >
      {icon}
      {children}
    </Link>
  );
}
