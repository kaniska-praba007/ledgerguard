"""Ask Kaaval (S3, PR 10.0: the contract; the answers arrive in PR 10a).

Only a signed-in person, about their own business.
"""

from fastapi import APIRouter, HTTPException

from app.api.models.story import Answer, AskIn
from app.api.routes import SessionDep
from app.api.story_routes import AsOf, PersonHeader
from app.passports.people import signed_in

router = APIRouter(prefix="/api")


@router.post("/businesses/{business_id}/ask", response_model=Answer, tags=["ask"])
def post_ask(
    business_id: str,
    body: AskIn,
    session: SessionDep,
    as_of: AsOf = None,
    x_person_id: PersonHeader = None,
) -> Answer:
    """A question about this business, answered from its own facts with citations. Eligibility,
    legal advice and filing are refused. 401: not a person of this business. 429: too many
    questions."""
    if not x_person_id or signed_in(session, x_person_id) is None:
        raise HTTPException(status_code=401, detail="X-Person-Id must name a demo person")
    raise HTTPException(status_code=501, detail="Ask Kaaval arrives in the next release")
