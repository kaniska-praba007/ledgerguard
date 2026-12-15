"use client";

import { useCallback, useEffect, useMemo, useRef, useState } from "react";
import { useLocale, useTranslations } from "next-intl";
import {
  ArrowUpRight,
  Mic,
  MicOff,
  RotateCcw,
  SendHorizontal,
  ShieldAlert,
  Square,
  Volume2,
  VolumeX,
} from "lucide-react";
import { Link } from "@/i18n/navigation";
import { useSession } from "@/components/session/SessionProvider";
import { postAskStream } from "@/lib/api/story";
import { askMockStory } from "@/lib/mock/story/ask";
import { reconBillKind } from "@/lib/story/ca-display";
import { deriveBookkeeperDeskSummary } from "@/lib/story/bookkeeper-desk";
import { formatStoryDate, rupees } from "@/lib/story/format";
import {
  billById,
  rateCases,
  stuckCase,
  supplierById,
  unknownCases,
  useStoryStatus,
} from "@/lib/story/repo";
import type { Answer, AskTraceStep, Lang } from "@/lib/story/types";
import { buildMockTraceSteps, mergeTraceStep } from "@/lib/voice/ask-stream";
import { useKaavalVoice } from "@/lib/voice/useKaavalVoice";
import { cn } from "cn";
import { AiWrittenBlock } from "./AiWrittenBlock";
import { KaavalMascot, MascotSurface, type KaavalVariant } from "./KaavalMascot";
import { LiveReasoningTrace } from "./LiveReasoningTrace";
import { StoryStatusBanner } from "./StoryStates";

interface Turn {
  id: string;
  question: string;
  answer: Answer;
  traceSteps: AskTraceStep[];
  elapsedMs?: number;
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

/**
 * Interactive Bookkeeper Kaaval Voice & Insights panel using the OG Kaaval WebP mascot,
 * live SSE reasoning/retrieval traces, and Gemini STT/TTS voice I/O.
 */
export function BookkeeperVoiceAssistant({ className }: { className?: string }) {
  const t = useTranslations("story.bookkeeper.assistant");
  const tAssistant = useTranslations("story.assistant");
  const locale = useLocale() as Lang;
  const { mode } = useSession();
  const mockActive = mode === "mock";
  const { story, state, businessId, effectivePersonId, killSwitch } = useStoryStatus();
  const [input, setInput] = useState("");
  const [turns, setTurns] = useState<Turn[]>([]);
  const [busy, setBusy] = useState(false);
  const [pendingQuestion, setPendingQuestion] = useState<string | null>(null);
  const [streamingSteps, setStreamingSteps] = useState<AskTraceStep[]>([]);
  const [lastFailedQuestion, setLastFailedQuestion] = useState<string | null>(null);
  const [error, setError] = useState<Error | null>(null);
  const askAbortRef = useRef<AbortController | null>(null);

  const summary = useMemo(() => {
    if (!story) return null;
    const chaseCase = stuckCase(story);
    const rateCase = rateCases(story)[0];
    const gstinHeldBill =
      story.bills.find(
        (b) =>
          reconBillKind(b, {
            chaseBillId: chaseCase?.billId,
            rateBillId: rateCase?.billId,
            proposals: story.proposals,
          }) === "gstin_held"
      ) ?? null;
    const decidedFlagIds = new Set(Object.keys(state.caDecisions));
    return deriveBookkeeperDeskSummary(story, { killSwitch, gstinHeldBill, decidedFlagIds });
  }, [story, state.caDecisions, killSwitch]);

  const submitRef = useRef<(raw: string, autoSpeak?: boolean) => Promise<void>>(async () => {});

  const voice = useKaavalVoice({
    personId: effectivePersonId,
    locale,
    mockActive,
    disabled: busy || killSwitch,
    mockTranscript: () => t("chipCa"),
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
          ...prev.slice(-4),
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

  if (!story || !summary) return null;

  const chase = stuckCase(story);
  const chaseBill = chase ? billById(story, chase.billId) : undefined;
  const unknown = unknownCases(story)[0] ?? null;
  const rate = rateCases(story)[0] ?? null;
  const rateBill = rate ? billById(story, rate.billId) : undefined;
  const monthLabel = formatStoryDate(`${story.month.period}-01`, locale, "month");

  const insightText = killSwitch
    ? t("insightPaused")
    : summary.imsNeedsPortal && summary.gstinHeldBill && unknown
      ? t("insightNeeds", {
          count: summary.needsBookkeeperCount,
          amount: rupees(unknown.tax),
          billNo: summary.gstinHeldBill.invoiceNumber,
        })
      : summary.imsNeedsPortal && unknown
        ? t("insightImsOnly", { amount: rupees(unknown.tax) })
        : summary.gstinHeldBill
          ? t("insightGstinOnly", {
              billNo: summary.gstinHeldBill.invoiceNumber,
              supplier: supplierById(story, summary.gstinHeldBill.supplierId).name,
            })
          : summary.pose === "watch"
            ? t("insightWatch", {
                billNo: chaseBill?.invoiceNumber ?? "0457",
                rateBill: rateBill?.invoiceNumber ?? "A-045",
              })
            : t("insightVerified", { month: monthLabel });

  const chips: QuickChip[] = [
    ...(unknown ? [{ id: "ims", label: t("chipIms"), question: t("chipIms") }] : []),
    ...(summary.gstinHeldBill
      ? [
          {
            id: "a117",
            label: t("chipA117", { billNo: summary.gstinHeldBill.invoiceNumber }),
            question: t("chipA117", { billNo: summary.gstinHeldBill.invoiceNumber }),
          },
        ]
      : []),
    { id: "dec2b", label: t("chipDec2b"), question: t("chipDec2b") },
    { id: "ca", label: t("chipCa"), question: t("chipCa") },
  ].slice(0, 3);

  return (
    <MascotSurface mode="full">
      <section
        aria-labelledby="bookkeeper-kaaval-title"
        className={cn(
          "overflow-hidden rounded-xl border border-slate-200 bg-white shadow-xs",
          className
        )}
      >
        <div className="flex items-center justify-between gap-2 border-b border-navy/15 bg-navy px-4 py-2.5 text-paper">
          <div className="flex min-w-0 items-center gap-2">
            <KaavalMascot variant="head" size="xs" paused={killSwitch} />
            <div className="min-w-0">
              <h2 id="bookkeeper-kaaval-title" className="truncate text-sm font-semibold leading-tight">
                {t("title")}
              </h2>
              <p className="truncate text-[0.68rem] leading-tight text-paper/75">{t("subtitle")}</p>
            </div>
          </div>

          <button
            type="button"
            onClick={() => voice.setReadAloud(!voice.readAloud)}
            aria-pressed={voice.readAloud}
            title={voice.readAloud ? t("readAloudOn") : t("readAloudOff")}
            aria-label={voice.readAloud ? t("readAloudOn") : t("readAloudOff")}
            className={cn(
              "inline-flex size-8 shrink-0 items-center justify-center rounded-lg border transition-colors focus-visible:ring-2 focus-visible:ring-brass focus-visible:outline-none",
              voice.readAloud
                ? "border-brass bg-brass text-navy"
                : "border-paper/20 bg-white/10 text-paper hover:bg-white/20"
            )}
          >
            {voice.readAloud ? (
              <Volume2 className="size-4" aria-hidden="true" />
            ) : (
              <VolumeX className="size-4" aria-hidden="true" />
            )}
          </button>
        </div>

        <div className="space-y-3 p-3.5">
          {/* OG Mascot pose + Proactive Bookkeeper Insight */}
          <div className="flex items-start gap-3 rounded-xl border border-slate-200 bg-[#fbfcfa] p-3">
            <KaavalMascot
              variant={summary.pose}
              size="md"
              paused={killSwitch}
              className="mt-0.5 shrink-0"
            />
            <div className="min-w-0 flex-1 space-y-2">
              <p className="text-xs leading-relaxed text-ink">{insightText}</p>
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
                    className="inline-flex min-h-7 items-center rounded-full border border-navy/20 bg-white px-2.5 py-0.5 text-left text-[0.72rem] font-medium text-navy transition hover:border-navy/45 hover:bg-navy/5 disabled:opacity-50"
                  >
                    {chip.label}
                  </button>
                ))}
              </div>
            </div>
          </div>

          {/* Conversation turns + live SSE trace */}
          {(turns.length > 0 || busy) && (
            <div className="space-y-2 border-t border-slate-100 pt-2">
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
              <ul className="max-h-72 space-y-2.5 overflow-y-auto pr-0.5">
                {turns.map((turn) => {
                  const replyPose: KaavalVariant = turn.answer.refused ? "watch" : "review";
                  return (
                    <li key={turn.id} className="space-y-1.5">
                      <div className="flex justify-end">
                        <p className="max-w-[85%] rounded-2xl rounded-br-sm bg-navy px-3 py-1.5 text-xs font-medium text-paper">
                          {turn.question}
                        </p>
                      </div>
                      <div className="flex items-start gap-2">
                        <KaavalMascot variant={replyPose} size="xs" className="mt-1 shrink-0" />
                        <div className="min-w-0 flex-1 space-y-1.5 rounded-2xl rounded-tl-sm border border-slate-200 bg-slate-50/70 px-3 py-2">
                          <LiveReasoningTrace
                            steps={turn.traceSteps}
                            streaming={false}
                            elapsedMs={turn.elapsedMs}
                            compact
                          />
                          {turn.answer.refused && (
                            <p className="inline-flex items-center gap-1 text-[0.68rem] font-semibold tracking-wide text-amber uppercase">
                              <ShieldAlert className="size-3.5" aria-hidden="true" />
                              <span>{tAssistant("boundaryLabel")}</span>
                            </p>
                          )}
                          <p className="text-xs leading-relaxed text-ink" lang={turn.answer.lang}>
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
                              className="inline-flex items-center gap-1 rounded-md border border-slate-300 bg-white px-2 py-0.5 text-[0.68rem] font-medium text-navy hover:bg-slate-50"
                            >
                              <Volume2 className="size-3" aria-hidden="true" />
                              <span>{tAssistant("micStart")}</span>
                            </button>
                          </div>
                          <div className="flex flex-wrap gap-1.5 pt-0.5">
                            <Link
                              href="/bills"
                              className="inline-flex min-h-7 items-center gap-1 rounded-md border border-slate-300 bg-white px-2 py-0.5 text-[0.7rem] font-medium text-navy hover:bg-slate-50"
                            >
                              <span>{t("openBillsAction")}</span>
                              <ArrowUpRight className="size-3" aria-hidden="true" />
                            </Link>
                          </div>
                        </div>
                      </div>
                    </li>
                  );
                })}
                {busy && pendingQuestion && (
                  <li className="space-y-1.5">
                    <div className="flex justify-end">
                      <p className="max-w-[85%] rounded-2xl rounded-br-sm bg-navy px-3 py-1.5 text-xs font-medium text-paper">
                        {pendingQuestion}
                      </p>
                    </div>
                    <div className="flex items-start gap-2">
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

          {voice.phase === "recording" && (
            <p role="status" className="rounded-lg border border-brass/50 bg-brass-soft/45 px-2.5 py-1.5 text-xs font-medium text-ink tabular-nums">
              {tAssistant("recordingStatus", { seconds: voice.recordingSeconds })}
            </p>
          )}
          {voice.phase === "transcribing" && (
            <p role="status" className="rounded-lg border border-navy/20 bg-slate-50 px-2.5 py-1.5 text-xs font-medium text-navy">
              {tAssistant("transcribingStatus")}
            </p>
          )}
          {voice.speaking && (
            <div role="status" className="flex items-center justify-between gap-2 rounded-lg border border-settled/35 bg-settled/10 px-2.5 py-1.5 text-xs text-ink">
              <span className="font-medium">{tAssistant("speakingStatus")}</span>
              <button
                type="button"
                onClick={voice.stopSpeaking}
                className="inline-flex items-center gap-1 rounded-md border border-slate-300 bg-white px-2 py-0.5 font-medium text-ink hover:bg-slate-50"
              >
                <Square className="size-3 fill-current" aria-hidden="true" />
                <span>{tAssistant("stopSpeaking")}</span>
              </button>
            </div>
          )}
          {voice.voiceError && (
            <p role="status" className="rounded-lg border border-slate-200 bg-slate-50 px-2.5 py-1.5 text-xs text-ink-soft">
              {tAssistant(voiceHintKey(voice.voiceError))}
            </p>
          )}
          {error && (
            <StoryStatusBanner
              error={error}
              compact
              onRetry={lastFailedQuestion ? () => void submitQuestion(lastFailedQuestion, false) : undefined}
            />
          )}

          {/* Input bar with responsive Gemini voice capture */}
          <form
            onSubmit={(e) => {
              e.preventDefault();
              voice.unlockAudio();
              voice.stopSpeaking();
              void submitQuestion(input, false);
            }}
            className="flex items-center gap-1.5"
          >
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
                  ? "border-red-ink bg-red-ink text-white"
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
              placeholder={t("inputPlaceholder")}
              aria-label={t("inputPlaceholder")}
              className="min-h-10 min-w-0 flex-1 rounded-xl border border-slate-300 bg-white px-3 py-2 text-xs text-ink placeholder:text-ink-soft/75 focus:border-navy focus:ring-2 focus:ring-brass focus:outline-none disabled:opacity-50"
            />
            <button
              type="submit"
              disabled={busy || killSwitch || input.trim().length === 0}
              aria-label={t("send")}
              className="inline-flex min-h-10 shrink-0 items-center gap-1.5 rounded-xl bg-navy px-3 text-xs font-medium text-paper transition hover:bg-navy/90 disabled:opacity-45"
            >
              <SendHorizontal className="size-3.5" aria-hidden="true" />
              <span>{t("send")}</span>
            </button>
          </form>
        </div>
      </section>
    </MascotSurface>
  );
}
