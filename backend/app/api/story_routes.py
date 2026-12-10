"""Story contract routes (S2, PR 1): the REST mapping in docs/plans/S1-mock-v3.md §5, plus the
additions in docs/plans/S2-backend-for-mock-v3.md §2.3.

Bodies are 501 stubs until the PR that implements them, so the OpenAPI document already shows
the shapes lane C builds against. One thing works now: the agent-run routes require the secret
token (`AGENT_RUN_TOKEN`, sent as `Authorization: Bearer <token>`) and answer 401 without it,
before anything else. If the server has no token configured, every call is 401.

Snapshot reads (decision D7): for sample businesses in DEMO_MODE only, a read may run the agent
steps due up to `as_of` without the token, each at most once per copy and replayed after that,
counted against the PROCESSING rate limit (app/runtime/catch_up.py). Real businesses never.

Who is calling (decision D2): until real sign-in exists, a person is chosen with the demo header
`X-Person-Id` (a person slug). It is accepted only for sample businesses, the response says
`demo: true`, and it is rejected for any real business.
"""

from typing import Annotated

from fastapi import APIRouter, Depends, Header, HTTPException, Query, UploadFile
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer

from app.api.models.story import (
    Action,
    ActionResult,
    Case,
    DecisionView,
    DemoResetOut,
    FigureTrace,
    ImportOut,
    Me,
    Prefs,
    RunsResult,
    StorySnapshot,
    SupplierResponseIn,
    SupplierResponseOut,
    UploadKind,
)
from app.runtime.catch_up import token_ok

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
    business_id: str,
    kind: UploadKind,
    period: Annotated[str, Query(pattern=r"^\d{4}-\d{2}$")],
    file: UploadFile,
    x_person_id: PersonHeader = None,
) -> ImportOut:
    """GSTR-2B (portal JSON or Excel), IMS/2A view, GSTR-1 JSON or a sales register CSV. The
    original is stored with its SHA-256 and never edited."""
    raise _stub("PR 2 (S2 reconcile)")


@router.get(
    "/businesses/{business_id}/figures/{period}/trace",
    response_model=FigureTrace,
    tags=["imports"],
)
def get_trace(business_id: str, period: str, as_of: AsOf = None) -> FigureTrace:
    raise _stub("PR 3 (S2 figures and sample)")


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
