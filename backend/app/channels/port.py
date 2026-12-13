"""The channel port."""

from collections.abc import Mapping
from dataclasses import dataclass
from typing import Literal, Protocol


@dataclass(frozen=True)
class InboundFile:
    ref: str  # the channel's own id for the file
    size: int | None  # as reported by the channel; checked again on the bytes
    name: str
    duration: int | None = None
    mime: str = ""


@dataclass(frozen=True)
class InboundEvent:
    update_id: str
    chat_id: str
    kind: Literal["command", "text", "file", "button", "voice"]
    command: str = ""  # without the slash, lower case
    args: str = ""
    file: InboundFile | None = None
    button: str = ""  # the id a pressed button carried
    press_id: str = ""  # to tell the channel the press arrived


@dataclass(frozen=True)
class Button:
    id: str
    label: str


@dataclass(frozen=True)
class OutboundMessage:
    text: str
    buttons: tuple[tuple[Button, ...], ...] = ()  # rows


class SendFailed(Exception):
    """The channel did not take the message. Carries no message text and no token."""


class Unreachable(SendFailed):
    """The person blocked the bot or left: stop sending."""


class ChannelAdapter(Protocol):
    name: str

    def verify(self, headers: Mapping[str, str]) -> bool: ...

    def parse(self, body: bytes) -> InboundEvent | None: ...

    def send(self, chat_id: str, message: OutboundMessage) -> None: ...

    def acknowledge(self, press_id: str) -> None: ...

    def download(self, ref: str, max_bytes: int) -> bytes:
        """Raises FileTooLarge past `max_bytes`."""
        ...
