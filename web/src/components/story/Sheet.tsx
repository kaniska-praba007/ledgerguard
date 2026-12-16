"use client";

import { useEffect, useId, useRef } from "react";
import { createPortal } from "react-dom";
import { useTranslations } from "next-intl";
import { X } from "lucide-react";
import { useHydrated } from "@/lib/browser-store";
import { useKaavalFeedback } from "./KaavalFeedbackProvider";

/**
 * A bottom sheet over the current screen ("Why?", editing a message, the call script).
 * Native <dialog>: focus stays inside; Esc, the backdrop and ✕ close it. Portalled to <body>
 * so the trigger can sit anywhere, even inside a sentence.
 */
export function Sheet({
  open,
  onClose,
  title,
  children,
  modal = true,
}: {
  open: boolean;
  onClose: () => void;
  title: React.ReactNode;
  children: React.ReactNode;
  /** false: opens without blocking the page (used when the Story tour opens the sheet, so its Next stays tappable). */
  modal?: boolean;
}) {
  const t = useTranslations("story.common");
  const hydrated = useHydrated();
  const feedback = useKaavalFeedback();
  const ref = useRef<HTMLDialogElement>(null);
  const headingId = useId();

  useEffect(() => {
    const dialog = ref.current;
    if (!dialog) return;
    if (open && !dialog.open) {
      if (modal) dialog.showModal();
      else dialog.show();
    }
    if (!open && dialog.open) dialog.close();
  }, [open, modal]);

  useEffect(() => {
    if (!open || !feedback) return;
    return feedback.registerOpenSheet();
  }, [open, feedback]);

  if (!hydrated) return null;
  return createPortal(
    <dialog
      ref={ref}
      aria-labelledby={headingId}
      onClose={onClose}
      onClick={(e) => {
        if (e.target === e.currentTarget) onClose();
      }}
      className={`sheet-up fixed inset-x-0 top-auto bottom-0 m-0 mx-auto max-h-[88dvh] w-full max-w-xl overflow-y-auto rounded-t-2xl bg-paper p-0 text-ink backdrop:bg-ink/45${modal ? "" : " z-30 shadow-[0_-12px_40px_-12px_rgb(15_30_54/0.45)]"}`}
    >
      {open && (
        <div className="px-5 pt-3 pb-8">
          <div className="mx-auto mb-3 h-1 w-10 rounded-full bg-ink/20" aria-hidden="true" />
          <div className="flex items-start justify-between gap-3">
            <h2 id={headingId} className="text-xl font-semibold">
              {title}
            </h2>
            <button
              type="button"
              onClick={onClose}
              aria-label={t("close")}
              className="-mt-1 -mr-1 rounded-full p-2 outline-none hover:bg-ink/5 focus-visible:ring-2 focus-visible:ring-brass"
            >
              <X className="size-5" />
            </button>
          </div>
          <div className="mt-3">{children}</div>
        </div>
      )}
    </dialog>,
    document.body
  );
}
