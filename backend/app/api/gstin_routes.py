"""POST /api/gstin/check (S2, PR 9.0). It must never become a free lookup proxy:

- only a signed-in person of the business. Until real sign-in exists that is the demo header,
  for sample businesses only (decision D2);
- a supplier GSTIN is accepted only if it is the one read from a bill that business uploaded;
- a limit per person and per caller address (`RATE_LIMIT_GSTIN_PER_HOUR`).

Providers are asked only if the environment switches them on (`GSTIN_PROVIDER`), behind the
cache, consent and the daily cap on live calls (app/gstin_verify/service.py). Otherwise the
answer is offline.
"""

from typing import Annotated

from fastapi import APIRouter, Depends, HTTPException, Request
from sqlmodel import Session, select

from app.api.models.gstin import GstinCheckIn, GstinCheckOut
from app.api.routes import PacksDep, SessionDep
from app.api.story_routes import PersonHeader, demo_person
from app.db.models import Client, Document, Extraction
from app.gstin_verify.port import GstinProvider
from app.gstin_verify.service import check_gstin_for
from app.gstin_verify.settings import GstinSettings, providers_from_env
from app.ratelimit import Limit, limiter, per_hour

GSTIN_CHECKS = Limit("RATE_LIMIT_GSTIN_PER_HOUR", "GSTIN checks")
per_hour(GSTIN_CHECKS)  # a non-numeric limit stops startup
GstinSettings.from_env()  # so does an unknown provider or a cap that is not a number

router = APIRouter(prefix="/api")


def get_gstin_providers() -> list[GstinProvider]:
    """Tests override this with providers on recorded fixtures; CI never makes a live call."""
    return providers_from_env()


ProvidersDep = Annotated[list[GstinProvider], Depends(get_gstin_providers)]


def _require_on_bill(session: Session, client: Client, document_id: int | None, gstin: str) -> None:
    if document_id is None:
        raise HTTPException(status_code=422, detail="documentId is required for a supplier GSTIN")
    doc = session.get(Document, document_id)
    if doc is None or doc.client_id != client.id:  # other businesses' bills look absent
        raise HTTPException(status_code=404, detail="document not found")
    stmt = select(Extraction).where(Extraction.document_id == doc.id)
    latest = session.exec(stmt.order_by(Extraction.version.desc())).first()
    read = ((latest.fields if latest else {}).get("supplier_gstin") or {}).get("value")
    if str(read or "").strip().upper() != gstin:
        raise HTTPException(status_code=422, detail="that is not the supplier GSTIN on this bill")


@router.post("/gstin/check", response_model=GstinCheckOut, tags=["gstin"])
def post_gstin_check(
    request: Request,
    body: GstinCheckIn,
    session: SessionDep,
    packs: PacksDep,
    providers: ProvidersDep,
    x_person_id: PersonHeader = None,
) -> GstinCheckOut:
    """Check the owner's own GSTIN at onboarding, or a supplier GSTIN on an uploaded bill.
    The result is labelled `live`, `test` or `offline`."""
    client, person = demo_person(session, body.business_id, x_person_id)
    limiter.acquire(request, GSTIN_CHECKS, client.id, who=f"person:{client.id}:{person.slug}")
    if body.subject == "supplier_on_bill":
        _require_on_bill(session, client, body.document_id, body.gstin)
    return check_gstin_for(
        session, client, person, body, packs, GstinSettings.from_env(), providers
    )
