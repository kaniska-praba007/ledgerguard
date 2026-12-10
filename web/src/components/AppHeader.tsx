"use client";

import { useTranslations } from "next-intl";
import { FileText, PlusCircle, ShieldCheck } from "lucide-react";
import { Link, usePathname } from "@/i18n/navigation";
import { Badge } from "@/components/ui/badge";
import { LanguageSwitcher } from "@/components/LanguageSwitcher";
import { PersonaSwitch } from "@/components/story/PersonaSwitch";
import { isMockActive } from "@/lib/env";
import { cn } from "cn";

export function AppHeader() {
  const t = useTranslations("app");
  const pathname = usePathname();
  const mockActive = isMockActive();

  const onBills = pathname === "/" || pathname.startsWith("/bills");
  const onUpload = pathname.startsWith("/upload");

  return (
    <header className="sticky top-0 z-30 border-b border-border bg-background/95 backdrop-blur">
      {/* Persistent compliance + mock indicator strip on every screen */}
      <div className="border-b border-amber-200/80 bg-amber-50/90 px-4 py-1.5">
        <div className="mx-auto flex max-w-5xl flex-wrap items-center justify-between gap-2">
          <div className="flex flex-wrap items-center gap-2">
            <Badge
              variant="outline"
              className="border-amber-300 bg-amber-100/80 text-amber-950 font-medium"
            >
              {t("complianceBadge")}
            </Badge>
            {mockActive && (
              <Badge
                variant="outline"
                className="border-sky-300 bg-sky-100 text-sky-900 font-semibold"
              >
                {t("mockBadge")}
              </Badge>
            )}
          </div>
          {mockActive ? (
            <PersonaSwitch current="munim" tone="desk" />
          ) : (
            <span className="hidden text-xs text-amber-900/80 sm:inline">
              {t("tagline")}
            </span>
          )}
        </div>
      </div>

      {/* Main navigation bar */}
      <div className="mx-auto flex max-w-5xl items-center justify-between gap-3 px-4 py-3">
        <Link href="/" className="flex items-center gap-2.5">
          <div className="flex size-9 items-center justify-center rounded-lg bg-primary text-primary-foreground">
            <ShieldCheck className="size-5" />
          </div>
          <div className="leading-tight">
            <div className="text-base font-semibold tracking-tight">
              {t("name")}
            </div>
            <div className="text-xs text-muted-foreground sm:hidden">
              {t("tagline")}
            </div>
          </div>
        </Link>

        <div className="flex items-center gap-2 sm:gap-3">
          <nav className="hidden items-center gap-1 sm:flex">
            <Link
              href="/"
              className={cn(
                "inline-flex items-center gap-1.5 rounded-lg px-3 py-1.5 text-sm font-medium transition-colors",
                onBills
                  ? "bg-primary/10 text-primary"
                  : "text-muted-foreground hover:bg-muted hover:text-foreground"
              )}
            >
              <FileText className="size-4" />
              {t("navBills")}
            </Link>
            <Link
              href="/upload"
              className={cn(
                "inline-flex items-center gap-1.5 rounded-lg px-3 py-1.5 text-sm font-medium transition-colors",
                onUpload
                  ? "bg-primary/10 text-primary"
                  : "text-muted-foreground hover:bg-muted hover:text-foreground"
              )}
            >
              <PlusCircle className="size-4" />
              {t("navUpload")}
            </Link>
          </nav>
          <LanguageSwitcher />
        </div>
      </div>

      {/* Mobile bottom-style quick switcher bar */}
      <nav className="grid grid-cols-2 border-t border-border bg-background sm:hidden">
        <Link
          href="/"
          className={cn(
            "flex items-center justify-center gap-1.5 py-2.5 text-sm font-medium transition-colors",
            onBills
              ? "border-b-2 border-primary text-primary"
              : "text-muted-foreground"
          )}
        >
          <FileText className="size-4" />
          {t("navBills")}
        </Link>
        <Link
          href="/upload"
          className={cn(
            "flex items-center justify-center gap-1.5 py-2.5 text-sm font-medium transition-colors",
            onUpload
              ? "border-b-2 border-primary text-primary"
              : "text-muted-foreground"
          )}
        >
          <PlusCircle className="size-4" />
          {t("navUpload")}
        </Link>
      </nav>
    </header>
  );
}
