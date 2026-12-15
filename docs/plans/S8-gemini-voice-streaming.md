# S8-gemini-voice-streaming plan

Lane: A / C · Author: Codex/Antigravity · Date: 2026-12-15

## Goal
Plug Gemini STT (`gemini-3.8-flash`) and Gemini TTS (`gemini-3.8-flash-lite-tts`) behind `SpeechProvider`, expose web `/api/voice/transcribe`, `/api/voice/synthesize`, and SSE `/api/businesses/{id}/ask/stream`, and upgrade both web assistants with live collapsible reasoning/retrieval tracing and responsive audio playback.

## Scenarios and requirements covered
NS-27, K5, K6, K7, L0/L2 guardrails

## Contracts touched
Synced additions in `backend/app/api/models/story.py` and `web/src/lib/story/types.ts` (`VoiceTranscribeOut`, `VoiceSynthesizeIn`, `AskTraceFact`, `AskTraceStep`).

## Steps
1. Add `GeminiSpeech` (`SpeechProvider`) in `backend/app/channels/voice.py` using stdlib `wave` WAV packaging for 24 kHz PCM TTS output, plus `SPEECH_PROVIDER` selection in `deps.py` and `send_audio` fallback in `telegram.py`/`bot.py`.
2. Add `on_event` milestone emission in `backend/app/passports/ask.py` and implement `backend/app/api/voice_routes.py` (`/api/businesses/{id}/ask/stream`, `/api/voice/transcribe`, `/api/voice/synthesize`) + `RATE_LIMIT_SPEECH_PER_HOUR` + `docs/permissions.md` rows.
3. Implement `web/src/lib/voice/useKaavalVoice.ts`, `LiveReasoningTrace.tsx`, SSE client `postAskStream`, and wire into `KaavalAssistant.tsx` and `BookkeeperVoiceAssistant.tsx` with 4-locale copy.
4. Verify with `pytest` (mocked Gemini calls only, contract + permissions suite), `ruff check .`, `node --test`, `npm run lint`, and `npm run build`.

## Out of scope
- Any `L3` automatic action or bypassing `L2` human confirmation before books/external actions.
- Live Gemini API calls in CI or test runs.
