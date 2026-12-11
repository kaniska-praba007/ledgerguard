"""Ask Kaaval (S3, PR 10a). Only a signed-in person, about their own business."""

from fastapi import APIRouter, Request

from app.agents.budget import AgentSettings
from app.api.models.story import Answer, AskIn
from app.api.routes import PacksDep, SessionDep
from app.api.story_routes import AsOf, LoopRuntimeDep, PersonHeader, demo_person, snapshot_as_of
from app.passports.ask import answer
from app.passports.people import language_of
from app.ratelimit import ASKS, limiter

router = APIRouter(prefix="/api")


@router.post("/businesses/{business_id}/ask", response_model=Answer, tags=["ask"])
def post_ask(
    request: Request,
    business_id: str,
    body: AskIn,
    session: SessionDep,
    packs: PacksDep,
    runtime: LoopRuntimeDep,
    as_of: AsOf = None,
    x_person_id: PersonHeader = None,
) -> Answer:
    """A question about this business, answered from its own facts with citations. Eligibility,
    legal advice and filing are refused. 401: not a person of this business. 429: too many
    questions."""
    client, user = demo_person(session, business_id, x_person_id)
    limiter.acquire(request, ASKS, client.id, who=f"user:{user.id}")
    lang = body.lang or language_of(session, user)
    snapshot = snapshot_as_of(session, client, as_of, packs)
    return answer(
        session,
        client,
        snapshot,
        body.question,
        lang,
        packs=packs,
        settings=AgentSettings.from_env(),
        runtime=runtime,
    )
