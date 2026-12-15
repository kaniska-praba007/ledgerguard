"""Sarvam AI speech-to-text and text-to-speech for voice notes.

Nothing here logs transcripts, spoken replies, audio bytes, or `SARVAM_API_KEY`.
"""

import base64
import binascii
import io
import logging
import os
import re
import wave
from dataclasses import dataclass
from typing import Any, Literal, Protocol

import httpx

from app.agents.budget import AgentSettings

log = logging.getLogger(__name__)

API_URL_ENV = "SARVAM_BASE_URL"
API_KEY_ENV = "SARVAM_API_KEY"
STT_MODEL_ENV = "SARVAM_STT_MODEL"
TTS_MODEL_ENV = "SARVAM_TTS_MODEL"
TTS_SPEAKER_ENV = "SARVAM_TTS_SPEAKER"

DEFAULT_BASE_URL = "https://api.sarvam.ai"
DEFAULT_STT_MODEL = "saaras:v4"
DEFAULT_TTS_MODEL = "bulbul:v3"
DEFAULT_TTS_SPEAKER = "shubh"
DEFAULT_SAMPLE_RATE = 24000
MAX_VOICE_SECONDS = 30
MAX_VOICE_BYTES = 2 * 1024 * 1024  # 2 MB ceiling for <= 30s Telegram voice notes
MAX_TRANSCRIPT_CHARS = 500
MAX_TTS_CHARS = 2500
TIMEOUT = 25.0

SPEECH_PROVIDER_ENV = "SPEECH_PROVIDER"
GEMINI_STT_MODEL_ENV = "GEMINI_STT_MODEL"
GEMINI_TTS_MODEL_ENV = "GEMINI_TTS_MODEL"
GEMINI_TTS_VOICE_ENV = "GEMINI_TTS_VOICE"
DEFAULT_GEMINI_STT_MODEL = "gemini-3.8-flash"
DEFAULT_GEMINI_TTS_MODEL = "gemini-3.8-flash-lite-tts"
DEFAULT_GEMINI_TTS_VOICE = "Aoede"
ALLOWED_AUDIO_MIMES = {
    "audio/ogg",
    "audio/opus",
    "audio/webm",
    "audio/mp4",
    "audio/mpeg",
    "audio/mp3",
    "audio/wav",
    "audio/x-wav",
    "audio/wave",
}

LANG_CODES: dict[str, str] = {
    "en": "en-IN",
    "ta": "ta-IN",
    "kn": "kn-IN",
    "hi": "hi-IN",
}


class SpeechFailed(Exception):
    """Speech service rejected or failed the request. Carries no key or user text."""


@dataclass(frozen=True, repr=False)  # never include api_key in repr or logs
class SpeechConfig:
    api_key: str
    base_url: str = DEFAULT_BASE_URL
    stt_model: str = DEFAULT_STT_MODEL
    tts_model: str = DEFAULT_TTS_MODEL
    speaker: str = DEFAULT_TTS_SPEAKER

    @classmethod
    def from_env(cls) -> "SpeechConfig | None":
        api_key = os.environ.get(API_KEY_ENV, "").strip()
        if not api_key:
            return None
        base_url = (os.environ.get(API_URL_ENV) or DEFAULT_BASE_URL).strip().rstrip("/")
        stt_model = (os.environ.get(STT_MODEL_ENV) or DEFAULT_STT_MODEL).strip()
        tts_model = (os.environ.get(TTS_MODEL_ENV) or DEFAULT_TTS_MODEL).strip()
        speaker = (os.environ.get(TTS_SPEAKER_ENV) or DEFAULT_TTS_SPEAKER).strip()
        return cls(
            api_key=api_key,
            base_url=base_url,
            stt_model=stt_model,
            tts_model=tts_model,
            speaker=speaker,
        )


class SpeechProvider(Protocol):
    name: str

    def transcribe(
        self,
        audio: bytes,
        *,
        filename: str = "voice.ogg",
        mime: str = "audio/ogg",
        lang: str = "en",
    ) -> str: ...

    def synthesize(
        self, text: str, *, lang: str = "en", codec: Literal["opus", "mp3", "wav"] = "opus"
    ) -> tuple[bytes, str]: ...


@dataclass(frozen=True, repr=False)  # never include api_key in repr or logs
class GeminiSpeechConfig:
    api_key: str
    stt_model: str = DEFAULT_GEMINI_STT_MODEL
    tts_model: str = DEFAULT_GEMINI_TTS_MODEL
    voice_name: str = DEFAULT_GEMINI_TTS_VOICE

    @classmethod
    def from_env(cls) -> "GeminiSpeechConfig | None":
        api_key = os.environ.get("GEMINI_API_KEY", "").strip()
        if not api_key:
            return None
        stt_model = (
            os.environ.get(GEMINI_STT_MODEL_ENV)
            or os.environ.get("GEMINI_MODEL_TEXT")
            or DEFAULT_GEMINI_STT_MODEL
        ).strip()
        tts_model = (os.environ.get(GEMINI_TTS_MODEL_ENV) or DEFAULT_GEMINI_TTS_MODEL).strip()
        voice_name = (os.environ.get(GEMINI_TTS_VOICE_ENV) or DEFAULT_GEMINI_TTS_VOICE).strip()
        return cls(
            api_key=api_key,
            stt_model=stt_model,
            tts_model=tts_model,
            voice_name=voice_name,
        )


def _parse_pcm_rate(mime_type: str | None, default: int = DEFAULT_SAMPLE_RATE) -> int:
    if mime_type and (m := re.search(r"rate=(\d+)", mime_type)):
        parsed = int(m.group(1))
        if 8000 <= parsed <= 48000:
            return parsed
    return default


def _pcm_to_wav(pcm: bytes, sample_rate: int = DEFAULT_SAMPLE_RATE) -> bytes:
    buf = io.BytesIO()
    with wave.open(buf, "wb") as wf:
        wf.setnchannels(1)
        wf.setsampwidth(2)  # 16-bit signed PCM
        wf.setframerate(sample_rate)
        wf.writeframes(pcm)
    return buf.getvalue()


class GeminiSpeech:
    """Gemini speech-to-text and text-to-speech behind SpeechProvider."""

    name = "gemini"

    def __init__(self, config: GeminiSpeechConfig, client: Any | None = None) -> None:
        self.config = config
        self._client = client

    def _genai(self) -> tuple[Any, Any]:
        from google import genai
        from google.genai import types

        if self._client is None:
            self._client = genai.Client(
                api_key=self.config.api_key,
                http_options=types.HttpOptions(timeout=int(TIMEOUT * 1000)),
            )
        return self._client, types

    @staticmethod
    def _ensure_allowed() -> None:
        if AgentSettings.from_env().kill_switch:
            raise SpeechFailed("speech: paused")

    def transcribe(
        self,
        audio: bytes,
        *,
        filename: str = "voice.ogg",
        mime: str = "audio/ogg",
        lang: str = "en",
    ) -> str:
        del filename  # unused by Part.from_bytes; kept for SpeechProvider signature
        self._ensure_allowed()
        if not audio or len(audio) > MAX_VOICE_BYTES:
            raise SpeechFailed("stt: invalid audio size")
        clean_mime = mime.split(";", 1)[0].strip().lower() or "audio/ogg"
        locale_tag = LANG_CODES.get(lang, "en-IN")
        client, types = self._genai()
        instruction = (
            f"Transcribe this short Indian small-business voice query verbatim in {locale_tag}. "
            "Preserve all invoice numbers, tax amounts, and GSTINs as digits. "
            "Return only the transcript text with no quotes or explanation."
        )
        try:
            resp = client.models.generate_content(
                model=self.config.stt_model,
                contents=[types.Part.from_bytes(data=audio, mime_type=clean_mime), instruction],
                config=types.GenerateContentConfig(temperature=0, max_output_tokens=256),
            )
            transcript = " ".join(str(getattr(resp, "text", "") or "").split()).strip()
        except Exception as exc:
            raise SpeechFailed(f"stt: {type(exc).__name__}") from None
        return transcript[:MAX_TRANSCRIPT_CHARS]

    def synthesize(
        self,
        text: str,
        *,
        lang: str = "en",
        codec: Literal["opus", "mp3", "wav"] = "wav",
    ) -> tuple[bytes, str]:
        del codec  # Gemini outputs 24kHz PCM wrapped as audio/wav without external binaries
        self._ensure_allowed()
        clipped = " ".join(text.split()).strip()[:MAX_TTS_CHARS]
        if not clipped:
            raise SpeechFailed("tts: empty text")
        client, types = self._genai()
        try:
            resp = client.models.generate_content(
                model=self.config.tts_model,
                contents=clipped,
                config=types.GenerateContentConfig(
                    response_modalities=["AUDIO"],
                    speech_config=types.SpeechConfig(
                        voice_config=types.VoiceConfig(
                            prebuilt_voice_config=types.PrebuiltVoiceConfig(
                                voice_name=self.config.voice_name
                            )
                        ),
                        language_code=LANG_CODES.get(lang, "en-IN"),
                    ),
                ),
            )
        except Exception as exc:
            raise SpeechFailed(f"tts: {type(exc).__name__}") from None
        for cand in getattr(resp, "candidates", None) or ():
            content = getattr(cand, "content", None)
            for part in getattr(content, "parts", None) or ():
                inline = getattr(part, "inline_data", None)
                raw = getattr(inline, "data", None) if inline else None
                if raw:
                    if isinstance(raw, str):
                        raw = base64.b64decode(raw, validate=True)
                    part_mime = (getattr(inline, "mime_type", None) or "").lower()
                    if "wav" in part_mime or "mpeg" in part_mime or "ogg" in part_mime:
                        return bytes(raw), part_mime.split(";", 1)[0]
                    return _pcm_to_wav(bytes(raw), _parse_pcm_rate(part_mime)), "audio/wav"
        raise SpeechFailed("tts: missing audio")


def speech_from_env(*, prefer_gemini: bool = False) -> SpeechProvider | None:
    """Resolve active SpeechProvider from SPEECH_PROVIDER (`auto` | `gemini` | `sarvam` | `off`)."""
    mode = (os.environ.get(SPEECH_PROVIDER_ENV) or "auto").strip().lower()
    if mode == "off":
        return None
    if mode == "gemini":
        cfg = GeminiSpeechConfig.from_env()
        return GeminiSpeech(cfg) if cfg else None
    if mode == "sarvam":
        cfg = SpeechConfig.from_env()
        return SarvamSpeech(cfg) if cfg else None
    if prefer_gemini:
        if gcfg := GeminiSpeechConfig.from_env():
            return GeminiSpeech(gcfg)
        if scfg := SpeechConfig.from_env():
            return SarvamSpeech(scfg)
        return None
    if scfg := SpeechConfig.from_env():
        return SarvamSpeech(scfg)
    if gcfg := GeminiSpeechConfig.from_env():
        return GeminiSpeech(gcfg)
    return None


class SarvamSpeech:
    """Sarvam REST client (`saaras:v4` STT + `bulbul:v3` TTS)."""

    name = "sarvam"

    def __init__(self, config: SpeechConfig, http: httpx.Client | None = None) -> None:
        self.config = config
        self.http = http or httpx.Client(timeout=TIMEOUT)

    def _headers(self) -> dict[str, str]:
        return {"api-subscription-key": self.config.api_key}

    def transcribe(
        self,
        audio: bytes,
        *,
        filename: str = "voice.ogg",
        mime: str = "audio/ogg",
        lang: str = "en",
    ) -> str:
        language_code = LANG_CODES.get(lang, "unknown")
        data: dict[str, str] = {
            "model": self.config.stt_model,
            "language_code": language_code,
        }
        if self.config.stt_model.startswith("saaras"):
            data["mode"] = "transcribe"
        try:
            response = self.http.post(
                f"{self.config.base_url}/speech-to-text",
                headers=self._headers(),
                data=data,
                files={"file": (filename or "voice.ogg", audio, mime or "audio/ogg")},
            )
            payload = response.json()
        except (httpx.HTTPError, ValueError) as exc:
            raise SpeechFailed(f"stt: {type(exc).__name__}") from None
        if response.status_code != 200 or not isinstance(payload, dict):
            raise SpeechFailed(f"stt: HTTP {response.status_code}")
        transcript = " ".join(str(payload.get("transcript") or "").split()).strip()
        return transcript[:MAX_TRANSCRIPT_CHARS]

    def synthesize(
        self,
        text: str,
        *,
        lang: str = "en",
        codec: Literal["opus", "mp3", "wav"] = "opus",
    ) -> tuple[bytes, str]:
        clipped = " ".join(text.split()).strip()[:MAX_TTS_CHARS]
        if not clipped:
            raise SpeechFailed("tts: empty text")
        body = {
            "text": clipped,
            "target_language_code": LANG_CODES.get(lang, "en-IN"),
            "model": self.config.tts_model,
            "speaker": self.config.speaker,
            "output_audio_codec": codec,
            "speech_sample_rate": DEFAULT_SAMPLE_RATE,
        }
        try:
            response = self.http.post(
                f"{self.config.base_url}/text-to-speech",
                headers=self._headers(),
                json=body,
            )
            payload = response.json()
        except (httpx.HTTPError, ValueError) as exc:
            raise SpeechFailed(f"tts: {type(exc).__name__}") from None
        if response.status_code != 200 or not isinstance(payload, dict):
            raise SpeechFailed(f"tts: HTTP {response.status_code}")
        audios = payload.get("audios")
        if not isinstance(audios, list) or not audios or not isinstance(audios[0], str):
            raise SpeechFailed("tts: missing audio")
        try:
            raw = base64.b64decode(audios[0], validate=True)
        except (binascii.Error, ValueError):
            raise SpeechFailed("tts: invalid base64") from None
        mime = "audio/ogg" if codec == "opus" else "audio/mpeg"
        return raw, mime
