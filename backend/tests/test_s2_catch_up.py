"""Decision D7 (10 Dec 2026): snapshot reads may run due agent steps without the token only for
sample businesses in demo mode; each step runs at most once per copy and is replayed after that;
the runs count against the existing rate limits. Real businesses always need the token."""

import pytest
from fastapi import HTTPException
from fastapi.testclient import TestClient
from starlette.requests import Request

from app.db.session import get_session
from app.main import app
from app.ratelimit import PROCESSING, RateLimiter
from app.runtime.catch_up import (
    DEMO_MODE_ENV,
    RUN_TOKEN_ENV,
    BusinessRef,
    StepKey,
    catch_up_on_read,
)

SAMPLE = BusinessRef(client_id=1, is_sample=True)
SAMPLE_COPY_2 = BusinessRef(client_id=2, is_sample=True)  # a fresh copy after a demo reset
REAL = BusinessRef(client_id=9, is_sample=False)

NOV = [
    StepKey("2026-11", "IMS_CHECK", "2026-12-08"),
    StepKey("2026-11", "CHASE", "2026-12-09"),
    StepKey("2026-11", "GOV_LIST", "2026-12-14"),
    StepKey("2026-11", "DEPOSIT", "2026-12-20"),
    StepKey("2026-11", "CLOSURE_CHECK", "2027-01-14"),
]


class OnceStore:
    """In-memory stand-in for `agent_runs`: insert once per (copy, key), like its unique index."""

    def __init__(self):
        self.rows: dict[tuple[int, StepKey], dict] = {}

    def get(self, client_id, key):
        return self.rows.get((client_id, key))

    def put(self, client_id, key, result):
        if (client_id, key) in self.rows:
            raise RuntimeError("step already stored for this copy")
        self.rows[(client_id, key)] = result


class Runner:
    def __init__(self):
        self.calls: list[StepKey] = []

    def __call__(self, key: StepKey) -> dict:
        self.calls.append(key)
        return {"run_kind": key.run_kind, "n": len(self.calls)}  # differs per call on purpose


def _request(ip: str = "203.0.113.5") -> Request:
    return Request({"type": "http", "headers": [], "client": (ip, 1234)})


@pytest.fixture
def demo_on(monkeypatch):
    monkeypatch.setenv(DEMO_MODE_ENV, "true")


@pytest.fixture
def limits(monkeypatch):
    monkeypatch.setenv(PROCESSING.env_var, "30")
    return RateLimiter()


# ---------- 1. Sample businesses in demo mode only; real businesses never ----------


def test_d7_sample_in_demo_mode_catches_up_without_token(demo_on, limits, monkeypatch):
    monkeypatch.delenv(RUN_TOKEN_ENV, raising=False)  # no token anywhere
    store, run = OnceStore(), Runner()
    out = catch_up_on_read(_request(), SAMPLE, NOV[:3], store, run, limits)
    assert out is not None and out.ran == NOV[:3] and run.calls == NOV[:3]


def test_d7_real_business_never_runs_on_read(demo_on, limits):
    store, run = OnceStore(), Runner()
    assert catch_up_on_read(_request(), REAL, NOV, store, run, limits) is None
    assert run.calls == [] and store.rows == {}


def test_d7_sample_outside_demo_mode_never_runs_on_read(limits, monkeypatch):
    monkeypatch.delenv(DEMO_MODE_ENV, raising=False)
    store, run = OnceStore(), Runner()
    assert catch_up_on_read(_request(), SAMPLE, NOV, store, run, limits) is None
    monkeypatch.setenv(DEMO_MODE_ENV, "false")
    assert catch_up_on_read(_request(), SAMPLE, NOV, store, run, limits) is None
    assert run.calls == []


def test_d7_run_endpoints_need_token_for_every_business(demo_on, monkeypatch, session):
    monkeypatch.setenv(RUN_TOKEN_ENV, "s3cret-token")
    monkeypatch.setitem(app.dependency_overrides, get_session, lambda: session)
    client = TestClient(app)
    for path in ("/api/agent-runs/tick", "/api/businesses/sri-murugan/runs?as_of=2026-12-14"):
        assert client.post(path).status_code == 401  # DEMO_MODE doesn't lift it
        assert (
            client.post(path, headers={"Authorization": "Bearer s3cret-token"}).status_code != 401
        )


# ---------- 2. At most once per copy; replayed after that ----------


def test_d7_each_step_runs_once_per_copy_and_replays(demo_on, limits):
    store, run = OnceStore(), Runner()
    first = catch_up_on_read(_request(), SAMPLE, NOV[:2], store, run, limits)
    # Later reads further into the month: earlier steps replay, only new ones run.
    second = catch_up_on_read(_request(), SAMPLE, NOV[:4], store, run, limits)
    third = catch_up_on_read(_request(), SAMPLE, NOV[:4], store, run, limits)
    assert run.calls == NOV[:4]  # each step ran exactly once
    assert second.ran == NOV[2:4] and second.replayed == NOV[:2]
    assert third.ran == [] and third.replayed == NOV[:4]
    assert second.results[:2] == first.results  # replayed from stored results
    assert third.results == second.results  # identical every time


def test_d7_steps_replay_in_due_order_whatever_the_input_order(demo_on, limits):
    store, run = OnceStore(), Runner()
    out = catch_up_on_read(_request(), SAMPLE, list(reversed(NOV)), store, run, limits)
    assert out.ran == NOV and [r["run_kind"] for r in out.results] == [k.run_kind for k in NOV]


def test_d7_a_fresh_copy_runs_its_own_steps(demo_on, limits):
    store, run = OnceStore(), Runner()
    catch_up_on_read(_request(), SAMPLE, NOV[:2], store, run, limits)
    out = catch_up_on_read(_request(), SAMPLE_COPY_2, NOV[:2], store, run, limits)
    assert out.ran == NOV[:2] and len(run.calls) == 4  # the old copy's results aren't shared
    assert store.get(1, NOV[0]) != store.get(2, NOV[0])


def test_d7_store_refuses_a_second_run_of_the_same_step():
    store = OnceStore()
    store.put(1, NOV[0], {"n": 1})
    with pytest.raises(RuntimeError):
        store.put(1, NOV[0], {"n": 2})


def test_d7_stepping_back_hides_later_steps_and_forward_replays_them(demo_on, limits):
    store, run = OnceStore(), Runner()

    def read(as_of):
        return catch_up_on_read(_request(), SAMPLE, NOV, store, run, limits, as_of=as_of)

    on_14th = read("2026-12-14")
    assert on_14th.ran == NOV[:3]  # the 20th and the closure check are not due yet

    back = read("2026-12-09")
    assert back.replayed == NOV[:2] and back.ran == []  # only the 8th and 9th are shown
    assert back.results == on_14th.results[:2]
    assert len(store.rows) == 3  # the 14th is hidden, not deleted

    forward = read("2026-12-14")
    assert forward.replayed == NOV[:3] and forward.ran == []
    assert forward.results == on_14th.results
    assert run.calls == NOV[:3]  # nothing ran a second time


# ---------- 3. Runs count against the existing rate limit; replays don't ----------


def test_d7_runs_count_against_processing_limit(demo_on, monkeypatch):
    monkeypatch.setenv(PROCESSING.env_var, "3")
    limiter = RateLimiter()
    store, run = OnceStore(), Runner()
    with pytest.raises(HTTPException) as exc:
        catch_up_on_read(_request(), SAMPLE, NOV, store, run, limiter)  # 5 due > 3 per hour
    assert exc.value.status_code == 429
    assert run.calls == [] and store.rows == {}  # all or nothing: nothing ran

    catch_up_on_read(_request(), SAMPLE, NOV[:2], store, run, limiter)  # uses 2 of 3
    for _ in range(10):  # replays are free
        catch_up_on_read(_request(), SAMPLE, NOV[:2], store, run, limiter)
    with pytest.raises(HTTPException) as exc:
        catch_up_on_read(_request(), SAMPLE, NOV[:4], store, run, limiter)  # 2 new > 1 left
    assert exc.value.status_code == 429
    assert run.calls == NOV[:2]


def test_d7_limit_is_shared_with_other_processing_calls(demo_on, monkeypatch):
    monkeypatch.setenv(PROCESSING.env_var, "2")
    limiter = RateLimiter()
    limiter.acquire(_request(), PROCESSING, SAMPLE.client_id, cost=2)  # e.g. two bill runs
    store, run = OnceStore(), Runner()
    with pytest.raises(HTTPException):
        catch_up_on_read(_request(), SAMPLE, NOV[:1], store, run, limiter)
    # Same IP, another copy: the per-IP count refuses it too.
    with pytest.raises(HTTPException):
        catch_up_on_read(_request(), SAMPLE_COPY_2, NOV[:1], store, run, limiter)
    assert run.calls == []
