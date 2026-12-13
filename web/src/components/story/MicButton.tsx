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

const LOCALE_SHORT: Record<Lang, string> = {
  ta: "தமிழ்",
  kn: "ಕನ್ನಡ",
  hi: "हिन्दी",
  en: "EN",
};

/**
 * Simulated voice input. Shows a transcript, then reads back what it understood, with any
 * amount as digits, and acts only after the owner taps "Yes" (R9 §2 rule 7).
 */
export function MicButton({
  variant = "inline",
  className,
}: {
  variant?: "fab" | "inline" | "bar";
  className?: string;
}) {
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

  const tShell = useTranslations("story.shell");

  return (
    <>
      {variant === "bar" ? (
        <button
          type="button"
          onClick={start}
          aria-haspopup="dialog"
          className={cn(
            "flex min-h-12 w-full items-center justify-between gap-3 rounded-xl border border-brass/35 bg-navy px-4 py-2.5 text-left text-paper shadow-sm outline-none transition-colors hover:bg-navy/95 focus-visible:ring-2 focus-visible:ring-brass active:translate-y-px",
            className
          )}
        >
          <span className="flex min-w-0 items-center gap-3">
            <span className="flex size-9 shrink-0 items-center justify-center rounded-full bg-brass text-navy">
              <Mic className="size-4" aria-hidden="true" />
            </span>
            <span className="min-w-0">
              <span className="block text-sm font-semibold leading-snug">{t("speak")}</span>
              <span className="block text-xs leading-snug text-paper/75">{tShell("talkHint")}</span>
            </span>
          </span>
          <span className="shrink-0 rounded-full border border-paper/20 px-2.5 py-0.5 text-[0.7rem] font-medium text-[#f6ead2]">
            {LOCALE_SHORT[locale]}
          </span>
        </button>
      ) : variant === "fab" ? (
        <button
          type="button"
          onClick={start}
          aria-haspopup="dialog"
          className={cn(
            "inline-flex min-h-10 items-center gap-2 rounded-full bg-navy px-3.5 text-sm font-medium text-paper outline-none focus-visible:ring-2 focus-visible:ring-brass",
            className
          )}
        >
          <Mic className="size-4 text-brass-soft" aria-hidden="true" />
          <span>{t("speak")}</span>
        </button>
      ) : (
        <button
          type="button"
          onClick={start}
          aria-haspopup="dialog"
          className={cn(
            "inline-flex min-h-10 items-center gap-2 rounded-full border border-brass/40 bg-navy px-3.5 text-sm font-medium text-paper outline-none hover:bg-navy/90 focus-visible:ring-2 focus-visible:ring-brass",
            className
          )}
        >
          <Mic className="size-4 text-brass-soft" aria-hidden="true" />
          <span>{t("speak")}</span>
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
