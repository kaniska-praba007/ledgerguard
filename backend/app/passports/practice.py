"""Practice uploads. In demo mode, a file uploaded to a sample business is read and checked like
any other, DUPLICATE included, but never joins the sample month: no figure, case or snapshot
sees it, so the demo's numbers stay what the story says. A real business's uploads count.

The sample's own bills carry a data badge, set by the sample loader. An upload has none."""

from typing import Any

from sqlalchemy import true
from sqlmodel import Session

from app.db.models import Client, Document
from app.runtime.catch_up import demo_mode

# how the chat names a sample business; any other goes by its full name
SHORT_NAMES = {"sri-murugan": "Sri Murugan"}


def _practising(client: Client | None) -> bool:
    return client is not None and client.is_sample and demo_mode()


def is_practice(session: Session, document: Document) -> bool:
    return document.badge is None and _practising(session.get(Client, document.client_id))


def counted(session: Session, client_id: int) -> Any:
    """For a `where` on documents: those that belong to the business's books."""
    if _practising(session.get(Client, client_id)):
        return Document.badge.is_not(None)
    return true()


def short_name(client: Client) -> str:
    return SHORT_NAMES.get(client.sample_of or client.slug or "", client.name)
