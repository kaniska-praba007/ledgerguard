"""A short-lived link to the image of one uploaded bill, so a browser <img> can load it without the
sign-in header. Signed like the supplier link, with SUPPLIER_LINK_SECRET: it names one document of
one business copy and the second it stops working, and none of that can be changed."""

import hmac
import os
import time
from hashlib import sha256

from sqlmodel import Session

from app.db.models import Client, Document
from app.passports.supplier_page import SECRET_ENV, BadLink, Gone, NotConfigured, NotSample

# A link lasts between one and two of these. Expiry is rounded to a step, so the snapshot gives
# the same URL for a while and the browser can reuse the image.
STEP_SECONDS = 15 * 60


class Expired(Exception):
    pass


def _signature(secret: str, client: Client, document_id: int, expires: int) -> str:
    # "bill-image" first, so a supplier link's signature can never pass here, nor this one there
    message = f"bill-image|{client.slug}|{document_id}|{expires}".encode()
    return hmac.new(secret.encode(), message, sha256).hexdigest()[:32]


def token_for(client: Client, document_id: int) -> str:
    secret = os.environ.get(SECRET_ENV, "")
    if not secret:
        raise NotConfigured
    expires = (int(time.time()) // STEP_SECONDS + 2) * STEP_SECONDS
    return f"{document_id}.{expires}.{_signature(secret, client, document_id, expires)}"


def image_url(client: Client, document_id: int) -> str:
    """Absolute where the server knows its own address (Render sets RENDER_EXTERNAL_URL), as the
    web app is on another host. With no secret, the plain route, which needs the header."""
    try:
        token = token_for(client, document_id)
    except NotConfigured:
        return f"/documents/{document_id}/file"
    base = os.environ.get("PUBLIC_API_URL") or os.environ.get("RENDER_EXTERNAL_URL") or ""
    return f"{base.rstrip('/')}/bill-images/{token}"


def read_token(session: Session, token: str) -> Document:
    secret = os.environ.get(SECRET_ENV, "")
    if not secret:
        raise NotConfigured
    try:
        first, second, signature = token.split(".")
        document_id, expires = int(first), int(second)
        document = session.get(Document, document_id)
    except (ValueError, OverflowError):
        raise BadLink from None
    client = session.get(Client, document.client_id) if document else None
    if client is None:
        raise BadLink
    expected = _signature(secret, client, document_id, expires)
    if not hmac.compare_digest(expected.encode(), signature.encode()):
        raise BadLink
    if time.time() >= expires:
        raise Expired
    if client.retired_at:
        raise Gone
    if not client.is_sample:
        raise NotSample
    return document
