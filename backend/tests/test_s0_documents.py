import hashlib
import io

import pytest
from fastapi.testclient import TestClient
from sqlmodel import Session, select

from app.audit.chain import verify_chain
from app.db.models import AuditEvent, Document
from app.db.session import get_session
from app.main import app
from app.storage import MAX_UPLOAD_BYTES
from tests.access_helpers import TESTER, sample_client


@pytest.fixture
def api(engine):
    def override():
        with Session(engine) as s:
            yield s

    app.dependency_overrides[get_session] = override
    with Session(engine) as s:
        a, b = sample_client(s, "A (synthetic)"), sample_client(s, "B (synthetic)")
        s.commit()
        ids = (a.id, b.id)
    yield TestClient(app, raise_server_exceptions=False, headers=TESTER), ids
    app.dependency_overrides.clear()


def _up(client, cid, *blobs, names=None):
    names = names or [f"f{i}.jpg" for i in range(len(blobs))]
    files = [("files", (names[i], io.BytesIO(b), "image/jpeg")) for i, b in enumerate(blobs)]
    return client.post("/documents", params={"client_id": cid}, files=files)


def test_rq01_upload_stores_sha256_and_original_unchanged(api, engine):
    client, (cid, _) = api
    data = b"\xff\xd8original-bill-bytes"
    r = _up(client, cid, data)
    assert r.status_code == 201
    doc = r.json()["items"][0]["document"]
    assert doc["sha256"] == hashlib.sha256(data).hexdigest() and doc["size"] == len(data)
    assert r.json()["items"][0]["duplicate_of"] is None
    # re-read later: bytes and recorded hash still agree
    assert client.get(f"/documents/{doc['id']}/file", params={"client_id": cid}).content == data
    with Session(engine) as s:
        row = s.get(Document, doc["id"])
        assert hashlib.sha256(row.content).hexdigest() == row.sha256 == doc["sha256"]
        assert row.storage_backend == "POSTGRES" and row.storage_key == row.sha256


def test_rq01_batch_of_25_files_each_hashed(api, engine):
    client, (cid, _) = api
    blobs = [f"bill-{i}".encode() * 10 for i in range(25)]
    r = _up(client, cid, *blobs)
    assert r.status_code == 201
    items = r.json()["items"]
    assert len(items) == 25
    for item, blob in zip(items, blobs, strict=True):
        assert item["document"]["sha256"] == hashlib.sha256(blob).hexdigest()
        assert item["duplicate_of"] is None
    with Session(engine) as s:
        assert len(s.exec(select(AuditEvent)).all()) == 25


def test_rq01_file_over_5mb_rejected(api, engine):
    client, (cid, _) = api
    ok = _up(client, cid, b"x" * MAX_UPLOAD_BYTES)
    assert ok.status_code == 201  # exactly 5 MB is allowed
    too_big = _up(client, cid, b"small", b"y" * (MAX_UPLOAD_BYTES + 1))
    assert too_big.status_code == 413
    with Session(engine) as s:  # the batch is all-or-nothing: "small" was not kept either
        assert len(s.exec(select(Document)).all()) == 1


def test_rq01_empty_file_rejected(api):
    client, (cid, _) = api
    assert _up(client, cid, b"").status_code == 400


def test_rq01_reupload_links_to_existing_document(api, engine):
    client, (cid, other) = api
    first = _up(client, cid, b"same-bytes").json()["items"][0]["document"]["id"]
    again = _up(client, cid, b"same-bytes").json()["items"][0]
    assert again["duplicate_of"] == first and again["document"]["id"] == first
    in_batch = _up(client, cid, b"new-bytes", b"new-bytes").json()["items"]
    assert in_batch[0]["duplicate_of"] is None
    assert in_batch[1]["duplicate_of"] == in_batch[0]["document"]["id"]
    elsewhere = _up(client, other, b"same-bytes").json()["items"][0]  # other client: new document
    assert elsewhere["duplicate_of"] is None and elsewhere["document"]["id"] != first
    with Session(engine) as s:
        assert len(s.exec(select(Document)).all()) == 3


def test_k6_duplicate_upload_writes_duplicate_received_event(api, engine):
    client, (cid, _) = api
    first = _up(client, cid, b"same-bytes", names=["first.jpg"]).json()["items"][0]["document"]
    again = _up(client, cid, b"same-bytes", names=["second.jpg"]).json()["items"][0]
    assert again["duplicate_of"] == first["id"]
    with Session(engine) as s:
        events = s.exec(
            select(AuditEvent)
            .where(AuditEvent.chain_id == f"doc:{first['id']}")
            .order_by(AuditEvent.seq)
        ).all()
        assert [e.event_type for e in events] == [
            "DOCUMENT_UPLOADED",
            "DOCUMENT_DUPLICATE_RECEIVED",
        ]
        dup = events[1]
        assert dup.prev_hash == events[0].hash and dup.client_id == cid
        assert dup.payload["document_id"] == first["id"]
        assert dup.payload["original_filename"] == "second.jpg"  # who/what sent it again
        assert verify_chain(events) == []
        assert len(s.exec(select(Document)).all()) == 1  # still one stored original


def test_k6_duplicate_in_same_batch_writes_event_and_rolls_back_with_failure(
    api, engine, monkeypatch
):
    client, (cid, _) = api
    r = _up(client, cid, b"a-bytes", b"a-bytes", names=["x.jpg", "y.jpg"])
    assert r.json()["items"][1]["duplicate_of"] == r.json()["items"][0]["document"]["id"]
    with Session(engine) as s:
        types = [e.event_type for e in s.exec(select(AuditEvent).order_by(AuditEvent.id)).all()]
        assert types == ["DOCUMENT_UPLOADED", "DOCUMENT_DUPLICATE_RECEIVED"]

    import app.uploads as uploads

    real = uploads.append_event
    calls = {"n": 0}

    def fail_second(*a, **k):
        calls["n"] += 1
        if calls["n"] == 2:
            raise RuntimeError("audit write failed")
        return real(*a, **k)

    monkeypatch.setattr(uploads, "append_event", fail_second)
    assert _up(client, cid, b"a-bytes", b"b-bytes").status_code == 500  # dup event, then upload
    with Session(engine) as s:  # the duplicate event written before the failure is rolled back too
        assert len(s.exec(select(AuditEvent)).all()) == 2
        assert len(s.exec(select(Document)).all()) == 1


def test_rq01_get_endpoints_return_document_and_file(api):
    client, (cid, other) = api
    pdf = b"%PDF-1.4 synthetic"
    doc = _up(client, cid, pdf, names=["bill ₹1.pdf"]).json()["items"][0]["document"]
    listed = client.get("/documents", params={"client_id": cid}).json()
    assert [d["id"] for d in listed] == [doc["id"]]
    assert client.get("/documents", params={"client_id": other}).json() == []
    one = client.get(f"/documents/{doc['id']}", params={"client_id": cid})
    assert one.status_code == 200 and one.json() == doc
    f = client.get(f"/documents/{doc['id']}/file", params={"client_id": cid})
    assert f.status_code == 200 and f.content == pdf
    assert f.headers["x-document-sha256"] == doc["sha256"]
    assert f.headers["x-content-type-options"] == "nosniff"
    assert f.headers["content-type"] == "image/jpeg"  # uploaded as image/jpeg in _up
    # another client's document looks absent; unknown client and unknown id are 404
    assert client.get(f"/documents/{doc['id']}", params={"client_id": other}).status_code == 404
    assert (
        client.get(f"/documents/{doc['id']}/file", params={"client_id": other}).status_code == 404
    )
    assert client.get("/documents/999", params={"client_id": cid}).status_code == 404
    assert client.get("/documents", params={"client_id": 999}).status_code == 404


def test_rq01_unknown_mime_is_served_as_download(api, engine):
    client, (cid, _) = api
    r = client.post(
        "/documents",
        params={"client_id": cid},
        files=[("files", ("x.html", io.BytesIO(b"<script>1</script>"), "text/html"))],
    )
    doc_id = r.json()["items"][0]["document"]["id"]
    f = client.get(f"/documents/{doc_id}/file", params={"client_id": cid})
    assert f.headers["content-type"] == "application/octet-stream"
    assert f.headers["content-disposition"].startswith("attachment")


def test_rq01_file_endpoint_refuses_tampered_bytes(api, engine):
    from sqlalchemy import text

    client, (cid, _) = api
    doc = _up(client, cid, b"original").json()["items"][0]["document"]
    with Session(engine) as s:  # bypass the ORM guard (SQLite has no trigger)
        s.execute(text("UPDATE documents SET content = :c"), {"c": b"altered"})
        s.commit()
    r = client.get(f"/documents/{doc['id']}/file", params={"client_id": cid})
    assert r.status_code == 500 and "SHA-256" in r.json()["detail"]


def test_k6_upload_writes_audit_event_same_transaction(api, engine, monkeypatch):
    client, (cid, _) = api
    doc = _up(client, cid, b"audited").json()["items"][0]["document"]
    with Session(engine) as s:
        events = s.exec(select(AuditEvent)).all()
        assert len(events) == 1
        e = events[0]
        assert (e.chain_id, e.seq, e.client_id) == (f"doc:{doc['id']}", 1, cid)
        assert e.event_type == "DOCUMENT_UPLOADED" and e.prev_hash == ""
        assert e.payload["sha256"] == doc["sha256"] and e.payload["document_id"] == doc["id"]
        assert verify_chain(events) == []

    # a failure after the document row is written leaves neither row behind
    import app.uploads as uploads

    def boom(*a, **k):
        raise RuntimeError("audit write failed")

    monkeypatch.setattr(uploads, "append_event", boom)
    r = _up(client, cid, b"never-stored")
    assert r.status_code == 500
    with Session(engine) as s:
        assert len(s.exec(select(Document)).all()) == 1
        assert len(s.exec(select(AuditEvent)).all()) == 1


def test_s0_openapi_json_lists_document_routes(api):
    client, _ = api
    spec = client.get("/openapi.json").json()
    paths = spec["paths"]
    assert "post" in paths["/documents"] and "get" in paths["/documents"]
    assert "get" in paths["/documents/{document_id}"]
    assert "get" in paths["/documents/{document_id}/file"]
    post_params = {p["name"] for p in paths["/documents"]["post"].get("parameters", [])}
    assert "client_id" in post_params
    assert paths["/documents"]["post"]["responses"]["201"]


def test_rq01_upload_round_trip_on_postgres(pg_url, monkeypatch):
    """Real bytea and triggers: upload via the API, re-read, and prove the DB refuses edits."""
    from pathlib import Path

    from alembic.config import Config
    from sqlalchemy import create_engine, text
    from sqlalchemy.exc import DBAPIError

    from alembic import command

    monkeypatch.setenv("DATABASE_URL", pg_url)
    eng = create_engine(pg_url)
    with eng.begin() as c:
        c.execute(text("DROP SCHEMA public CASCADE; CREATE SCHEMA public"))
    backend = Path(__file__).resolve().parents[1]
    cfg = Config(str(backend / "alembic.ini"))
    cfg.set_main_option("script_location", str(backend / "alembic"))
    cfg.set_main_option("sqlalchemy.url", pg_url)
    command.upgrade(cfg, "head")

    def override():
        with Session(eng) as s:
            yield s

    app.dependency_overrides[get_session] = override
    try:
        with Session(eng) as s:
            c1 = sample_client(s, "PG (synthetic)")
            s.commit()
            cid = c1.id
        client = TestClient(app, headers=TESTER)
        data = bytes(range(256)) * 40  # binary, not valid UTF-8
        items = _up(client, cid, data, data + b"!").json()["items"]
        assert [i["document"]["sha256"] for i in items] == [
            hashlib.sha256(data).hexdigest(),
            hashlib.sha256(data + b"!").hexdigest(),
        ]
        doc_id = items[0]["document"]["id"]
        assert client.get(f"/documents/{doc_id}/file", params={"client_id": cid}).content == data
        with Session(eng) as s:
            events = s.exec(select(AuditEvent).order_by(AuditEvent.chain_id)).all()
            assert len(events) == 2 and all(verify_chain([e]) == [] for e in events)
        with pytest.raises(DBAPIError, match="append-only"), eng.begin() as c:
            c.execute(text("UPDATE documents SET original_filename = 'x'"))
    finally:
        app.dependency_overrides.clear()
