"use client";

import { useTranslations } from "next-intl";
import { X } from "lucide-react";
import { Link } from "@/i18n/navigation";
import { cn } from "cn";
import { KaavalMascot, type KaavalVariant } from "./KaavalMascot";

export interface KaavalToastItem {
  id: string;
  pose: KaavalVariant;
  message: string;
  isError?: boolean;
  activityHref?: string;
}

/**
 * Single non-blocking Kaaval toast. Auto-dismisses after 5s for non-errors; errors persist.
 * Uses aria-live and never uses window.alert/confirm.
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
    <div
      className="no-print pointer-events-none fixed inset-x-0 bottom-20 z-40 flex justify-center px-3 sm:inset-x-auto sm:right-5 sm:bottom-5 sm:justify-end"
    >
      <div
        role={toast.isError ? "alert" : "status"}
        aria-live={toast.isError ? "assertive" : "polite"}
        className={cn(
          "pop-in pointer-events-auto flex w-full max-w-sm items-start gap-3 rounded-2xl border bg-surface px-3.5 py-3 text-ink shadow-lg",
          toast.isError ? "border-bahi/45" : "border-paper-edge"
        )}
      >
        <KaavalMascot variant={toast.pose} size="md" className="mt-0.5 shrink-0" />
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
