"""A person's own chat app (S3, PR 7.0: the contract; the Telegram bot answers it in PR 7a).

Only a signed-in person, for themselves. Until real sign-in exists that is the demo header, so
only people of a sample business can connect a chat (decision D2).
"""

from fastapi import APIRouter, HTTPException

from app.api.models.channels import ChannelLinkCode, ChannelName, MyChannels
from app.api.routes import SessionDep
from app.api.story_routes import PersonHeader
from app.passports.people import signed_in

router = APIRouter(prefix="/api")


def _not_yet(session: SessionDep, person_id: str | None) -> HTTPException:
    if not person_id or signed_in(session, person_id) is None:
        return HTTPException(status_code=401, detail="X-Person-Id must name a demo person")
    return HTTPException(status_code=501, detail="chat channels arrive with the Telegram bot")


@router.get("/me/channels", response_model=MyChannels, tags=["channels"])
def get_my_channels(session: SessionDep, x_person_id: PersonHeader = None) -> MyChannels:
    """What can be connected here, and what this person has connected."""
    raise _not_yet(session, x_person_id)


@router.post("/me/channels/telegram/link", response_model=ChannelLinkCode, tags=["channels"])
def post_telegram_link(session: SessionDep, x_person_id: PersonHeader = None) -> ChannelLinkCode:
    """A new one-time code. 429: too many codes. 503: Telegram is not set up on this server."""
    raise _not_yet(session, x_person_id)


@router.delete("/me/channels/{channel}", response_model=MyChannels, tags=["channels"])
def delete_my_channel(
    channel: ChannelName, session: SessionDep, x_person_id: PersonHeader = None
) -> MyChannels:
    """Disconnect this person's chat. Nothing more is sent to it."""
    raise _not_yet(session, x_person_id)
