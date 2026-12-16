"use client";

import { useState } from "react";
import { useLocale, useTranslations } from "next-intl";
import { Activity, Bell, Camera, Home, Menu, Send, Users, X } from "lucide-react";
import { Link, usePathname } from "@/i18n/navigation";
import { LanguageSwitcher } from "@/components/LanguageSwitcher";
import { SessionHeaderControls } from "@/components/session/SessionHeaderControls";
import { useSession } from "@/components/session/SessionProvider";
import { useRoleGuard } from "@/components/session/useRoleGuard";
import { ENV } from "@/lib/env";
import { formatStoryDate } from "@/lib/story/format";
import { needsForRole, useStoryStatus } from "@/lib/story/repo";
import { cn } from "cn";
import { ComplianceLine } from "./ComplianceLine";
import { HeaderDate } from "./HeaderDate";
import { AskKaavalDock } from "./KaavalAssistant";
import { KaavalMascot } from "./KaavalMascot";
import { MicButton } from "./MicButton";
import { LiveSnapshotBoundary } from "./LiveSnapshotBoundary";
import { MonthStrip } from "./MonthStrip";
import { KillSwitchBanner } from "./StoryStates";

/**
 * The owner's app. A phone fills the screen edge to edge; a tablet or laptop gets a wider
 * layout (container queries, so the demo's phone frame shows the phone layout too).
 */
export function OwnerShell({ children }: { children: React.ReactNode }) {
  const t = useTranslations("story.shell");
  const locale = useLocale();
  const pathname = usePathname();
  const { mode } = useSession();
  const mockActive = mode === "mock";
  const { story, me, killSwitch } = useStoryStatus();
  const [menuOpen, setMenuOpen] = useState(false);
  useRoleGuard(["owner", "family"]);

  const pendingCount = story ? needsForRole(story, me?.role).length : 0;
  const monthLabel = story ? formatStoryDate(`${story.month.period}-01`, locale, "month") : "";

  const mobileTabs = [
    {
      href: "/khata",
      label: t("navHome"),
      icon: Home,
      active: pathname === "/" || pathname.startsWith("/khata") || pathname.startsWith("/case"),
      badge: 0,
    },
    {
      href: "/needs",
      label: t("navNeeds"),
      icon: Bell,
      active: pathname.startsWith("/needs"),
      badge: pendingCount,
    },
    {
      href: "/activity",
      label: t("navActivity"),
      icon: Activity,
      active: pathname.startsWith("/activity"),
      badge: 0,
    },
    {
      href: "/capture",
      label: t("navCapture"),
      icon: Camera,
      active: pathname.startsWith("/capture"),
      badge: 0,
    },
  ];

  const desktopNav = [
    ...mobileTabs,
    {
      href: "/connections",
      label: t("navConnections"),
      icon: Send,
      active: pathname.startsWith("/connections"),
      badge: 0,
    },
  ];

  return (
    <div className="@container/app flex min-h-dvh flex-1 flex-col bg-paper text-ink">
      <ComplianceLine />
      {killSwitch && <KillSwitchBanner />}

      <header className="relative z-30 border-b border-paper-edge bg-surface/95 backdrop-blur">
        <div className="mx-auto flex max-w-7xl flex-wrap items-center justify-between gap-x-2 gap-y-1.5 px-3 py-2 @3xl/app:px-5">
          <div className="flex shrink-0 items-center gap-2">
            <Link href="/khata" className="flex items-center gap-2 outline-none focus-visible:ring-2 focus-visible:ring-brass">
              <KaavalMascot variant="head" className="size-7 shrink-0" />
              <div className="leading-tight">
                <p className="font-display whitespace-nowrap text-[0.95rem] font-semibold tracking-tight text-navy @3xl/app:text-base">
                  {t("kaavalName")}
                </p>
                {story && (
                  <p className="hidden whitespace-nowrap text-xs text-ink-soft @6xl/app:block">
                    {story.business.name}, {story.business.town}
                  </p>
                )}
              </div>
            </Link>
          </div>

          <nav className="no-print hidden items-center gap-0.5 @3xl/app:flex" aria-label={t("kaavalName")}>
            {desktopNav.map((n) => (
              <Link
                key={n.href}
                href={n.href}
                aria-current={n.active ? "page" : undefined}
                className={cn(
                  "inline-flex min-h-9 items-center gap-1.5 rounded-full px-2.5 text-xs font-medium whitespace-nowrap outline-none @6xl/app:px-3 @6xl/app:text-sm focus-visible:ring-2 focus-visible:ring-brass",
                  n.active ? "bg-navy text-paper" : "text-ink-soft hover:bg-navy/5 hover:text-ink"
                )}
              >
                <n.icon className="size-4 shrink-0" />
                <span>{n.label}</span>
                {n.badge > 0 && (
                  <span
                    className={cn(
                      "rounded-full px-1.5 py-0.5 text-[0.7rem] font-semibold tabular-nums",
                      n.active ? "bg-brass text-navy" : "bg-amber-soft text-amber"
                    )}
                  >
                    {n.badge}
                  </span>
                )}
              </Link>
            ))}
            {ENV.voiceEnabled && mockActive && <MicButton variant="inline" className="ml-1" />}
          </nav>

          <div className="no-print flex shrink-0 items-center gap-1.5">
            <HeaderDate responsive className="text-xs font-medium text-ink-soft sm:text-sm" />
            <SessionHeaderControls compact className="hidden @xl/app:flex" />
            <LanguageSwitcher className="shrink-0" />
            <button
              type="button"
              onClick={() => setMenuOpen((v) => !v)}
              aria-expanded={menuOpen}
              aria-label={t("menu")}
              className="inline-flex min-h-10 min-w-10 items-center justify-center rounded-full text-ink-soft hover:bg-navy/5 hover:text-ink focus-visible:ring-2 focus-visible:ring-brass focus-visible:outline-none @3xl/app:hidden"
            >
              {menuOpen ? <X className="size-4" aria-hidden="true" /> : <Menu className="size-4" aria-hidden="true" />}
            </button>
          </div>
        </div>

        {/* Mobile business identity + session bar: full shop name, mode chip, Leave session */}
        <div className="mx-auto flex max-w-6xl flex-wrap items-center justify-between gap-2 border-t border-paper-edge/60 px-3 py-1.5 text-xs text-ink-soft @3xl/app:hidden">
          {story ? (
            <p className="font-medium leading-snug text-ink">
              {story.business.name}, {story.business.town}
              <span className="ml-2 rounded-full bg-paper px-2 py-0.5 font-normal text-ink-soft">{monthLabel}</span>
            </p>
          ) : (
            <span />
          )}
          <SessionHeaderControls className="@xl/app:hidden" />
        </div>

        {menuOpen && (
          <div className="no-print border-t border-paper-edge bg-surface px-3 py-2 @3xl/app:hidden">
            <div className="flex flex-wrap gap-2">
              <Link
                href="/connections"
                onClick={() => setMenuOpen(false)}
                className="inline-flex min-h-10 items-center gap-1.5 rounded-lg border border-paper-edge bg-paper px-3 text-sm font-medium text-ink"
              >
                <Send className="size-4" aria-hidden="true" />
                {t("navConnections")}
              </Link>
              <Link
                href="/start"
                onClick={() => setMenuOpen(false)}
                className="inline-flex min-h-10 items-center gap-1.5 rounded-lg border border-paper-edge bg-paper px-3 text-sm font-medium text-ink"
              >
                <Users className="size-4" aria-hidden="true" />
                {t("switchRole")}
              </Link>
            </div>
          </div>
        )}
      </header>

      {story && (
        <div data-tour="month-strip" className="no-print border-b border-paper-edge bg-surface/65 px-3 pt-1 pb-2">
          <MonthStrip calendar={story.calendar} today={story.asOf} className="mx-auto max-w-3xl" />
        </div>
      )}

      <main className="mx-auto w-full max-w-6xl flex-1 pb-24 @3xl/app:px-6 @3xl/app:pb-16">
        <LiveSnapshotBoundary>{children}</LiveSnapshotBoundary>
      </main>

      <AskKaavalDock />

      <nav
        aria-label={t("kaavalName")}
        className="no-print sticky bottom-0 z-30 grid grid-cols-4 border-t border-paper-edge bg-surface/95 px-1.5 pt-1 pb-[max(0.5rem,env(safe-area-inset-bottom))] backdrop-blur @3xl/app:hidden"
      >
        {mobileTabs.map((tab) => (
          <OwnerNavLink key={tab.href} {...tab} />
        ))}
      </nav>
    </div>
  );
}

function OwnerNavLink({
  href,
  label,
  icon: Icon,
  active,
  badge = 0,
}: {
  href: string;
  label: string;
  icon: (p: { className?: string }) => React.ReactNode;
  active: boolean;
  badge?: number;
}) {
  return (
    <Link
      href={href}
      aria-current={active ? "page" : undefined}
      className={cn(
        "relative flex min-h-12 flex-col items-center justify-center gap-0.5 rounded-lg px-1 py-1.5 text-[0.72rem] leading-tight font-medium outline-none focus-visible:ring-2 focus-visible:ring-brass",
        active ? "bg-bahi/8 text-bahi font-semibold" : "text-ink-soft hover:text-ink"
      )}
    >
      <span className="relative">
        <Icon className="size-5" />
        {badge > 0 && (
          <span className="absolute -top-1.5 -right-2.5 flex min-w-4 items-center justify-center rounded-full bg-bahi px-1 text-[0.625rem] leading-4 font-bold text-white tabular-nums">
            {badge}
          </span>
        )}
      </span>
      <span className="text-center">{label}</span>
    </Link>
  );
}
