"""Story contract routes: the REST mapping in docs/plans/S1-mock-v3.md §5, plus the additions
in docs/plans/S2-backend-for-mock-v3.md §2.3.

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

import logging
from datetime import UTC, date, datetime
from typing import Annotated

from fastapi import (
    APIRouter,
    BackgroundTasks,
    Depends,
    Header,
    HTTPException,
    Path,
    Query,
    Request,
    UploadFile,
)
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer
from sqlalchemy import Engine
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm.exc import StaleDataError
from sqlmodel import Session, select

from app import processing
from app.agents.budget import AgentSettings
from app.agents.loop import LISTS, Result, plan_id, plan_item, run_up_to
from app.agents.prompts import load_library
from app.agents.registry import load_registry
from app.agents.tools import kind_of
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
    SupplierLinkOut,
    SupplierPageOut,
    SupplierResponseIn,
    SupplierResponseOut,
    UploadKind,
)
from app.api.routes import IST, PacksDep, SessionDep, get_runtime
from app.channels.deps import Notify, NotifyDep
from app.db.enums import DataBadge, ImportKind, Role
from app.db.models import Client, Document, Passport, User
from app.passports import supplier_page
from app.passports.actions import Doer, Refused, perform
from app.passports.businesses import find_business
from app.passports.importers import ImportRejected
from app.passports.imports import receive_import
from app.passports.month import build_month, data_window, to_trace
from app.passports.people import choose_language, language_of, signed_in
from app.passports.sample import load_sample
from app.passports.snapshot import build_snapshot, business_id, person
from app.passports.why import card_event, decision_view
from app.ratelimit import DEMO_RESETS, SUPPLIER_REPLIES, UPLOADS, limiter
from app.rules.packs import PackRegistry
from app.runtime.catch_up import demo_mode, token_ok
from app.runtime.demo_steps import catch_up
from app.runtime.port import AgentRuntime
from app.runtime.select import loop_runtime_from_env
from app.storage import MAX_UPLOAD_BYTES, FileTooLarge

log = logging.getLogger(__name__)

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


def get_loop_runtime(request: Request) -> AgentRuntime:
    """The runtime of the monthly loop (AGENT_RUNTIME). Without model keys it writes with the
    templates."""
    runtime = getattr(request.app.state, "loop_runtime", None)
    if runtime is None:
        runtime = request.app.state.loop_runtime = loop_runtime_from_env()
    return runtime


LoopRuntimeDep = Annotated[AgentRuntime, Depends(get_loop_runtime)]


def _run(
    session: Session, client: Client, up_to: date, packs: PackRegistry, runtime: AgentRuntime
) -> Result:
    return run_up_to(session, client, up_to, packs, AgentSettings.from_env(), runtime)


def _after_import(
    bind: Engine, client_id: int, up_to: date, packs: PackRegistry, runtime: AgentRuntime
) -> None:
    """A government list arrived: run what is due, in the background. Never fails the import."""
    with Session(bind) as session:
        try:
            _run(session, session.get(Client, client_id), up_to, packs, runtime)
        except Exception:
            log.exception("agent run after an import failed for business %s", client_id)


def demo_person(session: Session, business_id: str, person_id: str | None) -> tuple[Client, User]:
    """Decision D2: the `X-Person-Id` header signs in a person of a SAMPLE business only."""
    client = find_business(session, business_id)
    if client is None:
        retired = select(Client).where(Client.slug == business_id, Client.retired_at.is_not(None))
        if session.exec(retired).first():
            raise HTTPException(status_code=410, detail="this demo copy has been retired")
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


def _signed_in(session: Session, person_id: str | None) -> tuple[Client, User]:
    found = signed_in(session, person_id) if person_id else None
    if found is None:
        raise HTTPException(status_code=401, detail="X-Person-Id must name a demo person")
    return found


def _day(as_of: str | None) -> date:
    try:
        return date.fromisoformat(as_of) if as_of else datetime.now(IST).date()
    except ValueError:
        raise HTTPException(status_code=422, detail="as_of is not a date") from None


def _snapshot_of(
    request: Request,
    session: Session,
    client: Client,
    as_of: str | None,
    packs: PackRegistry,
    runtime: AgentRuntime,
    notify: Notify,
) -> StorySnapshot:
    day = _day_in_window(session, client, as_of)
    client_id = client.id
    if catch_up(request, session, client, day, packs, runtime):
        notify(session.get_bind(), client_id, day, packs, runtime)
    return build_snapshot(session, session.get(Client, client_id), day, packs)


def _day_in_window(session: Session, client: Client, as_of: str | None) -> date:
    window = data_window(session, client.id)
    if window is None:
        raise HTTPException(status_code=409, detail="no government list has been imported yet")
    return min(max(_day(as_of), window[0]), window[1])


def snapshot_as_of(
    session: Session, client: Client, as_of: str | None, packs: PackRegistry
) -> StorySnapshot:
    """What is stored for that date. It runs no agent step: asking a question changes nothing."""
    return build_snapshot(session, client, _day_in_window(session, client, as_of), packs)


@router.get("/me", response_model=Me, tags=["story"])
def get_me(session: SessionDep, x_person_id: PersonHeader = None) -> Me:
    client, user = _signed_in(session, x_person_id)
    return Me(
        person=person(user),
        business_ids=[business_id(client)],
        prefs=Prefs(lang=language_of(session, user)),
        demo=True,
    )


@router.put("/me/prefs", response_model=Prefs, tags=["story"])
def put_prefs(prefs: Prefs, session: SessionDep, x_person_id: PersonHeader = None) -> Prefs:
    client, user = _signed_in(session, x_person_id)
    choose_language(session, client, user, prefs.lang)
    session.commit()
    return prefs


@router.get("/businesses/{business_id}/snapshot", response_model=StorySnapshot, tags=["story"])
def get_snapshot(
    request: Request,
    business_id: str,
    session: SessionDep,
    packs: PacksDep,
    runtime: LoopRuntimeDep,
    notify: NotifyDep,
    as_of: AsOf = None,
    x_person_id: PersonHeader = None,
) -> StorySnapshot:
    client, _ = demo_person(session, business_id, x_person_id)
    return _snapshot_of(request, session, client, as_of, packs, runtime, notify)


@router.get("/cases/{case_id}", response_model=Case, tags=["story"])
def get_case(
    request: Request,
    case_id: str,
    session: SessionDep,
    packs: PacksDep,
    runtime: LoopRuntimeDep,
    notify: NotifyDep,
    as_of: AsOf = None,
    x_person_id: PersonHeader = None,
) -> Case:
    client, _ = _signed_in(session, x_person_id)
    snapshot = _snapshot_of(request, session, client, as_of, packs, runtime, notify)
    found = next((c for c in snapshot.cases if c.id == case_id), None)
    if found is None:
        raise HTTPException(status_code=404, detail="no such case on this date")
    return found


@router.get("/decisions/{decision_id}", response_model=DecisionView, tags=["story"])
def get_decision(
    decision_id: str,
    session: SessionDep,
    packs: PacksDep,
    runtime: LoopRuntimeDep,
    x_person_id: PersonHeader = None,
) -> DecisionView:
    """ "Why did you do this?": a view of the Decision Card behind a step."""
    if not x_person_id:
        raise HTTPException(status_code=401, detail="X-Person-Id must name a demo person")
    event = card_event(session, decision_id)
    client = session.get(Client, event.client_id) if event else None
    if client is None or client.retired_at:
        raise HTTPException(status_code=404, detail="no such decision")
    _, user = demo_person(session, client.slug, x_person_id)
    lang = language_of(session, user)
    return decision_view(session, client, event, lang, packs, AgentSettings.from_env(), runtime)


def _business_day(session: Session, client: Client, as_of: str | None) -> date:
    """The date something is filed under: today, or the demo's `as_of` in DEMO_MODE. Either way
    inside the dates the business has files for."""
    window = data_window(session, client.id)
    if window is None:
        raise HTTPException(status_code=409, detail="no government list has been imported yet")
    day = _day(as_of if demo_mode() else None)
    return min(max(day, window[0]), window[1])


@router.post("/businesses/{business_id}/actions", response_model=ActionResult, tags=["story"])
def post_action(
    request: Request,
    business_id: str,
    action: Action,
    session: SessionDep,
    packs: PacksDep,
    runtime: LoopRuntimeDep,
    notify: NotifyDep,
    as_of: AsOf = None,
    x_person_id: PersonHeader = None,
) -> ActionResult:
    """Records who and when. `as_of` (DEMO_MODE, sample businesses only) is the story date the
    action is filed under; the wall-clock time is recorded too. 403: not this person's to do.
    409: not possible in the case's present state. A refused action changes nothing."""
    client, user = demo_person(session, business_id, x_person_id)
    day = _business_day(session, client, as_of)
    client_id, user_id = client.id, user.id
    catch_up(request, session, client, day, packs, runtime)  # the proposals must exist first
    doer = Doer(
        session,
        session.get(Client, client_id),
        session.get(User, user_id),
        day,
        datetime.now(IST).strftime("%H:%M"),
        packs,
        AgentSettings.from_env(),
        runtime,
    )
    try:
        recorded = perform(doer, action)
        session.commit()
    except Refused as no:
        session.rollback()
        raise HTTPException(status_code=no.status, detail=no.reason) from None
    except (IntegrityError, StaleDataError):
        session.rollback()
        raise HTTPException(
            status_code=409, detail="someone else changed this at the same time; try again"
        ) from None
    notify(session.get_bind(), client_id, day, packs, runtime)  # who has to act next
    snapshot = build_snapshot(session, session.get(Client, client_id), day, packs)
    return ActionResult(snapshot=snapshot, recorded=recorded)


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
    background: BackgroundTasks,
    runtime: LoopRuntimeDep,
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
    if out.kind in LISTS:
        background.add_task(
            _after_import,
            session.get_bind(),
            client.id,
            today.astimezone(IST).date(),
            packs,
            runtime,
        )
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
            tool_kinds={t: kind_of(t) for t in a.tools},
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


def _runs_out(as_of: date, results: list[tuple[str, Result]]) -> RunsResult:
    ran, already = [], []
    for business, result in results:
        ran += [item for run in result.ran if (item := plan_item(run, business))]
        already += [plan_id(r, business) for r in result.already_done if plan_item(r, business)]
    return RunsResult(as_of=as_of.isoformat(), ran=ran, already_done=already)


@router.post(
    "/agent-runs/tick", response_model=RunsResult, tags=["agents"], dependencies=[RunToken]
)
def post_tick(
    request: Request,
    background: BackgroundTasks,
    session: SessionDep,
    packs: PacksDep,
    runtime: LoopRuntimeDep,
    notify: NotifyDep,
) -> RunsResult:
    """Daily trigger (GitHub Actions schedule): runs whatever is due today, for every business,
    and reads any bills that were left waiting while no model could be called. Idempotent: a run
    happens once per (business, period, kind)."""
    today = datetime.now(IST).date()
    stmt = select(Client.id).where(Client.retired_at.is_(None)).order_by(Client.id)
    results = []
    for client_id in list(session.exec(stmt)):
        try:
            client = session.get(Client, client_id)
            business = client.slug or str(client_id)
            results.append((business, _run(session, client, today, packs, runtime)))
            notify(session.get_bind(), client_id, today, packs, runtime)
        except Exception:  # one business must not stop the others
            session.rollback()
            log.exception("tick failed for business %s", client_id)
    if waiting := processing.waiting_documents(session, packs):
        try:
            reader = get_runtime(request)
        except HTTPException:
            log.warning("%s bills are waiting but no model is set up", len(waiting))
        else:
            for document_id in waiting:
                seq = processing.start_processing(session, session.get(Document, document_id))
                background.add_task(
                    processing.run_processing,
                    session.get_bind(),
                    document_id,
                    seq,
                    reader,
                    packs,
                )
    return _runs_out(today, results)


@router.post(
    "/businesses/{business_id}/runs",
    response_model=RunsResult,
    tags=["agents"],
    dependencies=[RunToken],
)
def post_runs(
    business_id: str,
    session: SessionDep,
    packs: PacksDep,
    runtime: LoopRuntimeDep,
    notify: NotifyDep,
    as_of: AsOf = None,
) -> RunsResult:
    """Run as of date X: every run due up to that date, in date order. Idempotent."""
    client = find_business(session, business_id)
    if client is None:
        raise HTTPException(status_code=404, detail="business not found")
    try:
        day = date.fromisoformat(as_of) if as_of else datetime.now(IST).date()
    except ValueError:
        raise HTTPException(status_code=422, detail="as_of is not a date") from None
    business, client_id = client.slug or str(client.id), client.id
    result = _run(session, client, day, packs, runtime)
    notify(session.get_bind(), client_id, day, packs, runtime)
    return _runs_out(day, [(business, result)])


# ---------- Supplier page and demo ----------


def _link(session: Session, token: str) -> supplier_page.Link:
    try:
        return supplier_page.read_token(session, token)
    except supplier_page.NotConfigured:
        raise HTTPException(status_code=503, detail="supplier links are not set up") from None
    except supplier_page.Gone:
        raise HTTPException(status_code=410, detail="this link is no longer active") from None
    except supplier_page.BadLink:
        raise HTTPException(status_code=404, detail="this link is not valid") from None


@router.get("/cases/{case_id}/supplier-link", response_model=SupplierLinkOut, tags=["story"])
def get_supplier_link(
    case_id: str,
    session: SessionDep,
    round_: Annotated[int, Query(alias="round", ge=1, le=2)] = 1,
    x_person_id: PersonHeader = None,
) -> SupplierLinkOut:
    """The owner's link for the supplier. It sends nothing."""
    client, user = _signed_in(session, x_person_id)
    if user.role != Role.OWNER:
        raise HTTPException(status_code=403, detail="only the owner shares this link")
    stmt = select(Passport).where(Passport.client_id == client.id, Passport.external_ref == case_id)
    passport = session.exec(stmt).first()
    if passport is None or passport.type not in supplier_page.WITH_BILL:
        raise HTTPException(status_code=404, detail="no case about a supplier's bill by that id")
    try:
        token = supplier_page.token_for(client, passport, round_)
    except supplier_page.NotConfigured:
        raise HTTPException(status_code=503, detail="supplier links are not set up") from None
    return SupplierLinkOut(case_id=case_id, round=round_, token=token, path=f"/s/{token}")


@router.get("/supplier-responses/{token}", response_model=SupplierPageOut, tags=["story"])
def get_supplier_page(token: str, session: SessionDep) -> SupplierPageOut:
    return supplier_page.page(session, _link(session, token))


@router.post("/supplier-responses/{token}", response_model=SupplierResponseOut, tags=["story"])
def post_supplier_response(
    request: Request,
    token: str,
    body: SupplierResponseIn,
    session: SessionDep,
    packs: PacksDep,
    runtime: LoopRuntimeDep,
    as_of: AsOf = None,
) -> SupplierResponseOut:
    """The supplier page (Simulated). Recorded as evidence on the case; never closes it."""
    link = _link(session, token)
    limiter.acquire(request, SUPPLIER_REPLIES, link.client.id)
    day = _business_day(session, link.client, as_of)
    case_id = link.case_id
    supplier_page.record_reply(session, link, body, day, packs, AgentSettings.from_env(), runtime)
    return SupplierResponseOut(case_id=case_id, recorded_on=day.isoformat(), simulated=True)


@router.post("/businesses/{business_id}/demo/reset", response_model=DemoResetOut, tags=["story"])
def post_demo_reset(
    request: Request,
    business_id: str,
    session: SessionDep,
    packs: PacksDep,
    x_person_id: PersonHeader = None,
) -> DemoResetOut:
    """DEMO_MODE, sample businesses only: a fresh copy of the sample business (decision D5).
    Nothing is deleted; the oldest copies are retired."""
    if not demo_mode():
        raise HTTPException(status_code=403, detail="demo reset is only available in the demo")
    client, _ = demo_person(session, business_id, x_person_id)
    limiter.acquire(request, DEMO_RESETS, client.id)
    fresh = load_sample(session, packs)
    slug = fresh.slug
    session.commit()
    return DemoResetOut(business_id=slug)
