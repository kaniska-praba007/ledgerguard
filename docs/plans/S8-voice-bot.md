# S8-voice-bot: Telegram voice notes with Sarvam STT + TTS and tap confirmation

Lane: A · Issue: #__ · Author: Antigravity · Date: 2026-12-13

## Goal
Enable the Telegram bot to understand voice notes in English, Tamil, Kannada, and Hindi using Sarvam STT (`saaras:v4`), read back what it heard in text with numbers/amounts as digits, route read queries or `/ask` answers with spoken Sarvam TTS voice replies (`bulbul:v3`, Ogg/Opus), and require an explicit button tap before any approval or books-affecting decision.

## Scenarios and requirements covered
- `RQ-02` (Telegram parity), `RQ-16` (`en`, `ta`, `kn`, `hi` owner voice notes), `NS-27` (voice-note STT -> read-back in text -> owner confirms by tap).
- Non-negotiables (`AGENTS.md`):
  - Voice never decides tax/ITC outcomes or changes an amount/decision without explicit human tap confirmation (`L2`).
  - Zero raw transcripts, audio bytes, or `SARVAM_API_KEY` values written to logs.
  - `AGENT_KILL_SWITCH=1` and `ASKS` hourly rate limits stop speech calls cleanly.
  - Zero new Python dependencies (`httpx>=0.29.0` already in `backend/pyproject.toml`).

## Contracts touched
None. Uses existing `backend/app/api/models/` and `web/src/lib/story/types.ts` cleanly.

## Steps
1. **Plan & env documentation (`docs/plans/S8-voice-bot.md`, `.env.example`)**: Document optional Sarvam voice configuration (`SARVAM_STT_MODEL`, `SARVAM_TTS_MODEL`, `SARVAM_TTS_SPEAKER`, `SARVAM_BASE_URL`) alongside existing `SARVAM_API_KEY`.
2. **Sarvam STT & TTS adapter (`backend/app/channels/voice.py`)**:
   - Define `SpeechProvider` protocol (`transcribe`, `synthesize`), `SpeechConfig.from_env()`, and `SarvamSpeech` client using `httpx`.
   - Map `en/ta/kn/hi` -> `en-IN`/`ta-IN`/`kn-IN`/`hi-IN`; call `POST /speech-to-text` (`multipart/form-data`, `saaras:v4`) and `POST /text-to-speech` (`application/json`, `target_language_code`, `bulbul:v3`, `output_audio_codec="opus"`, `speech_sample_rate=24000`).
3. **Channel port, Telegram adapter & wording (`backend/app/channels/port.py`, `telegram.py`, `texts.py`)**:
   - Add `"voice"` to `InboundEvent.kind` and optional `duration`/`mime` on `InboundFile`.
   - Parse Telegram `message["voice"]` and `message["audio"]`; implement `TelegramAdapter.send_voice` (`POST sendVoice`).
   - Add 4-locale wording keys (`voice_off`, `voice_paused`, `voice_too_long`, `voice_unclear`, `voice_heard`, `voice_confirm_tap`) in `texts.py`.
4. **Bot handler & FastAPI wiring (`backend/app/channels/bot.py`, `deps.py`, `backend/app/api/channel_routes.py`)**:
   - Enforce unlinked chat block, `speech` availability, `AGENT_KILL_SWITCH`, 30s / 2 MB limits, and `ASKS` rate limit.
   - Read back transcript (`voice_heard`), route read commands (`/numbers`, `/needs`, `/bills`, `/why`) and questions (`/ask` + TTS voice note), and block spoken write/approval phrases (`voice_confirm_tap` -> inline tap cards only).
5. **Tests & quality checks (`backend/tests/test_s8_voice_bot.py`)**:
   - Mock `httpx` transport for Sarvam STT/TTS and Telegram Bot API; verify headers, redaction, 4-locale routing, confirmation guardrail, kill switch, duration limit, rate limit, and full `pytest` + `ruff` checks.

## Out of scope
- Real-time WebRTC audio streaming or Sarvam streaming WebSockets.
- Web `AskIn`/`Answer` contract extensions (separate PR if web audio upload is added).
