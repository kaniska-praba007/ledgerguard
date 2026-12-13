"""A person's own chat app (S3, PR 7): connecting it, and Telegram's webhook.

Connecting is only for a signed-in person, for themselves. Until real sign-in exists that is the
demo header, so only people of a sample business can connect a chat (decision D2).
"""

from datetime import UTC, datetime
from typing import Annotated

from fastapi import APIRouter, BackgroundTasks, Depends, HTTPException, Request

from app.api.access import PersonHeader
from app.api.models.channels import ChannelLinkCode, ChannelName, LinkedChannel, MyChannels
from app.api.routes import PacksDep, SessionDep
from app.api.story_routes import LoopRuntimeDep
from app.channels import links
from app.channels.bot import handle_update
from app.channels.deps import SpeechDep, TelegramDep, get_reader
from app.channels.telegram import link_ttl
from app.db.models import Client, User
from app.passports.people import signed_in
from app.passports.snapshot import business_id
from app.ratelimit import LINK_CODES, limiter
from app.runtime.port import AgentRuntime

router = APIRouter(prefix="/api")

MAX_UPDATE_BYTES = 1_000_000
ReaderDep = Annotated[AgentRuntime | None, Depends(get_reader)]


def _signed_in(session: SessionDep, person_id: str | None) -> tuple[Client, User]:
    found = signed_in(session, person_id) if person_id else None
    if found is None:
        raise HTTPException(status_code=401, detail="X-Person-Id must name a demo person")
    return found


def _mine(session: SessionDep, client: Client, user: User, available: bool) -> MyChannels:
    rows = links.of_person(session, "telegram", business_id(client), user.slug)
    return MyChannels(
        available=["telegram"] if available else [],
        linked=[
            LinkedChannel(channel="telegram", linked_at=_aware(r.created_at))
            for r in rows[-1:]  # one entry per channel: the newest chat
        ],
    )


def _aware(when: datetime) -> datetime:
    return when if when.tzinfo else when.replace(tzinfo=UTC)  # SQLite drops the zone


@router.get("/me/channels", response_model=MyChannels, tags=["channels"])
def get_my_channels(
    session: SessionDep, telegram: TelegramDep, x_person_id: PersonHeader = None
) -> MyChannels:
    """What can be connected here, and what this person has connected."""
    client, user = _signed_in(session, x_person_id)
    return _mine(session, client, user, telegram is not None)


@router.post("/me/channels/telegram/link", response_model=ChannelLinkCode, tags=["channels"])
def post_telegram_link(
    request: Request,
    session: SessionDep,
    telegram: TelegramDep,
    x_person_id: PersonHeader = None,
) -> ChannelLinkCode:
    """A new one-time code. 429: too many codes. 503: Telegram is not set up on this server."""
    client, user = _signed_in(session, x_person_id)
    if telegram is None:
        raise HTTPException(status_code=503, detail="Telegram is not set up on this server")
    limiter.acquire(request, LINK_CODES, client.id, who=f"person:{user.slug}")
    code, expires = links.new_code(session, "telegram", business_id(client), user.slug, link_ttl())
    session.commit()
    return ChannelLinkCode(code=code, deep_link=telegram.deep_link(code), expires_at=expires)


@router.delete("/me/channels/{channel}", response_model=MyChannels, tags=["channels"])
def delete_my_channel(
    channel: ChannelName,
    session: SessionDep,
    telegram: TelegramDep,
    x_person_id: PersonHeader = None,
) -> MyChannels:
    """Disconnect this person's chats. Nothing more is sent to them."""
    client, user = _signed_in(session, x_person_id)
    chats = [r.chat_id for r in links.of_person(session, channel, business_id(client), user.slug)]
    for chat_id in chats:
        links.unlink(session, channel, chat_id)
    client, user = _signed_in(session, x_person_id)  # re-read after the commits
    return _mine(session, client, user, telegram is not None)


@router.post("/channels/telegram/webhook", include_in_schema=False)
async def telegram_webhook(
    request: Request,
    background: BackgroundTasks,
    session: SessionDep,
    packs: PacksDep,
    runtime: LoopRuntimeDep,
    telegram: TelegramDep,
    reader: ReaderDep,
    speech: SpeechDep,
) -> dict[str, bool]:
    """Telegram's updates. The secret is checked before the body is read; the work is done after
    the answer, so that Telegram is not kept waiting and does not send the update again."""
    if telegram is None:
        raise HTTPException(status_code=503, detail="Telegram is not set up on this server")
    if not telegram.verify(request.headers):
        raise HTTPException(status_code=401, detail="not from Telegram")
    body = bytearray()
    async for chunk in request.stream():
        body += chunk
        if len(body) > MAX_UPDATE_BYTES:
            raise HTTPException(status_code=413, detail="too large")
    event = telegram.parse(bytes(body))
    if event is not None:
        background.add_task(
            handle_update,
            session.get_bind(),
            event,
            adapter=telegram,
            packs=packs,
            runtime=runtime,
            reader=lambda: reader,
            speech=speech,
        )
    return {"ok": True}
