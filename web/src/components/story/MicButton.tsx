"use client";

import { useEffect, useRef, useState } from "react";
import { createPortal } from "react-dom";
import { useLocale, useTranslations } from "next-intl";
import { Mic, X } from "lucide-react";
import { usePathname, useRouter } from "@/i18n/navigation";
import { useHydrated } from "@/lib/browser-store";
import { voiceScriptFor, type VoiceScript } from "@/lib/mock/story/voice-scripts";
import { act, caseHref, stuckCase, unknownCases, useStory } from "@/lib/story/repo";
import type { Lang } from "@/lib/story/types";
import { rupees } from "@/lib/story/format";
import { cn } from "cn";
import { StoryButton } from "./StoryButton";

type Phase = "listening" | "heard" | "done";

/**
 * Simulated voice input. Shows a transcript, then reads back what it understood, with any
 * amount as digits, and acts only after the owner taps "Yes" (R9 §2 rule 7).
 */
export function MicButton({ variant = "fab" }: { variant?: "fab" | "inline" }) {
  const t = useTranslations("story.mic");
  const tCommon = useTranslations("story.common");
  const locale = useLocale() as Lang;
  const pathname = usePathname();
  const router = useRouter();
  const { story } = useStory();
  const hydrated = useHydrated();
  const dialogRef = useRef<HTMLDialogElement>(null);
  const [open, setOpen] = useState(false);
  const [phase, setPhase] = useState<Phase>("listening");
  // The script is fixed when the mic opens, so a state change mid-sheet doesn't swap it.
  const [script, setScript] = useState<VoiceScript | null>(null);

  useEffect(() => {
    const dialog = dialogRef.current;
    if (!dialog) return;
    if (open && !dialog.open) dialog.showModal();
    if (!open && dialog.open) dialog.close();
  }, [open]);

  useEffect(() => {
    if (!open || phase !== "listening" || !script) return;
    const id = window.setTimeout(() => setPhase("heard"), 1400);
    return () => window.clearTimeout(id);
  }, [open, phase, script]);

  const start = () => {
    setScript(voiceScriptFor(pathname, story));
    setPhase("listening");
    setOpen(true);
  };

  const confirm = () => {
    if (!script) return;
    setPhase("done");
    const unknown = unknownCases(story)[0];
    const chase = stuckCase(story);
    if (script.action === "paid") {
      act({ type: "deposit_confirmed", period: story.month.period });
    } else if (script.action === "reject" && unknown) {
      act({ type: "unknown_decided", caseId: unknown.id, choice: "reject" });
    }
    window.setTimeout(() => {
      setOpen(false);
      if (script.action === "send" && chase) router.push(caseHref.send(chase.id));
    }, 1100);
  };

  const values = { qty: script?.digits ?? "", amount: script?.digits ? rupees(script.digits) : "" };

  return (
    <>
      {variant === "fab" ? (
        <button
          type="button"
          onClick={start}
          aria-haspopup="dialog"
          className="group -mt-7 flex flex-col items-center gap-0.5 text-xs font-medium text-ink outline-none"
        >
          <span className="flex size-14 items-center justify-center rounded-full bg-brass text-white shadow-[0_3px_0_var(--bahi-deep)] transition-transform group-active:translate-y-0.5 group-active:shadow-none group-focus-visible:ring-2 group-focus-visible:ring-ink group-focus-visible:ring-offset-2">
            <Mic className="size-6" />
          </span>
          {t("speak")}
        </button>
      ) : (
        <button
          type="button"
          onClick={start}
          aria-haspopup="dialog"
          className="inline-flex min-h-10 items-center gap-2 rounded-full bg-brass px-4 text-sm font-medium text-white shadow-[0_2px_0_var(--bahi-deep)] outline-none active:translate-y-px active:shadow-none focus-visible:ring-2 focus-visible:ring-ink focus-visible:ring-offset-2"
        >
          <Mic className="size-4" />
          {t("speak")}
        </button>
      )}

      {hydrated && createPortal(
      <dialog
        ref={dialogRef}
        aria-label={t("speak")}
        onClose={() => setOpen(false)}
        onClick={(e) => {
          if (e.target === e.currentTarget) setOpen(false);
        }}
        className="sheet-up fixed inset-x-0 top-auto bottom-0 m-0 mx-auto w-full max-w-[28rem] rounded-t-xl bg-paper p-0 text-ink backdrop:bg-ink/45"
      >
        {open && (
          <div className="px-5 pt-4 pb-8">
            <div className="flex items-center justify-between">
              <span className="rounded-sm border border-dashed border-ink/40 px-1 text-xs text-ink-soft">
                {tCommon("simulated")}
              </span>
              <button type="button" onClick={() => setOpen(false)} aria-label={tCommon("close")} className="rounded-full p-1.5 hover:bg-ink/5">
                <X className="size-5" />
              </button>
            </div>

            {!script ? (
              <p className="mt-3">{t("nothingHere")}</p>
            ) : phase === "listening" ? (
              <div className="flex flex-col items-center py-6" role="status">
                <span className="relative flex size-16 items-center justify-center">
                  <span className="absolute inset-0 rounded-full bg-brass/30 motion-safe:animate-ping" />
                  <span className="relative flex size-14 items-center justify-center rounded-full bg-brass text-white">
                    <Mic className="size-6" />
                  </span>
                </span>
                <p className="mt-3 text-ink-soft">{t("listening")}</p>
              </div>
            ) : (
              <div className="mt-3 space-y-4" role="status">
                <div>
                  <p className="text-xs text-ink-soft">{t("heard")}</p>
                  <p lang={locale === "en" ? "en" : `${locale}-Latn`} className="mt-1 text-lg italic">
                    “{script.transcript[locale]}”
                  </p>
                </div>
                <div className="border-y border-ink/15 py-3">
                  {script.digits && (
                    <p className={cn("figures font-bold text-ink", script.action === "paid" ? "text-5xl" : "text-4xl")}>
                      {script.action === "paid" ? values.amount : values.qty}
                    </p>
                  )}
                  <p className="mt-1 text-[1.05rem]">
                    {phase === "done" ? t(`done.${script.action}`, values) : t(`readback.${script.action}`, values)}
                  </p>
                </div>
                {phase === "heard" && (
                  <div className="flex gap-2">
                    <StoryButton onClick={confirm}>{t("confirm")}</StoryButton>
                    <StoryButton variant="secondary" onClick={() => setPhase("listening")}>
                      {t("retry")}
                    </StoryButton>
                  </div>
                )}
              </div>
            )}
            <p className="mt-4 text-xs text-ink-soft">{t("simulatedNote")}</p>
          </div>
        )}
      </dialog>,
      document.body
      )}
    </>
  );
}
