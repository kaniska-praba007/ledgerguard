"use client";

import { useTranslations } from "next-intl";
import { Bell, BookOpen, Camera, Send } from "lucide-react";
import { Link, usePathname } from "@/i18n/navigation";
import { LanguageSwitcher } from "@/components/LanguageSwitcher";
import { SessionHeaderControls } from "@/components/session/SessionHeaderControls";
import { useSession } from "@/components/session/SessionProvider";
import { useRoleGuard } from "@/components/session/useRoleGuard";
import { useStoryStatus } from "@/lib/story/repo";
import { cn } from "cn";
import { ComplianceLine } from "./ComplianceLine";
import { HeaderDate } from "./HeaderDate";
import { LampGlyph } from "./LampGlyph";
import { MicButton } from "./MicButton";
import { MockGate } from "./MockGate";
import { MonthStrip } from "./MonthStrip";
import { KillSwitchBanner } from "./StoryStates";

/**
 * The owner's app. A phone fills the screen edge to edge; a tablet or laptop gets a wider
 * layout (container queries, so the demo's phone frame shows the phone layout too).
 */
export function OwnerShell({ children }: { children: React.ReactNode }) {
  const t = useTranslations("story.shell");
  const pathname = usePathname();
  const { mode } = useSession();
  const mockActive = mode === "mock";
  const { story, killSwitch } = useStoryStatus();
  useRoleGuard(["owner", "family"]);

  const nav = [
    { href: "/khata", label: t("navKhata"), icon: BookOpen, active: pathname.startsWith("/khata") || pathname.startsWith("/case") },
    { href: "/capture", label: t("navCapture"), icon: Camera, active: pathname.startsWith("/capture") },
  ];
  const desktopNav = [
    nav[0],
    { href: "/needs", label: t("navNeeds"), icon: Bell, active: pathname.startsWith("/needs") },
    nav[1],
    { href: "/connections", label: t("navConnections"), icon: Send, active: pathname.startsWith("/connections") },
  ];

  return (
    <div className="@container/app flex min-h-dvh flex-1 flex-col bg-paper text-ink">
      <ComplianceLine />
      {killSwitch && <KillSwitchBanner />}

      <header className="border-b border-paper-edge bg-paper">
        <div className="mx-auto flex max-w-6xl items-center gap-3 px-4 py-2">
          <LampGlyph className="size-7 shrink-0" />
          <div className="min-w-0 flex-1 leading-tight">
            <p className="truncate text-base font-semibold">{t("kaavalName")}</p>
            {story && (
              <p className="truncate text-xs text-ink-soft">
                {story.business.name}, {story.business.town}
              </p>
            )}
          </div>
          <nav className="no-print hidden items-center gap-1 @3xl/app:flex" aria-label={t("kaavalName")}>
            {desktopNav.map((n) => (
              <Link
                key={n.href}
                href={n.href}
                aria-current={n.active ? "page" : undefined}
                className={cn(
                  "inline-flex min-h-10 items-center gap-2 rounded-full px-3 text-sm font-medium outline-none focus-visible:ring-2 focus-visible:ring-brass",
                  n.active ? "bg-ink text-paper" : "text-ink-soft hover:bg-ink/5 hover:text-ink"
                )}
              >
                <n.icon className="size-4" />
                {n.label}
              </Link>
            ))}
            {mockActive && <MicButton variant="inline" />}
          </nav>
          <Link
            href="/connections"
            aria-label={t("navConnections")}
            title={t("navConnections")}
            className="no-print inline-flex min-h-11 min-w-11 items-center justify-center rounded-full text-ink-soft hover:bg-ink/5 hover:text-ink focus-visible:ring-2 focus-visible:ring-brass focus-visible:outline-none @3xl/app:hidden"
          >
            <Send className="size-4" aria-hidden="true" />
          </Link>
          <HeaderDate responsive className="shrink-0 text-sm text-ink-soft" />
          <SessionHeaderControls compact className="hidden @xl/app:flex" />
          <LanguageSwitcher className="no-print shrink-0" />
        </div>
        <div className="no-print mx-auto flex max-w-6xl items-center justify-between gap-2 border-t border-paper-edge/60 px-4 py-1 @xl/app:hidden">
          <SessionHeaderControls />
        </div>
      </header>

      {story && (
        <div className="no-print border-b border-paper-edge bg-white/40 px-3 pt-1 pb-2">
          <MonthStrip calendar={story.calendar} today={story.asOf} className="mx-auto max-w-3xl" />
        </div>
      )}

      <main className="mx-auto w-full max-w-6xl flex-1 pb-32 @3xl/app:px-6 @3xl/app:pb-16">
        <MockGate>{children}</MockGate>
      </main>

      <nav
        aria-label={t("kaavalName")}
        className="no-print sticky bottom-0 z-30 grid grid-cols-3 items-end border-t border-paper-edge bg-paper/95 px-2 pt-1 pb-[max(0.5rem,env(safe-area-inset-bottom))] backdrop-blur @3xl/app:hidden"
      >
        <OwnerNavLink {...nav[0]} />
        <div className="flex justify-center">{mockActive && <MicButton variant="fab" />}</div>
        <OwnerNavLink {...nav[1]} />
      </nav>
    </div>
  );
}

function OwnerNavLink({
  href,
  label,
  icon: Icon,
  active,
}: {
  href: string;
  label: string;
  icon: (p: { className?: string }) => React.ReactNode;
  active: boolean;
}) {
  return (
    <Link
      href={href}
      aria-current={active ? "page" : undefined}
      className={cn(
        "flex min-h-12 flex-col items-center justify-center gap-0.5 rounded-md py-1.5 text-xs font-medium outline-none focus-visible:ring-2 focus-visible:ring-brass",
        active ? "text-bahi" : "text-ink-soft hover:text-ink"
      )}
    >
      <Icon className="size-6" />
      {label}
    </Link>
  );
}
