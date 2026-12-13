"use client";

import { useTranslations } from "next-intl";
import { LogOut } from "lucide-react";
import { Link, usePathname, useRouter } from "@/i18n/navigation";
import { LanguageSwitcher } from "@/components/LanguageSwitcher";
import { useRoleGuard } from "@/components/session/useRoleGuard";
import { useStoryStatus } from "@/lib/story/repo";
import { signOut } from "@/lib/session/session";
import type { Role } from "@/lib/story/types";
import { cn } from "cn";
import { ComplianceLine } from "./ComplianceLine";
import { HeaderDate } from "./HeaderDate";
import { LampGlyph } from "./LampGlyph";
import { MockGate } from "./MockGate";
import { KillSwitchBanner } from "./StoryStates";

/** The bookkeeper's and CA's frame: dense, plain, same ink. Works on a phone, made for a laptop. */
export function DeskShell({ role, children }: { role: Extract<Role, "bookkeeper" | "ca">; children: React.ReactNode }) {
  const t = useTranslations("story.shell");
  const tApp = useTranslations("app");
  const pathname = usePathname();
  const router = useRouter();
  const { story, killSwitch } = useStoryStatus();
  const { me } = useRoleGuard([role]);

  const links =
    role === "bookkeeper"
      ? [
          { href: "/desk", label: t("navUploads") },
          { href: "/bills", label: t("navBills") },
        ]
      : [{ href: "/ca", label: t("navPassport") }];

  return (
    <div className="desk-paper flex min-h-dvh flex-1 flex-col text-ink">
      <ComplianceLine />
      {killSwitch && <KillSwitchBanner />}
      <header className="border-b border-slate-200 bg-white">
        <div className="mx-auto flex max-w-7xl flex-wrap items-center gap-x-4 gap-y-2 px-4 py-2.5">
          <div className="flex min-w-0 items-center gap-2">
            <LampGlyph className="size-5 shrink-0" />
            <span className="font-display text-lg font-semibold tracking-tight text-navy">{tApp("name")}</span>
            {story && (
              <span className="hidden truncate text-sm text-ink-soft sm:inline">
                {story.business.name} · <span className="font-mono text-xs tabular-nums">{story.business.gstin}</span>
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
          <div className="no-print ml-auto flex items-center gap-2">
            <HeaderDate className="text-sm text-ink-soft" />
            <LanguageSwitcher />
            {me && (
              <button
                type="button"
                onClick={() => {
                  signOut();
                  router.replace("/start");
                }}
                title={t("signOut")}
                className="inline-flex min-h-9 items-center gap-1.5 rounded-full border border-ink/20 px-3 text-sm hover:bg-ink/5"
              >
                <span className="max-sm:sr-only">{t("signedInAs", { name: me.name, role: t(`roles.${me.role}`) })}</span>
                <LogOut className="size-4" aria-label={t("signOut")} />
              </button>
            )}
          </div>
        </div>
      </header>
      <main className="mx-auto w-full max-w-7xl flex-1 px-4 pt-5 pb-16">
        <MockGate>{children}</MockGate>
      </main>
    </div>
  );
}
