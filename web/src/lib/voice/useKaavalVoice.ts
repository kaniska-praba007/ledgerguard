"use client";

import { useCallback, useEffect, useRef, useState } from "react";
import { synthesizeVoice, transcribeVoice } from "@/lib/api/story";
import type { Lang } from "@/lib/story/types";

const MAX_RECORD_SECONDS = 30;

const BCP47_BY_LOCALE: Record<Lang, string> = {
  en: "en-IN",
  ta: "ta-IN",
  kn: "kn-IN",
  hi: "hi-IN",
};

function pickRecorderMime(): { mimeType: string; filename: string } {
  if (typeof MediaRecorder === "undefined") {
    return { mimeType: "audio/webm", filename: "voice.webm" };
  }
  const candidates: Array<{ mimeType: string; filename: string }> = [
    { mimeType: "audio/webm;codecs=opus", filename: "voice.webm" },
    { mimeType: "audio/webm", filename: "voice.webm" },
    { mimeType: "audio/mp4", filename: "voice.mp4" },
    { mimeType: "audio/ogg;codecs=opus", filename: "voice.ogg" },
  ];
  for (const c of candidates) {
    if (MediaRecorder.isTypeSupported(c.mimeType)) return c;
  }
  return { mimeType: "", filename: "voice.webm" };
}

function browserSpeakFallback(text: string, lang: Lang): void {
  if (typeof window === "undefined" || !("speechSynthesis" in window)) return;
  try {
    window.speechSynthesis.cancel();
    const utter = new SpeechSynthesisUtterance(text);
    utter.lang = BCP47_BY_LOCALE[lang] ?? "en-IN";
    utter.rate = 0.96;
    window.speechSynthesis.speak(utter);
  } catch {
    // Browser speech synthesis is optional.
  }
}

function attachAudioSource(
  player: HTMLAudioElement,
  url: string,
  onFinished: () => void,
  onErrored: () => void
): Promise<void> {
  player.src = url;
  player.onended = onFinished;
  player.onerror = onErrored;
  return player.play();
}

export type VoicePhase = "idle" | "recording" | "transcribing";

export interface UseKaavalVoiceResult {
  phase: VoicePhase;
  recordingSeconds: number;
  speaking: boolean;
  readAloud: boolean;
  setReadAloud: (next: boolean) => void;
  voiceError: string | null;
  clearVoiceError: () => void;
  unlockAudio: () => void;
  toggleRecording: () => void;
  stopRecording: () => void;
  speak: (text: string, lang: Lang) => Promise<void>;
  stopSpeaking: () => void;
}

/**
 * Responsive Gemini STT + TTS voice loop hook for web assistants:
 * - Captures short browser audio via MediaRecorder -> POST /api/voice/transcribe
 * - Pre-unlocks a shared HTMLAudioElement on user tap so auto-playback works immediately
 * - Fetches WAV synthesis from POST /api/voice/synthesize with instant AbortController barge-in
 * - Falls back cleanly in Door A offline Prototype mode without network calls
 */
export function useKaavalVoice({
  personId,
  locale,
  mockActive,
  disabled = false,
  onTranscript,
  mockTranscript,
}: {
  personId: string;
  locale: Lang;
  mockActive: boolean;
  disabled?: boolean;
  onTranscript: (text: string) => void;
  mockTranscript?: () => string;
}): UseKaavalVoiceResult {
  const [phase, setPhase] = useState<VoicePhase>("idle");
  const [recordingSeconds, setRecordingSeconds] = useState(0);
  const [speaking, setSpeaking] = useState(false);
  const [readAloud, setReadAloudState] = useState(true);
  const [voiceError, setVoiceError] = useState<string | null>(null);

  const recorderRef = useRef<MediaRecorder | null>(null);
  const streamRef = useRef<MediaStream | null>(null);
  const chunksRef = useRef<Blob[]>([]);
  const timerRef = useRef<number | null>(null);
  const mockTimerRef = useRef<number | null>(null);
  const sttAbortRef = useRef<AbortController | null>(null);
  const ttsAbortRef = useRef<AbortController | null>(null);
  const audioRef = useRef<HTMLAudioElement | null>(null);
  const audioUrlRef = useRef<string | null>(null);

  const cleanupRecordingStream = useCallback(() => {
    if (timerRef.current !== null) {
      window.clearInterval(timerRef.current);
      timerRef.current = null;
    }
    if (streamRef.current) {
      for (const track of streamRef.current.getTracks()) track.stop();
      streamRef.current = null;
    }
    recorderRef.current = null;
  }, []);

  const stopSpeaking = useCallback(() => {
    ttsAbortRef.current?.abort();
    ttsAbortRef.current = null;
    if (audioRef.current) {
      audioRef.current.pause();
      audioRef.current.removeAttribute("src");
    }
    if (audioUrlRef.current) {
      URL.revokeObjectURL(audioUrlRef.current);
      audioUrlRef.current = null;
    }
    if (typeof window !== "undefined" && "speechSynthesis" in window) {
      window.speechSynthesis.cancel();
    }
    setSpeaking(false);
  }, []);

  const setReadAloud = useCallback(
    (next: boolean) => {
      setReadAloudState(next);
      if (!next) stopSpeaking();
    },
    [stopSpeaking]
  );

  const unlockAudio = useCallback(() => {
    if (typeof window === "undefined") return;
    if (!audioRef.current) {
      audioRef.current = new Audio();
      audioRef.current.preload = "auto";
    }
  }, []);

  const stopRecording = useCallback(() => {
    if (mockTimerRef.current !== null) {
      window.clearTimeout(mockTimerRef.current);
      mockTimerRef.current = null;
    }
    const rec = recorderRef.current;
    if (rec && rec.state !== "inactive") {
      rec.stop();
    } else {
      cleanupRecordingStream();
      setPhase("idle");
    }
  }, [cleanupRecordingStream]);

  const toggleRecording = useCallback(() => {
    if (disabled || phase === "transcribing") return;
    setVoiceError(null);
    unlockAudio();
    stopSpeaking();

    if (phase === "recording") {
      stopRecording();
      return;
    }

    if (mockActive) {
      setRecordingSeconds(0);
      setPhase("recording");
      mockTimerRef.current = window.setTimeout(() => {
        setPhase("idle");
        const demoText = mockTranscript?.();
        if (demoText) onTranscript(demoText);
      }, 900);
      return;
    }

    if (
      typeof navigator === "undefined" ||
      !navigator.mediaDevices?.getUserMedia ||
      typeof MediaRecorder === "undefined"
    ) {
      setVoiceError("unsupported");
      return;
    }

    void (async () => {
      try {
        const stream = await navigator.mediaDevices.getUserMedia({ audio: true });
        streamRef.current = stream;
        const { mimeType, filename } = pickRecorderMime();
        const recorder = mimeType
          ? new MediaRecorder(stream, { mimeType })
          : new MediaRecorder(stream);
        chunksRef.current = [];

        recorder.ondataavailable = (ev) => {
          if (ev.data && ev.data.size > 0) {
            chunksRef.current.push(ev.data);
          }
        };

        recorder.onstop = () => {
          const type = mimeType || recorder.mimeType || "audio/webm";
          const blob = new Blob(chunksRef.current, { type });
          chunksRef.current = [];
          cleanupRecordingStream();
          if (blob.size === 0) {
            setPhase("idle");
            return;
          }
          setPhase("transcribing");
          const ac = new AbortController();
          sttAbortRef.current = ac;
          void transcribeVoice(blob, filename, personId, locale, ac.signal)
            .then((out) => {
              if (out.transcript.trim()) {
                onTranscript(out.transcript.trim());
              } else {
                setVoiceError("empty");
              }
            })
            .catch((err: unknown) => {
              if ((err as { name?: string })?.name === "AbortError") return;
              setVoiceError("stt_failed");
            })
            .finally(() => {
              sttAbortRef.current = null;
              setPhase("idle");
            });
        };

        recorderRef.current = recorder;
        setRecordingSeconds(0);
        setPhase("recording");
        recorder.start(250);
        timerRef.current = window.setInterval(() => {
          setRecordingSeconds((prev) => {
            const next = prev + 1;
            if (next >= MAX_RECORD_SECONDS && recorder.state !== "inactive") {
              recorder.stop();
            }
            return next;
          });
        }, 1000);
      } catch {
        cleanupRecordingStream();
        setPhase("idle");
        setVoiceError("mic_denied");
      }
    })();
  }, [
    cleanupRecordingStream,
    disabled,
    locale,
    mockActive,
    mockTranscript,
    onTranscript,
    personId,
    phase,
    stopRecording,
    stopSpeaking,
    unlockAudio,
  ]);

  const speak = useCallback(
    async (text: string, lang: Lang) => {
      if (!readAloud || !text.trim()) return;
      stopSpeaking();
      if (mockActive) {
        browserSpeakFallback(text, lang);
        return;
      }
      const ac = new AbortController();
      ttsAbortRef.current = ac;
      setSpeaking(true);
      try {
        const wavBlob = await synthesizeVoice(text, personId, lang, ac.signal);
        if (ac.signal.aborted) return;
        const url = URL.createObjectURL(wavBlob);
        audioUrlRef.current = url;
        const player = audioRef.current ?? new Audio();
        audioRef.current = player;
        await attachAudioSource(
          player,
          url,
          () => {
            setSpeaking(false);
            if (audioUrlRef.current === url) {
              URL.revokeObjectURL(url);
              audioUrlRef.current = null;
            }
          },
          () => {
            setSpeaking(false);
            browserSpeakFallback(text, lang);
          }
        );
      } catch (err: unknown) {
        if ((err as { name?: string })?.name === "AbortError") return;
        setSpeaking(false);
        browserSpeakFallback(text, lang);
      }
    },
    [mockActive, personId, readAloud, stopSpeaking]
  );

  useEffect(() => {
    return () => {
      sttAbortRef.current?.abort();
      if (mockTimerRef.current !== null) window.clearTimeout(mockTimerRef.current);
      cleanupRecordingStream();
      stopSpeaking();
    };
  }, [cleanupRecordingStream, stopSpeaking]);

  return {
    phase,
    recordingSeconds,
    speaking,
    readAloud,
    setReadAloud,
    voiceError,
    clearVoiceError: () => setVoiceError(null),
    unlockAudio,
    toggleRecording,
    stopRecording,
    speak,
    stopSpeaking,
  };
}
