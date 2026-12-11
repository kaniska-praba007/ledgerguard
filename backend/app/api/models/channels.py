"""A person connecting their own chat app (S3, PR 7.0). Mirrored in web/src/lib/story/types.ts.

WhatsApp is not here: it is how the business writes to a supplier, not a person's own chat.
"""

from typing import Literal

from pydantic import AwareDatetime, Field

from app.api.models.story import Contract

ChannelName = Literal["telegram"]


class LinkedChannel(Contract):
    channel: ChannelName
    linked_at: AwareDatetime


class MyChannels(Contract):
    available: list[ChannelName]  # set up on this server; empty: show no "Connect" button
    linked: list[LinkedChannel]  # this person's own


class ChannelLinkCode(Contract):
    """One use, short-lived. Opening `deepLink` and pressing Start connects that chat to the
    person who asked for the code, with that person's permissions and no others."""

    code: str = Field(pattern=r"^[A-Za-z0-9_-]{1,64}$")  # Telegram's start parameter
    deep_link: str  # https://t.me/<bot>?start=<code>
    expires_at: AwareDatetime
