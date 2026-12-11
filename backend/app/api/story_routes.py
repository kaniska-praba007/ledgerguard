"""Story contract routes (S2, PR 1): the REST mapping in docs/plans/S1-mock-v3.md §5, plus the
additions in docs/plans/S2-backend-for-mock-v3.md §2.3.

Bodies are 501 stubs until the PR that implements them, so the OpenAPI document already shows
the shapes lane C builds against. Imports work (PR 2), and so does the figures trace (PR 3).
The agent-run routes require the secret token (`AGENT_RUN_TOKEN`, sent as
`Authorization: Bearer <token>`) and answer 401 without it, before anything else. If the server has
no token configured, every call is 401.

Snapshot reads (decision D7): for sample businesses in DEMO_MODE only, a read may run the agent
steps due up to `as_of` without the token, each at most once per copy and replayed after that,
counted against the PROCESSING rate limit (app/runtime/catch_up.py). Real businesses never.

Who is calling (decision D2): until real sign-in exists, a person is chosen with the demo header
`X-Person-Id` (a person slug). It is accepted only for sample businesses, the response says
`demo: true`, and it is rejected for any real business.
"""

from datetime import UTC, date, datetime
from typing import Annotated

from fastapi import APIRouter, Depends, Header, HTTPException, Path, Query, Request, UploadFile
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer
from sqlmodel import Session, select

from app.agents.prompts import load_library
from app.agents.registry import load_registry
from app.api.models.story import (
    Action,
    ActionResult,
    AgentInfo,
    Case,
    DecisionView,
    DemoResetOut,
    FigureTrace,
    ImportOut,
    Me,
    Prefs,
    PromptRef,
    RunsResult,
    StorySnapshot,
    SupplierResponseIn,
    SupplierResponseOut,
    UploadKind,
)
from app.api.routes import IST, PacksDep, SessionDep
from app.db.enums import DataBadge, ImportKind, Role
from app.db.models import Client, User
from app.passports.businesses import find_business
from app.passports.importers import ImportRejected
from app.passports.imports import receive_import
from app.passports.month import build_month, data_window, to_trace
from app.ratelimit import UPLOADS, limiter
from app.runtime.catch_up import token_ok
from app.storage import MAX_UPLOAD_BYTES, FileTooLarge

router = APIRouter(prefix="/api")

_bearer = HTTPBearer(auto_error=False)

AsOf = Annotated[
    str | None,
    Query(
        pattern=r"^\d{4}-\d{2}-\d{2}$",
        description="Story date, yyyy-mm-dd (IST). Defaults to today; clamped to the data window.",
    ),
]
PersonHeader = Annotated[
    str | None,
    Header(
        alias="X-Person-Id",
        description="Demo sign-in (decision D2): a person slug. Sample businesses only.",
    ),
]


def _stub(pr: str) -> HTTPException:
    return HTTPException(status_code=501, detail=f"Contract only; implemented in {pr}")


def require_run_token(
    creds: Annotated[HTTPAuthorizationCredentials | None, Depends(_bearer)],
) -> None:
    """401 unless the bearer token equals AGENT_RUN_TOKEN (compared in constant time)."""
    given = creds.credentials if creds and creds.scheme.lower() == "bearer" else ""
    if not token_ok(given):
        raise HTTPException(
            status_code=401,
            detail="agent-run token required",
            headers={"WWW-Authenticate": "Bearer"},
        )


RunToken = Depends(require_run_token)


def demo_person(session: Session, business_id: str, person_id: str | None) -> tuple[Client, User]:
    """Decision D2: the `X-Person-Id` header signs in a person of a SAMPLE business only."""
    client = find_business(session, business_id)
    if client is None:
        raise HTTPException(status_code=404, detail="business not found")
    if not client.is_sample:
        raise HTTPException(
            status_code=403, detail="demo sign-in is accepted only for sample businesses"
        )
    user = None
    if person_id:
        stmt = select(User).where(User.client_id == client.id, User.slug == person_id)
        user = session.exec(stmt).first()
    if user is None:
        raise HTTPException(status_code=401, detail="X-Person-Id must name a person here")
    return client, user


# ---------- Read and write (§5) ----------


@router.get("/me", response_model=Me, tags=["story"])
def get_me(x_person_id: PersonHeader = None) -> Me:
    raise _stub("PR 5 (S2 snapshot and actions)")


@router.put("/me/prefs", response_model=Prefs, tags=["story"])
def put_prefs(prefs: Prefs, x_person_id: PersonHeader = None) -> Prefs:
    raise _stub("PR 5 (S2 snapshot and actions)")


@router.get("/businesses/{business_id}/snapshot", response_model=StorySnapshot, tags=["story"])
def get_snapshot(
    business_id: str, as_of: AsOf = None, x_person_id: PersonHeader = None
) -> StorySnapshot:
    raise _stub("PR 5 (S2 snapshot and actions)")


@router.get("/cases/{case_id}", response_model=Case, tags=["story"])
def get_case(case_id: str, as_of: AsOf = None, x_person_id: PersonHeader = None) -> Case:
    raise _stub("PR 5 (S2 snapshot and actions)")


@router.get("/decisions/{decision_id}", response_model=DecisionView, tags=["story"])
def get_decision(decision_id: str, x_person_id: PersonHeader = None) -> DecisionView:
    """ "Why did you do this?": a view of the Decision Card behind a step."""
    raise _stub("PR 5 (S2 snapshot and actions)")


@router.post("/businesses/{business_id}/actions", response_model=ActionResult, tags=["story"])
def post_action(
    business_id: str, action: Action, as_of: AsOf = None, x_person_id: PersonHeader = None
) -> ActionResult:
    """Records who and when. `as_of` (DEMO_MODE, sample businesses only) is the story date the
    action is filed under; the wall-clock time is recorded too."""
    raise _stub("PR 5 (S2 snapshot and actions)")


# ---------- Imports and figures ----------


@router.post("/businesses/{business_id}/imports", response_model=ImportOut, tags=["imports"])
def post_import(
    request: Request,
    business_id: str,
    kind: UploadKind,
    period: Annotated[str, Query(pattern=r"^\d{4}-(0[1-9]|1[0-2])$")],
    file: UploadFile,
    session: SessionDep,
    packs: PacksDep,
    x_person_id: PersonHeader = None,
) -> ImportOut:
    """GSTR-2B (portal JSON or Excel), IMS/2A view, GSTR-1 JSON or a sales register CSV. The
    original is stored with its SHA-256 and never edited. Bookkeeper only; sample businesses only
    until real sign-in exists. A file that cannot be read exactly is rejected whole (422)."""
    client, person = demo_person(session, business_id, x_person_id)
    if person.role != Role.BOOKKEEPER:
        raise HTTPException(status_code=403, detail="only the bookkeeper can import files")
    if kind not in set(ImportKind):
        raise HTTPException(status_code=422, detail=f"{kind} files cannot be imported")
    limiter.acquire(request, UPLOADS, client.id)
    today = datetime.now(UTC)
    try:
        batch = receive_import(
            session,
            client,
            kind=ImportKind(kind),
            period=period,
            filename=file.filename or "unnamed",
            data=file.file.read(MAX_UPLOAD_BYTES + 1),
            received_on=today.astimezone(IST).date(),
            received_by=person,
            badge=DataBadge.SAMPLE,  # only sample businesses get this far
            packs=packs,
            evaluated_on=today.date(),
        )
    except FileTooLarge:
        raise HTTPException(status_code=413, detail="the file is over 5 MB") from None
    except ImportRejected as exc:
        raise HTTPException(status_code=422, detail=str(exc)) from None
    sender = session.get(User, batch.received_by)
    out = ImportOut(
        id=f"import-{batch.id}",
        kind=batch.kind,
        period=batch.period,
        received_on=batch.received_on.isoformat(),
        by=sender.slug,
        badge=batch.badge,
        file_name=batch.original_filename,
        sha256=batch.sha256,
        record_count=batch.record_count,
        findings=batch.findings,
    )
    session.commit()
    return out


@router.get(
    "/businesses/{business_id}/figures/{period}/trace",
    response_model=FigureTrace,
    tags=["imports"],
)
def get_trace(
    business_id: str,
    period: Annotated[str, Path(pattern=r"^\d{4}-(0[1-9]|1[0-2])$")],
    session: SessionDep,
    packs: PacksDep,
    as_of: AsOf = None,
) -> FigureTrace:
    """Why each of the month's numbers is what it is: every sale, bill, record and set-off step,
    whether it counts and why. Sample businesses only until real sign-in exists. `as_of` is held
    inside the dates the business has files for."""
    client = find_business(session, business_id)
    if client is None:
        raise HTTPException(status_code=404, detail="business not found")
    if not client.is_sample:
        raise HTTPException(status_code=403, detail="available only for sample businesses")
    window = data_window(session, client.id)
    if window is None:
        raise HTTPException(status_code=404, detail="no government list has been imported yet")
    try:
        day = date.fromisoformat(as_of) if as_of else datetime.now(IST).date()
    except ValueError:
        raise HTTPException(status_code=422, detail="as_of is not a date") from None
    day = min(max(day, window[0]), window[1])
    return to_trace(build_month(session, client, period, day, packs))


# ---------- The agents ----------


@router.get("/agents", response_model=list[AgentInfo], tags=["agents"])
def get_agents() -> list[AgentInfo]:
    """The agent registry: each agent's job, tools, prompts and highest autonomy level. It holds
    no business data, so it needs no sign-in."""
    registry, library = load_registry(), load_library()
    return [
        AgentInfo(
            id=a.id,
            name=a.name,
            job=a.job,
            card_agent=a.card_agent,
            tools=list(a.tools),
            max_level=a.max_level,
            prompts=[
                PromptRef(id=p, version=library[p].version, sha256=library[p].sha256)
                for p in a.prompts
            ],
            registry_version=registry.version,
        )
        for a in registry.agents.values()
    ]


# ---------- Agent runs (token required) ----------


@router.post(
    "/agent-runs/tick", response_model=RunsResult, tags=["agents"], dependencies=[RunToken]
)
def post_tick() -> RunsResult:
    """Daily trigger (GitHub Actions schedule): runs whatever is due today, for every business.
    Idempotent: a run happens once per (business, period, kind)."""
    raise _stub("PR 4 (S2 agent loop)")


@router.post(
    "/businesses/{business_id}/runs",
    response_model=RunsResult,
    tags=["agents"],
    dependencies=[RunToken],
)
def post_runs(business_id: str, as_of: AsOf = None) -> RunsResult:
    """Run as of date X: every run due up to that date, in date order. Idempotent."""
    raise _stub("PR 4 (S2 agent loop)")


# ---------- Supplier page and demo ----------


@router.post("/supplier-responses/{token}", response_model=SupplierResponseOut, tags=["story"])
def post_supplier_response(token: str, body: SupplierResponseIn) -> SupplierResponseOut:
    """The supplier page (Simulated). Recorded as evidence on the case; never closes it."""
    raise _stub("PR 5 (S2 snapshot and actions)")


@router.post("/businesses/{business_id}/demo/reset", response_model=DemoResetOut, tags=["story"])
def post_demo_reset(business_id: str, x_person_id: PersonHeader = None) -> DemoResetOut:
    """DEMO_MODE, sample businesses only: a fresh copy of the sample business (decision D5)."""
    raise _stub("PR 5 (S2 snapshot and actions)")
