"use client";

import { useTranslations } from "next-intl";
import { Users } from "lucide-react";
import { Link, usePathname } from "@/i18n/navigation";
import { LanguageSwitcher } from "@/components/LanguageSwitcher";
import { SessionHeaderControls } from "@/components/session/SessionHeaderControls";
import { useRoleGuard } from "@/components/session/useRoleGuard";
import { useStoryStatus } from "@/lib/story/repo";
import type { Role } from "@/lib/story/types";
import { cn } from "cn";
import { ComplianceLine } from "./ComplianceLine";
import { HeaderDate } from "./HeaderDate";
import { KaavalMascot, MascotSurface } from "./KaavalMascot";
import { LiveSnapshotBoundary } from "./LiveSnapshotBoundary";
import { KillSwitchBanner } from "./StoryStates";

/** The bookkeeper's and CA's frame: dense, plain, same ink. Works on a phone, made for a laptop. */
export function DeskShell({
  role,
  guardRole = true,
  children,
}: {
  role: Extract<Role, "bookkeeper" | "ca">;
  guardRole?: boolean;
  children: React.ReactNode;
}) {
  const t = useTranslations("story.shell");
  const tApp = useTranslations("app");
  const pathname = usePathname();
  const { story, me: statusMe, killSwitch } = useStoryStatus();
  const { me: guardedMe } = useRoleGuard([role], guardRole);
  const me = guardRole ? guardedMe : statusMe;

  const isOwner = me?.role === "owner" || me?.role === "family";
  const links =
    role === "bookkeeper"
      ? [
          { href: isOwner ? "/upload" : "/desk", label: t("navUploads") },
          { href: "/bills", label: t("navBills") },
        ]
      : [{ href: "/ca", label: t("navPassport") }];

  return (
    <MascotSurface mode="head-only">
    <div className="desk-paper flex min-h-dvh flex-1 flex-col text-ink">
      <ComplianceLine />
      {killSwitch && <KillSwitchBanner />}
      <header className="relative z-30 border-b border-slate-200 bg-white">
        <div className="mx-auto flex max-w-7xl flex-wrap items-center gap-x-4 gap-y-2 px-4 py-2.5">
          <div className="flex min-w-0 max-w-full flex-wrap items-center gap-x-2 gap-y-0.5">
            <KaavalMascot variant="head" className="size-5 shrink-0" />
            <span className="font-display shrink-0 text-lg font-semibold tracking-tight text-navy">{tApp("name")}</span>
            {story && (
              <span className="min-w-0 truncate text-xs text-ink-soft sm:text-sm">
                {story.business.name}
                <span className="hidden sm:inline">
                  {" "}· <span className="font-mono text-xs tabular-nums">{story.business.gstin}</span>
                </span>
              </span>
            )}
          </div>
          <nav className="flex gap-1 text-sm">
            {links.map((l) => {
              const active = pathname === l.href || pathname.startsWith(`${l.href}/`);
              return (
                <Link
                  key={l.href}
                  href={l.href}
                  aria-current={active ? "page" : undefined}
                  className={cn(
                    "inline-flex min-h-9 items-center rounded-md px-3 whitespace-nowrap",
                    active ? "bg-navy font-medium text-paper" : "text-ink-soft hover:bg-slate-100 hover:text-ink"
                  )}
                >
                  {l.label}
                </Link>
              );
            })}
          </nav>
          <div className="no-print ml-auto flex flex-wrap items-center gap-2">
            <HeaderDate className="text-sm text-ink-soft" />
            <SessionHeaderControls compact />
            <LanguageSwitcher />
            {me && (
              <Link
                href="/start"
                title={t("signedInAs", { name: me.name, role: t(`roles.${me.role}`) })}
                className="inline-flex min-h-9 items-center gap-1.5 rounded-full border border-ink/20 px-2.5 text-xs hover:bg-ink/5 sm:px-3 sm:text-sm"
              >
                <span className="hidden sm:inline">{t("signedInAs", { name: me.name, role: t(`roles.${me.role}`) })}</span>
                <span className="font-medium sm:hidden">{me.name}</span>
                <Users className="size-4 shrink-0" aria-hidden="true" />
              </Link>
            )}
          </div>
        </div>
      </header>
      <main className="mx-auto w-full max-w-7xl flex-1 px-4 pt-5 pb-16">
        <LiveSnapshotBoundary>{children}</LiveSnapshotBoundary>
      </main>
    </div>
    </MascotSurface>
  );
}
