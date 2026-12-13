"""Sarvam AI speech-to-text and text-to-speech for voice notes.

Nothing here logs transcripts, spoken replies, audio bytes, or `SARVAM_API_KEY`.
"""

import base64
import binascii
import logging
import os
from dataclasses import dataclass
from typing import Literal, Protocol

import httpx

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
        self, text: str, *, lang: str = "en", codec: Literal["opus", "mp3"] = "opus"
    ) -> tuple[bytes, str]: ...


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
        codec: Literal["opus", "mp3"] = "opus",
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
