import io

import pytest
from fastapi.testclient import TestClient
from sqlmodel import Session

from app import processing
from app.api.routes import get_runtime
from app.db.session import get_session
from app.main import app
from app.ratelimit import limiter
from tests.access_helpers import TESTER, sample_client


@pytest.fixture
def api(engine, monkeypatch):
    def override():
        with Session(engine) as s:
            yield s

    app.dependency_overrides[get_session] = override
    app.dependency_overrides[get_runtime] = lambda: None
    monkeypatch.setattr(processing, "run_processing", lambda *a: None)  # no model calls
    monkeypatch.setenv("RATE_LIMIT_UPLOADS_PER_HOUR", "2")
    monkeypatch.setenv("RATE_LIMIT_PROCESS_PER_HOUR", "2")
    monkeypatch.delenv("RENDER", raising=False)
    now = [1000.0]
    monkeypatch.setattr(limiter, "clock", lambda: now[0])
    with Session(engine) as s:
        a, b = sample_client(s, "A (synthetic)"), sample_client(s, "B (synthetic)")
        s.commit()
        ids = (a.id, b.id)
    yield TestClient(app, headers=TESTER), ids, now
    app.dependency_overrides.clear()


def _up(http, cid, *blobs, headers=None):
    files = [("files", (f"f{i}.jpg", io.BytesIO(b), "image/jpeg")) for i, b in enumerate(blobs)]
    return http.post("/documents", params={"client_id": cid}, files=files, headers=headers)


def _process(http, cid, doc_id):
    return http.post(f"/documents/{doc_id}/process", params={"client_id": cid})


def test_rate_limit_upload_429_is_friendly_and_expires(api):
    http, (a, _), now = api
    assert _up(http, a, b"1", b"2").status_code == 201
    r = _up(http, a, b"3")
    assert r.status_code == 429
    assert r.json()["detail"] == (
        "This demo allows 2 uploads per hour. Please try again in about 60 minutes."
    )
    assert r.headers["retry-after"] == "3600"
    assert len(http.get("/documents", params={"client_id": a}).json()) == 2  # nothing stored
    now[0] += 3600
    assert _up(http, a, b"3").status_code == 201


def test_rate_limit_counts_files_and_refuses_the_whole_batch(api):
    http, (a, _), _now = api
    r = _up(http, a, b"1", b"2", b"3")
    assert r.status_code == 429 and "at most 2 at a time" in r.json()["detail"]
    assert _up(http, a, b"1", b"2").status_code == 201  # the refused batch was not counted


def test_rate_limit_applies_per_ip_across_clients(api):
    http, (a, b), _now = api
    assert _up(http, a, b"1", b"2").status_code == 201
    assert _up(http, b, b"3").status_code == 429


def test_rate_limit_applies_per_client_across_ips(api, monkeypatch):
    http, (a, b), _now = api
    monkeypatch.setenv("RENDER", "true")
    first, second = {"CF-Connecting-IP": "203.0.113.1"}, {"CF-Connecting-IP": "203.0.113.2"}
    assert _up(http, a, b"1", b"2", headers=first).status_code == 201
    assert _up(http, a, b"3", headers=second).status_code == 429
    assert _up(http, b, b"3", headers=second).status_code == 201


@pytest.mark.parametrize(
    ("on_render", "header"), [(False, "CF-Connecting-IP"), (True, "X-Forwarded-For")]
)
def test_rate_limit_ignores_headers_a_caller_can_forge(api, monkeypatch, on_render, header):
    http, (a, b), _now = api
    if on_render:
        monkeypatch.setenv("RENDER", "true")
    assert _up(http, a, b"1", b"2", headers={header: "203.0.113.1"}).status_code == 201
    assert _up(http, b, b"3", headers={header: "203.0.113.2"}).status_code == 429


def test_rate_limit_processing_runs(api):
    http, (a, _), _now = api
    first, second = [i["document"]["id"] for i in _up(http, a, b"1", b"2").json()["items"]]
    assert _process(http, a, first).status_code == 202
    assert _process(http, a, first).status_code == 409  # not a run, so not counted
    assert _process(http, a, second).status_code == 202
    r = _process(http, a, second)
    assert r.status_code == 429 and "2 processing runs per hour" in r.json()["detail"]


def test_rate_limit_default_is_30(api, monkeypatch):
    http, (a, _), _now = api
    monkeypatch.setenv("RATE_LIMIT_UPLOADS_PER_HOUR", "")  # as left blank in .env
    assert _up(http, a, *[str(i).encode() for i in range(30)]).status_code == 201
    assert _up(http, a, b"x").status_code == 429
