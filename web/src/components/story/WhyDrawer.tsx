"use client";

import { useEffect, useId, useRef, useState } from "react";
import { createPortal } from "react-dom";
import { useHydrated } from "@/lib/browser-store";
import { useTranslations } from "next-intl";
import { HelpCircle, X } from "lucide-react";
import { cn } from "cn";
import { WhyContent } from "./WhyContent";

/**
 * "Why?" on any number: opens the evidence chain as a bottom sheet over the khata page.
 * Native <dialog>: focus stays inside, Esc and the backdrop close it. The dialog is portalled
 * to <body>, so the button can sit inside a sentence without invalid nesting.
 */
export function WhyButton({ caseId, className, label }: { caseId: string; className?: string; label?: string }) {
  const t = useTranslations("story.common");
  const hydrated = useHydrated();
  const [open, setOpen] = useState(false);
  const dialogRef = useRef<HTMLDialogElement>(null);
  const headingId = useId();

  useEffect(() => {
    const dialog = dialogRef.current;
    if (!dialog) return;
    if (open && !dialog.open) dialog.showModal();
    if (!open && dialog.open) dialog.close();
  }, [open]);

  return (
    <>
      <button
        type="button"
        onClick={() => setOpen(true)}
        aria-haspopup="dialog"
        className={cn(
          "inline-flex items-center gap-1 rounded-full px-2 py-0.5 text-sm underline decoration-current/40 underline-offset-4 outline-none hover:decoration-current focus-visible:ring-2 focus-visible:ring-brass",
          className
        )}
      >
        <HelpCircle className="size-3.5" />
        {label ?? t("why")}
      </button>
      {hydrated &&
        createPortal(
      <dialog
        ref={dialogRef}
        aria-labelledby={headingId}
        onClose={() => setOpen(false)}
        onClick={(e) => {
          if (e.target === e.currentTarget) setOpen(false);
        }}
        className="sheet-up fixed inset-x-0 top-auto bottom-0 m-0 mx-auto max-h-[85dvh] w-full max-w-[28rem] overflow-y-auto rounded-t-xl bg-paper p-0 text-ink backdrop:bg-ink/45"
      >
        {open && (
          <div className="px-5 pt-3 pb-8">
            <div className="mx-auto mb-2 h-1 w-10 rounded-full bg-ink/20" aria-hidden="true" />
            <button
              type="button"
              onClick={() => setOpen(false)}
              aria-label={t("close")}
              className="float-right -mt-1 rounded-full p-1.5 hover:bg-ink/5"
            >
              <X className="size-5" />
            </button>
            <WhyContent caseId={caseId} headingId={headingId} />
          </div>
        )}
      </dialog>,
          document.body
        )}
    </>
  );
}
