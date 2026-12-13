"use client";

import { useTranslations } from "next-intl";
import { X } from "lucide-react";
import { Link } from "@/i18n/navigation";
import { StatusIcon, type StatusState } from "@/components/icons/vocab";
import { cn } from "cn";
import { KaavalMascot } from "./KaavalMascot";

export interface KaavalToastItem {
  id: string;
  state: StatusState;
  message: string;
  isError?: boolean;
  activityHref?: string;
}

/**
 * Single non-blocking Kaaval toast: head avatar + state + message + optional action link.
 * Auto-dismisses after 5s for non-errors; errors persist. Uses aria-live and fade-only
 * reduced motion. Never uses window.alert/confirm.
 */
export function KaavalToast({
  toast,
  onDismiss,
}: {
  toast: KaavalToastItem | null;
  onDismiss: () => void;
}) {
  const tCommon = useTranslations("story.common");
  const tAgent = useTranslations("story.agent");

  if (!toast) return null;

  return (
    <div className="no-print pointer-events-none fixed inset-x-0 bottom-20 z-40 flex justify-center px-3 sm:inset-x-auto sm:right-5 sm:bottom-5 sm:justify-end">
      <div
        role={toast.isError ? "alert" : "status"}
        aria-live={toast.isError ? "assertive" : "polite"}
        className={cn(
          "toast-enter pointer-events-auto flex w-full max-w-sm items-start gap-3 rounded-2xl border bg-surface px-3.5 py-3 text-ink shadow-lg",
          toast.isError ? "border-bahi/45" : "border-paper-edge"
        )}
      >
        <span className="relative mt-0.5 shrink-0">
          <KaavalMascot variant="head" size="sm" />
          <StatusIcon
            state={toast.state}
            className="absolute -right-1 -bottom-1 size-4 ring-2 ring-surface"
          />
        </span>
        <div className="min-w-0 flex-1 space-y-1">
          <p className="text-sm leading-snug font-medium text-ink">{toast.message}</p>
          {toast.activityHref && (
            <Link
              href={toast.activityHref}
              onClick={onDismiss}
              className="inline-block text-xs font-medium text-bahi underline decoration-bahi/40 underline-offset-4 hover:decoration-bahi"
            >
              {tAgent("seeActivityLink")}
            </Link>
          )}
        </div>
        <button
          type="button"
          onClick={onDismiss}
          aria-label={tCommon("close")}
          className="-mt-1 -mr-1 inline-flex size-8 shrink-0 items-center justify-center rounded-full text-ink-soft hover:bg-ink/5 hover:text-ink focus-visible:ring-2 focus-visible:ring-brass focus-visible:outline-none"
        >
          <X className="size-4" aria-hidden="true" />
        </button>
      </div>
    </div>
  );
}
