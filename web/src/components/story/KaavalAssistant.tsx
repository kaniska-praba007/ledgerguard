"use client";

import { useCallback, useEffect, useRef, useState } from "react";
import { useLocale, useTranslations } from "next-intl";
import {
  ArrowUpRight,
  MessageCircle,
  Mic,
  MicOff,
  RotateCcw,
  SendHorizontal,
  ShieldAlert,
  Square,
  Volume2,
  VolumeX,
} from "lucide-react";
import { Link, usePathname } from "@/i18n/navigation";
import { useSession } from "@/components/session/SessionProvider";
import { postAskStream } from "@/lib/api/story";
import { askMockStory } from "@/lib/mock/story/ask";
import { formatStoryDate, rupees } from "@/lib/story/format";
import {
  billById,
  isChaseClosed,
  needsForRole,
  rateCases,
  stuckCase,
  supplierById,
  unknownCases,
  useStoryStatus,
} from "@/lib/story/repo";
import type { Answer, AskTraceStep, Lang, StorySnapshot } from "@/lib/story/types";
import { buildMockTraceSteps, mergeTraceStep } from "@/lib/voice/ask-stream";
import { useKaavalVoice } from "@/lib/voice/useKaavalVoice";
import { cn } from "cn";
import { AiWrittenBlock } from "./AiWrittenBlock";
import { KaavalMascot, type KaavalVariant } from "./KaavalMascot";
import { KaavalSheet } from "./KaavalSheet";
import { LiveReasoningTrace } from "./LiveReasoningTrace";
import { StoryStatusBanner } from "./StoryStates";

interface Turn {
  id: string;
  question: string;
  answer: Answer;
  traceSteps: AskTraceStep[];
  elapsedMs?: number;
}

interface NextStepLink {
  key: string;
  href: string;
  label: string;
}

interface QuickChip {
  id: string;
  label: string;
  question: string;
}

function voiceHintKey(code: string): string {
  if (code === "mic_denied") return "voiceHintMicDenied";
  if (code === "unsupported") return "voiceHintUnsupported";
  if (code === "empty") return "voiceHintEmpty";
  return "voiceHintFailed";
}

function buildNextLinks(
  story: StorySnapshot,
  answer: Answer,
  locale: Lang,
  t: ReturnType<typeof useTranslations>
): NextStepLink[] {
  const links: NextStepLink[] = [];
  const chase = stuckCase(story);
  const chaseBill = chase ? billById(story, chase.billId) : undefined;
  const unknown = unknownCases(story)[0];
  const rate = rateCases(story)[0];
  const rateBill = rate ? billById(story, rate.billId) : undefined;
  const monthLabel = formatStoryDate(`${story.month.period}-01`, locale, "month");
  const cites = new Set(answer.citations);

  if (chase && chaseBill && !isChaseClosed(chase) && cites.has(`case:${chase.id}`)) {
    links.push({
      key: `chase-${chase.id}`,
      href: `/case/${chase.id}/send`,
      label: t("actions.openChase", { billNo: chaseBill.invoiceNumber }),
    });
  }
  if (unknown && cites.has(`case:${unknown.id}`)) {
    links.push({
      key: `unknown-${unknown.id}`,
      href: `/case/${unknown.id}`,
      label: t("actions.openTiles"),
    });
  }
  if (rate && rateBill && cites.has(`case:${rate.id}`)) {
    links.push({
      key: `rate-${rate.id}`,
      href: `/case/${rate.id}`,
      label: t("actions.openRate", { billNo: rateBill.invoiceNumber }),
    });
  }
  if (
    answer.refused?.reason === "itc_eligibility" ||
    answer.refused?.reason === "legal_advice" ||
    cites.has(`figure:${story.month.period}:to_pay`) ||
    cites.has(`figure:${story.month.period}:credit_confirmed`)
  ) {
    links.push({
      key: "pack",
      href: "/pack",
      label: t("actions.openPack", { month: monthLabel }),
    });
  }
  if (links.length === 0) {
    links.push({
      key: "activity",
      href: "/activity",
      label: t("actions.openActivity"),
    });
  }
  return links.slice(0, 2);
}

function buildQuickChips(
  story: StorySnapshot,
  t: ReturnType<typeof useTranslations>
): QuickChip[] {
  const chips: QuickChip[] = [
    {
      id: "toPay",
      label: t("chips.whyPay", { amount: rupees(story.month.toPay) }),
      question: t("chips.whyPay", { amount: rupees(story.month.toPay) }),
    },
  ];
  const chase = stuckCase(story);
  const chaseBill = chase ? billById(story, chase.billId) : undefined;
  if (chase && chaseBill && !isChaseClosed(chase)) {
    const q = t("chips.stuckBill", { billNo: chaseBill.invoiceNumber });
    chips.push({ id: "stuckBill", label: q, question: q });
  }
  const unknown = unknownCases(story)[0];
  if (unknown) {
    const q = t("chips.tiles");
    chips.push({ id: "tiles", label: q, question: q });
  }
  const rate = rateCases(story)[0];
  const rateBill = rate ? billById(story, rate.billId) : undefined;
  if (rate && rateBill) {
    const q = t("chips.heldRate", { billNo: rateBill.invoiceNumber });
    chips.push({ id: "heldRate", label: q, question: q });
  }
  const whatNext = t("chips.whatNext");
  chips.push({ id: "whatNext", label: whatNext, question: whatNext });
  return chips.slice(0, 4);
}

/**
 * Interactive second-skin Kaaval helper embedded in Owner Home and reusable inside the
 * floating dock sheet. Streams live reasoning/retrieval traces and supports Gemini STT/TTS.
 */
export function KaavalAssistant({
  variant = "card",
  onNavigate,
  className,
}: {
  variant?: "card" | "sheet";
  onNavigate?: () => void;
  className?: string;
}) {
  const t = useTranslations("story.assistant");
  const locale = useLocale() as Lang;
  const { mode } = useSession();
  const mockActive = mode === "mock";
  const { story, me, businessId, effectivePersonId, killSwitch } = useStoryStatus();
  const [input, setInput] = useState("");
  const [turns, setTurns] = useState<Turn[]>([]);
  const [busy, setBusy] = useState(false);
  const [pendingQuestion, setPendingQuestion] = useState<string | null>(null);
  const [streamingSteps, setStreamingSteps] = useState<AskTraceStep[]>([]);
  const [lastFailedQuestion, setLastFailedQuestion] = useState<string | null>(null);
  const [error, setError] = useState<Error | null>(null);
  const askAbortRef = useRef<AbortController | null>(null);

  const firstChipQuestion = story ? buildQuickChips(story, t)[0]?.question ?? "" : "";
  const submitRef = useRef<(raw: string, autoSpeak?: boolean) => Promise<void>>(async () => {});

  const voice = useKaavalVoice({
    personId: effectivePersonId,
    locale,
    mockActive,
    disabled: busy || killSwitch,
    mockTranscript: () => firstChipQuestion,
    onTranscript: (transcript) => {
      setInput(transcript);
      void submitRef.current(transcript, true);
    },
  });

  const submitQuestion = useCallback(
    async (raw: string, autoSpeak = false) => {
      if (!story) return;
      const question = raw.trim();
      if (!question || busy || killSwitch) return;
      askAbortRef.current?.abort();
      const ac = new AbortController();
      askAbortRef.current = ac;
      const started = performance.now();

      setBusy(true);
      setError(null);
      setLastFailedQuestion(null);
      setPendingQuestion(question);
      setStreamingSteps([]);

      let collectedSteps: AskTraceStep[] = [];
      try {
        let answer: Answer;
        if (mockActive) {
          answer = askMockStory(story, question, locale);
          collectedSteps = buildMockTraceSteps(story, answer, locale);
          setStreamingSteps(collectedSteps);
        } else {
          answer = await postAskStream(
            businessId,
            effectivePersonId,
            { question: question.slice(0, 500), lang: locale },
            story.asOf,
            {
              signal: ac.signal,
              onStep: (step) => {
                collectedSteps = mergeTraceStep(collectedSteps, step);
                setStreamingSteps(collectedSteps);
              },
            }
          );
        }
        const elapsedMs = Math.round(performance.now() - started);
        setTurns((prev) => [
          ...prev.slice(-5),
          {
            id: `${Date.now()}-${prev.length}`,
            question,
            answer,
            traceSteps: collectedSteps,
            elapsedMs,
          },
        ]);
        setInput("");
        if (autoSpeak) {
          void voice.speak(answer.text, answer.lang);
        }
      } catch (err) {
        if ((err as { name?: string })?.name === "AbortError") return;
        setError(err instanceof Error ? err : new Error(String(err)));
        setLastFailedQuestion(question);
      } finally {
        setBusy(false);
        setPendingQuestion(null);
        setStreamingSteps([]);
        if (askAbortRef.current === ac) askAbortRef.current = null;
      }
    },
    [businessId, busy, effectivePersonId, killSwitch, locale, mockActive, story, voice]
  );
  useEffect(() => {
    submitRef.current = submitQuestion;
  }, [submitQuestion]);

  if (!story) return null;

  const pendingCount = needsForRole(story, me?.role).length;
  const chase = stuckCase(story);
  const chaseBill = chase ? billById(story, chase.billId) : undefined;
  const chaseSupplier = chase ? supplierById(story, chase.supplierId) : undefined;
  const closed = !!chase && isChaseClosed(chase);
  const monthLabel = formatStoryDate(`${story.month.period}-01`, locale, "month");

  const pose: KaavalVariant = killSwitch
    ? "head"
    : story.close
      ? "verified"
      : pendingCount > 0
        ? "needs-you"
        : "watch";

  const proactiveLine = killSwitch
    ? t("pausedNote")
    : story.close && closed
      ? t("proactiveClosed", { month: monthLabel })
      : chase && chaseBill && chaseSupplier && !closed && pendingCount > 0
        ? t("proactivePending", {
            stuck: rupees(chase.amountAtStake),
            billNo: chaseBill.invoiceNumber,
            supplier: chaseSupplier.name,
            count: pendingCount,
          })
        : t("proactiveDefault", {
            count: story.bills.length,
            month: monthLabel,
          });

  const chips = buildQuickChips(story, t);

  const handleFormSubmit = (e: React.FormEvent<HTMLFormElement>) => {
    e.preventDefault();
    voice.unlockAudio();
    voice.stopSpeaking();
    void submitQuestion(input, false);
  };

  const body = (
    <div className="space-y-3">
      {/* Proactive Kaaval opening brief */}
      <div className="flex items-start gap-3 rounded-xl border border-paper-edge bg-paper/75 px-3 py-2.5">
        <KaavalMascot variant={pose} size="sm" className="mt-0.5 shrink-0" />
        <p className="min-w-0 flex-1 text-sm leading-snug text-ink">{proactiveLine}</p>
        <button
          type="button"
          onClick={() => voice.setReadAloud(!voice.readAloud)}
          aria-pressed={voice.readAloud}
          aria-label={voice.readAloud ? t("readAloudOn") : t("readAloudOff")}
          title={voice.readAloud ? t("readAloudOn") : t("readAloudOff")}
          className={cn(
            "inline-flex size-8 shrink-0 items-center justify-center rounded-lg border transition-colors focus-visible:ring-2 focus-visible:ring-brass focus-visible:outline-none",
            voice.readAloud
              ? "border-navy/25 bg-white text-navy"
              : "border-paper-edge bg-transparent text-ink-soft"
          )}
        >
          {voice.readAloud ? (
            <Volume2 className="size-4" aria-hidden="true" />
          ) : (
            <VolumeX className="size-4" aria-hidden="true" />
          )}
        </button>
      </div>

      {/* Quick context-aware prompt pills */}
      <div className="flex flex-wrap gap-1.5">
        {chips.map((chip) => (
          <button
            key={chip.id}
            type="button"
            disabled={busy || killSwitch}
            onClick={() => {
              voice.unlockAudio();
              voice.stopSpeaking();
              void submitQuestion(chip.question, false);
            }}
            className="inline-flex min-h-8 items-center rounded-full border border-navy/20 bg-paper px-3 py-1 text-left text-xs font-medium text-navy transition hover:border-navy/45 hover:bg-navy/5 disabled:opacity-50"
          >
            {chip.label}
          </button>
        ))}
      </div>

      {/* Conversation turns + active SSE live trace */}
      {(turns.length > 0 || busy) && (
        <div className="space-y-2.5 border-t border-paper-edge pt-2.5">
          {turns.length > 0 && (
            <div className="flex justify-end">
              <button
                type="button"
                onClick={() => {
                  voice.stopSpeaking();
                  setTurns([]);
                  setError(null);
                }}
                className="inline-flex items-center gap-1 text-xs font-medium text-ink-soft hover:text-ink"
              >
                <RotateCcw className="size-3" aria-hidden="true" />
                <span>{t("clear")}</span>
              </button>
            </div>
          )}
          <ul className="max-h-96 space-y-3 overflow-y-auto pr-0.5">
            {turns.map((turn) => {
              const nextLinks = buildNextLinks(story, turn.answer, locale, t);
              const replyPose: KaavalVariant = turn.answer.refused ? "watch" : "review";
              return (
                <li key={turn.id} className="space-y-2">
                  <div className="flex justify-end">
                    <p className="max-w-[85%] rounded-2xl rounded-br-sm bg-navy px-3 py-2 text-xs font-medium text-paper">
                      {turn.question}
                    </p>
                  </div>
                  <div className="flex items-start gap-2.5">
                    <KaavalMascot variant={replyPose} size="xs" className="mt-1 shrink-0" />
                    <div className="min-w-0 flex-1 space-y-2 rounded-2xl rounded-tl-sm border border-paper-edge bg-paper/70 px-3 py-2.5">
                      <LiveReasoningTrace
                        steps={turn.traceSteps}
                        streaming={false}
                        elapsedMs={turn.elapsedMs}
                        compact
                      />
                      {turn.answer.refused && (
                        <p className="inline-flex items-center gap-1 text-[0.7rem] font-semibold tracking-wide text-amber uppercase">
                          <ShieldAlert className="size-3.5" aria-hidden="true" />
                          <span>{t("boundaryLabel")}</span>
                        </p>
                      )}
                      <p className="text-sm leading-relaxed text-ink" lang={turn.answer.lang}>
                        {turn.answer.text}
                      </p>
                      <div className="flex flex-wrap items-center justify-between gap-2">
                        <AiWrittenBlock aiWritten={turn.answer.aiWritten} />
                        <button
                          type="button"
                          onClick={() => {
                            voice.unlockAudio();
                            void voice.speak(turn.answer.text, turn.answer.lang);
                          }}
                          aria-label={t("readAloudOn")}
                          className="inline-flex items-center gap-1 rounded-md border border-paper-edge bg-white px-2 py-0.5 text-[0.7rem] font-medium text-navy hover:bg-paper"
                        >
                          <Volume2 className="size-3" aria-hidden="true" />
                          <span>{t("micStart")}</span>
                        </button>
                      </div>
                      <div className="flex flex-wrap gap-1.5 pt-0.5">
                        {nextLinks.map((lnk) => (
                          <Link
                            key={lnk.key}
                            href={lnk.href}
                            onClick={onNavigate}
                            className="inline-flex min-h-8 items-center gap-1 rounded-lg border border-bahi/30 bg-bahi/8 px-2.5 py-1 text-xs font-medium text-bahi hover:bg-bahi/14"
                          >
                            <span>{lnk.label}</span>
                            <ArrowUpRight className="size-3.5 shrink-0" aria-hidden="true" />
                          </Link>
                        ))}
                      </div>
                    </div>
                  </div>
                </li>
              );
            })}
            {busy && pendingQuestion && (
              <li className="space-y-2">
                <div className="flex justify-end">
                  <p className="max-w-[85%] rounded-2xl rounded-br-sm bg-navy px-3 py-2 text-xs font-medium text-paper">
                    {pendingQuestion}
                  </p>
                </div>
                <div className="flex items-start gap-2.5">
                  <KaavalMascot variant="analyze" size="xs" className="mt-1 shrink-0" />
                  <div className="min-w-0 flex-1">
                    <LiveReasoningTrace steps={streamingSteps} streaming compact />
                  </div>
                </div>
              </li>
            )}
          </ul>
        </div>
      )}

      {/* Voice / speech status */}
      {voice.phase === "recording" && (
        <p role="status" className="rounded-lg border border-brass/50 bg-brass-soft/45 px-2.5 py-1.5 text-xs font-medium text-ink tabular-nums">
          {t("recordingStatus", { seconds: voice.recordingSeconds })}
        </p>
      )}
      {voice.phase === "transcribing" && (
        <p role="status" className="rounded-lg border border-navy/20 bg-paper px-2.5 py-1.5 text-xs font-medium text-navy">
          {t("transcribingStatus")}
        </p>
      )}
      {voice.speaking && (
        <div role="status" className="flex items-center justify-between gap-2 rounded-lg border border-settled/35 bg-settled/10 px-2.5 py-1.5 text-xs text-ink">
          <span className="font-medium">{t("speakingStatus")}</span>
          <button
            type="button"
            onClick={voice.stopSpeaking}
            className="inline-flex items-center gap-1 rounded-md border border-ink/20 bg-white px-2 py-0.5 font-medium text-ink hover:bg-paper"
          >
            <Square className="size-3 fill-current" aria-hidden="true" />
            <span>{t("stopSpeaking")}</span>
          </button>
        </div>
      )}
      {voice.voiceError && (
        <p role="status" className="rounded-lg border border-paper-edge bg-paper px-2.5 py-1.5 text-xs text-ink-soft">
          {t(voiceHintKey(voice.voiceError))}
        </p>
      )}

      {/* Error / 429 Countdown */}
      {error && (
        <StoryStatusBanner
          error={error}
          compact
          onRetry={lastFailedQuestion ? () => void submitQuestion(lastFailedQuestion, false) : undefined}
        />
      )}

      {/* Question input bar with responsive Gemini voice capture */}
      <form onSubmit={handleFormSubmit} className="flex items-center gap-2">
        <button
          type="button"
          disabled={busy || killSwitch || voice.phase === "transcribing"}
          onClick={voice.toggleRecording}
          aria-pressed={voice.phase === "recording"}
          aria-label={voice.phase === "recording" ? t("micStop") : t("micStart")}
          title={voice.phase === "recording" ? t("micStop") : t("micStart")}
          className={cn(
            "inline-flex size-10 shrink-0 items-center justify-center rounded-xl border transition-colors focus-visible:ring-2 focus-visible:ring-brass focus-visible:outline-none disabled:opacity-45",
            voice.phase === "recording"
              ? "border-bahi bg-bahi text-paper"
              : "border-brass/50 bg-brass text-navy hover:bg-brass/90"
          )}
        >
          {voice.phase === "recording" ? (
            <MicOff className="size-4" aria-hidden="true" />
          ) : (
            <Mic className="size-4" aria-hidden="true" />
          )}
        </button>
        <input
          type="text"
          value={input}
          maxLength={500}
          disabled={busy || killSwitch}
          onChange={(e) => setInput(e.target.value)}
          placeholder={t("placeholder")}
          aria-label={t("inputLabel")}
          className="min-h-10 min-w-0 flex-1 rounded-xl border border-paper-edge bg-paper px-3 py-2 text-sm text-ink placeholder:text-ink-soft/75 focus:border-navy focus:ring-2 focus:ring-brass focus:outline-none disabled:opacity-50"
        />
        <button
          type="submit"
          disabled={busy || killSwitch || input.trim().length === 0}
          aria-label={t("send")}
          className="inline-flex min-h-10 shrink-0 items-center gap-1.5 rounded-xl bg-navy px-3.5 text-sm font-medium text-paper transition hover:bg-navy/90 disabled:opacity-45"
        >
          <SendHorizontal className="size-4" aria-hidden="true" />
          <span>{t("send")}</span>
        </button>
      </form>
    </div>
  );

  if (variant === "sheet") {
    return <div className={className}>{body}</div>;
  }

  return (
    <section
      aria-labelledby="kaaval-assistant-title"
      className={cn(
        "overflow-hidden rounded-2xl border border-paper-edge bg-surface shadow-[0_2px_12px_-4px_rgb(15_30_54/0.07)]",
        className
      )}
    >
      <div className="flex items-center justify-between gap-2 border-b border-paper-edge bg-navy/95 px-4 py-2.5 text-paper">
        <div className="flex items-center gap-2">
          <KaavalMascot variant="head" size="xs" />
          <div className="min-w-0">
            <h2 id="kaaval-assistant-title" className="text-sm font-semibold leading-tight">
              {t("title")}
            </h2>
            <p className="text-[0.7rem] leading-tight text-paper/75">{t("subtitle")}</p>
          </div>
        </div>
        <MessageCircle className="size-4 shrink-0 text-brass" aria-hidden="true" />
      </div>
      <div className="p-4">{body}</div>
    </section>
  );
}

/**
 * Floating Ask Kaaval dock shown on secondary Owner routes (`/needs`, `/activity`, `/capture`,
 * `/pack`, `/case/...`) so Kaaval remains one tap away throughout the owner workspace.
 */
export function AskKaavalDock() {
  const t = useTranslations("story.assistant");
  const pathname = usePathname();
  const { story, killSwitch } = useStoryStatus();
  const [open, setOpen] = useState(false);

  const isKhata = pathname === "/" || pathname.startsWith("/khata");
  if (!story || isKhata) return null;

  return (
    <>
      <button
        type="button"
        onClick={() => setOpen(true)}
        className="no-print fixed right-4 bottom-20 z-30 inline-flex min-h-11 items-center gap-2 rounded-full border border-brass/50 bg-navy px-3.5 py-2 text-xs font-semibold text-paper shadow-lg transition hover:bg-navy/95 focus-visible:ring-2 focus-visible:ring-brass focus-visible:outline-none @3xl/app:right-6 @3xl/app:bottom-6"
      >
        <KaavalMascot variant="head" size="xs" paused={killSwitch} />
        <span>{t("dockLabel")}</span>
      </button>
      <KaavalSheet
        open={open}
        onClose={() => setOpen(false)}
        title={t("title")}
        pose={killSwitch ? "head" : "review"}
      >
        <KaavalAssistant variant="sheet" onNavigate={() => setOpen(false)} />
      </KaavalSheet>
    </>
  );
}
