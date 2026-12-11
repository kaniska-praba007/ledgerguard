"""GET /api/audit/verify?chain=: recompute one audit chain, for anyone to check.

Sample businesses only (their data is synthetic); any other chain looks absent. Limited per
caller (`RATE_LIMIT_AUDIT_PER_HOUR`). The answer holds no payload, actor or hash.
"""

from typing import Annotated

from fastapi import APIRouter, HTTPException, Query, Request

from app.api.models.audit import AuditBreakOut, AuditVerifyOut
from app.api.routes import SessionDep
from app.audit.chain import chain_rows, first_break
from app.db.models import Client
from app.ratelimit import Limit, client_ip, limiter, per_hour

AUDIT_CHECKS = Limit("RATE_LIMIT_AUDIT_PER_HOUR", "audit checks")
per_hour(AUDIT_CHECKS)  # a non-numeric limit stops startup

router = APIRouter(prefix="/api")


@router.get("/audit/verify", response_model=AuditVerifyOut, tags=["audit"])
def get_audit_verify(
    request: Request,
    session: SessionDep,
    chain: Annotated[
        str,
        Query(min_length=1, max_length=80, description="A passport ref, or doc:<id>"),
    ],
) -> AuditVerifyOut:
    # counted before anything is looked up, so guessing chain names is limited too
    limiter.acquire(request, AUDIT_CHECKS, 0, who=f"audit:{client_ip(request)}")
    rows = chain_rows(session, chain)
    owner = session.get(Client, rows[0].client_id) if rows else None
    if owner is None or not owner.is_sample:
        raise HTTPException(status_code=404, detail="no such audit chain")
    broken = first_break(rows)
    return AuditVerifyOut(
        chain=chain,
        ok=broken is None,
        events=len(rows),
        first_break=broken
        and AuditBreakOut(seq=broken.seq, event_type=broken.event_type, reason=broken.reason),
    )
