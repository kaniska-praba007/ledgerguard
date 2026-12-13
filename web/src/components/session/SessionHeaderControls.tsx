"use client";

import { useTranslations } from "next-intl";
import { LogOut } from "lucide-react";
import { useSession } from "@/components/session/SessionProvider";
import { cn } from "cn";

/**
 * Displays the current session mode chip ("Prototype" / "Sample shop") and a clean
 * "Leave session" action that clears sessionStorage and returns to /[locale].
 */
export function SessionHeaderControls({
  compact = false,
  className,
}: {
  compact?: boolean;
  className?: string;
}) {
  const t = useTranslations("story.session");
  const { hydrated, mode, leaveSession } = useSession();

  const chipLabel =
    mode === "mock"
      ? t("modePrototype")
      : mode === "sample"
        ? t("modeSample")
        : t("modeOwn");

  return (
    <div className={cn("no-print flex items-center gap-1.5", className)}>
      <span
        data-session-mode={hydrated ? mode : "loading"}
        className={cn(
          "inline-flex items-center rounded-full border px-2 py-0.5 text-[0.7rem] font-semibold whitespace-nowrap",
          mode === "mock"
            ? "border-brass/60 bg-brass-soft/60 text-ink"
            : "border-settled/45 bg-settled/10 text-settled"
        )}
      >
        {chipLabel}
      </span>
      <button
        type="button"
        onClick={leaveSession}
        title={t("leaveSession")}
        aria-label={t("leaveSession")}
        className="inline-flex min-h-9 items-center gap-1 rounded-full border border-ink/20 bg-white/80 px-2.5 text-xs font-medium text-ink hover:bg-white focus-visible:ring-2 focus-visible:ring-brass focus-visible:outline-none"
      >
        <LogOut className="size-3.5 shrink-0" aria-hidden="true" />
        <span className={cn(compact && "max-sm:sr-only")}>{t("leaveSession")}</span>
      </button>
    </div>
  );
}
