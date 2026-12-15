"""Telegram, through the Bot API (https://core.telegram.org/bots/api, read 11 Dec 2026).

The bot token is part of every request's URL, so nothing here lets a URL reach a log or an
exception message, and the HTTP library's own request log is redacted.
"""

import hmac
import json
import logging
import os
import re
from collections.abc import Mapping
from dataclasses import dataclass
from datetime import timedelta
from typing import Any

import httpx

from app.channels.port import (
    InboundEvent,
    InboundFile,
    OutboundMessage,
    SendFailed,
    Unreachable,
)
from app.storage import FileTooLarge

API = "https://api.telegram.org"
TOKEN_ENV = "TELEGRAM_BOT_TOKEN"
SECRET_ENV = "TELEGRAM_WEBHOOK_SECRET"
USERNAME_ENV = "TELEGRAM_BOT_USERNAME"
TTL_ENV = "CHANNEL_LINK_TTL_MIN"
SECRET_HEADER = "x-telegram-bot-api-secret-token"
MAX_TEXT = 4096
MAX_CAPTION = 1024
TIMEOUT = 20.0

_TOKEN_IN_URL = re.compile(r"/bot[^/\s\"']+")


class _RedactToken(logging.Filter):
    def filter(self, record: logging.LogRecord) -> bool:
        message = record.getMessage()
        if "api.telegram.org" in message:
            record.msg, record.args = _TOKEN_IN_URL.sub("/bot<redacted>", message), ()
        return True


logging.getLogger("httpx").addFilter(_RedactToken())


@dataclass(frozen=True, repr=False)  # no repr: it would print the token
class TelegramConfig:
    token: str
    secret: str
    username: str  # the bot's @name, without the @

    @classmethod
    def from_env(cls) -> "TelegramConfig | None":
        """None unless all three are set: then Telegram is off."""
        values = [os.environ.get(n, "").strip() for n in (TOKEN_ENV, SECRET_ENV, USERNAME_ENV)]
        if not all(values):
            return None
        token, secret, username = values
        return cls(token, secret, username.lstrip("@"))


def link_ttl() -> timedelta:
    return timedelta(minutes=int(os.environ.get(TTL_ENV) or 10))


class TelegramAdapter:
    name = "telegram"

    def __init__(self, config: TelegramConfig, http: httpx.Client | None = None) -> None:
        self.config = config
        self.http = http or httpx.Client(timeout=TIMEOUT)

    def deep_link(self, code: str) -> str:
        return f"https://t.me/{self.config.username}?start={code}"

    # ---------- in ----------

    def verify(self, headers: Mapping[str, str]) -> bool:
        """The secret we gave setWebhook, compared in constant time."""
        given = headers.get(SECRET_HEADER, "")
        return hmac.compare_digest(given.encode(), self.config.secret.encode())

    def parse(self, body: bytes) -> InboundEvent | None:
        """None for anything we don't handle, including every chat that is not private."""
        try:
            update = json.loads(body)
            update_id = str(int(update["update_id"]))
            if press := update.get("callback_query"):
                chat = press["message"]["chat"]
                if chat["type"] != "private" or press["from"]["id"] != chat["id"]:
                    return None
                return InboundEvent(
                    update_id,
                    str(chat["id"]),
                    "button",
                    button=str(press.get("data") or ""),
                    press_id=str(press["id"]),
                )
            message = update["message"]
            chat = message["chat"]
            if chat["type"] != "private":
                return None
            chat_id = str(chat["id"])
            if voice := message.get("voice"):
                file = InboundFile(
                    voice["file_id"],
                    voice.get("file_size"),
                    "voice.ogg",
                    duration=voice.get("duration"),
                    mime=str(voice.get("mime_type") or "audio/ogg"),
                )
                return InboundEvent(update_id, chat_id, "voice", file=file)
            if audio := message.get("audio"):
                file = InboundFile(
                    audio["file_id"],
                    audio.get("file_size"),
                    str(audio.get("file_name") or "voice.ogg")[:200],
                    duration=audio.get("duration"),
                    mime=str(audio.get("mime_type") or "audio/ogg"),
                )
                return InboundEvent(update_id, chat_id, "voice", file=file)
            if photos := message.get("photo"):  # several sizes; the last is the largest
                best = photos[-1]
                file = InboundFile(best["file_id"], best.get("file_size"), "photo.jpg")
                return InboundEvent(update_id, chat_id, "file", file=file)
            if document := message.get("document"):
                file = InboundFile(
                    document["file_id"],
                    document.get("file_size"),
                    str(document.get("file_name") or "bill")[:200],
                )
                return InboundEvent(update_id, chat_id, "file", file=file)
            text = str(message.get("text") or "").strip()
            if text.startswith("/"):
                head, _, args = text[1:].partition(" ")
                command = head.partition("@")[0].lower()
                return InboundEvent(
                    update_id, chat_id, "command", command=command, args=args.strip()
                )
            return InboundEvent(update_id, chat_id, "text")  # the words are not kept
        except (ValueError, KeyError, TypeError, IndexError, AttributeError):
            return None

    # ---------- out ----------

    def _post(self, method: str, **kwargs: Any) -> Any:
        try:
            response = self.http.post(f"{API}/bot{self.config.token}/{method}", **kwargs)
            body = response.json()
        except (httpx.HTTPError, ValueError) as exc:
            raise SendFailed(f"{method}: {type(exc).__name__}") from None
        if response.status_code == 403:
            raise Unreachable(f"{method}: HTTP 403")
        if response.status_code != 200 or not body.get("ok"):
            raise SendFailed(f"{method}: HTTP {response.status_code}")
        return body.get("result")

    def _call(self, method: str, payload: dict[str, Any]) -> Any:
        return self._post(method, json=payload)

    def send(self, chat_id: str, message: OutboundMessage) -> None:
        payload: dict[str, Any] = {"chat_id": chat_id, "text": message.text[:MAX_TEXT]}
        if message.buttons:
            payload["reply_markup"] = {
                "inline_keyboard": [
                    [{"text": b.label, "callback_data": b.id} for b in row]
                    for row in message.buttons
                ]
            }
        self._call("sendMessage", payload)

    def send_voice(
        self,
        chat_id: str,
        audio: bytes,
        caption: str = "",
        filename: str = "kaaval.ogg",
        mime: str = "audio/ogg",
    ) -> None:
        data = {"chat_id": chat_id}
        if caption:
            data["caption"] = caption[:MAX_CAPTION]
        self._post(
            "sendVoice",
            data=data,
            files={"voice": (filename, audio, mime)},
        )

    def send_audio(
        self,
        chat_id: str,
        audio: bytes,
        caption: str = "",
        filename: str = "kaaval.wav",
        mime: str = "audio/wav",
    ) -> None:
        data = {"chat_id": chat_id}
        if caption:
            data["caption"] = caption[:MAX_CAPTION]
        self._post(
            "sendAudio",
            data=data,
            files={"audio": (filename, audio, mime)},
        )

    def acknowledge(self, press_id: str) -> None:
        self._call("answerCallbackQuery", {"callback_query_id": press_id})

    def download(self, ref: str, max_bytes: int) -> bytes:
        found = self._call("getFile", {"file_id": ref})
        if (found.get("file_size") or 0) > max_bytes:
            raise FileTooLarge("the file is too large")
        url = f"{API}/file/bot{self.config.token}/{found['file_path']}"
        data = bytearray()
        try:
            with self.http.stream("GET", url) as response:
                if response.status_code != 200:
                    raise SendFailed(f"download: HTTP {response.status_code}")
                for chunk in response.iter_bytes():
                    data += chunk
                    if len(data) > max_bytes:
                        raise FileTooLarge("the file is too large")
        except httpx.HTTPError as exc:
            raise SendFailed(f"download: {type(exc).__name__}") from None
        return bytes(data)
