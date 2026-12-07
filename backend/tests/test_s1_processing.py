"""Background processing: 202, polling states, 409, and failures that leave nothing half-written."""

from concurrent.futures import ThreadPoolExecutor
from datetime import UTC, datetime, timedelta
from threading import Barrier

from sqlmodel import Session
from test_s1_pipeline import FIXTURES, api, count, events, local, process, upload, use  # noqa: F401

from app import pipeline, processing
from app.agents.llm import RecordedClient
from app.audit.chain import append_event, doc_chain_id
from app.db.enums import ActorType, AuditEventType
from app.db.models import Client, DecisionCard, Document, Extraction, RuleResult
from app.rules.packs import load_packs


def recorded():
    return local(RecordedClient.from_file(FIXTURES / "cement_nov_intra.json"))


class Down:
    def generate(self, **kw):
        raise RuntimeError("model call failed after one retry: secret-detail")


def post(client, cid, doc_id):
    return client.post(f"/documents/{doc_id}/process", params={"client_id": cid})


def results(client, cid, doc_id):
    return client.get(f"/documents/{doc_id}/results", params={"client_id": cid})


def nothing_stored(engine):
    return all(count(engine, m) == 0 for m in (DecisionCard, Extraction, RuleResult))


def test_s1_process_answers_202_then_409_while_processing(api, monkeypatch):  # noqa: F811
    client, (cid, _), engine = api
    use(recorded())
    doc_id = upload(client, cid)
    assert results(client, cid, doc_id).status_code == 404  # never asked for
    queued = []
    monkeypatch.setattr(processing, "run_processing", lambda *a: queued.append(a))

    r = post(client, cid, doc_id)
    assert r.status_code == 202 and r.json()["status"] == "PROCESSING"
    res = results(client, cid, doc_id).json()
    assert res["status"] == "PROCESSING" and res["error"] is None and res["decision_id"] is None
    assert post(client, cid, doc_id).status_code == 409
    assert len(queued) == 1  # the refused request queued nothing

    monkeypatch.undo()
    processing.run_processing(*queued[0])
    assert results(client, cid, doc_id).json()["status"] == "DONE"


def test_s1_a_failed_model_call_is_recorded_and_stores_nothing(api):  # noqa: F811
    client, (cid, _), engine = api
    use(local(Down()))
    doc_id = upload(client, cid)
    res = process(client, cid, doc_id)
    assert res["status"] == "FAILED" and res["error"] == "model call failed; try again"
    assert nothing_stored(engine)
    evs, problems = events(engine, doc_id)
    assert [t for t, _ in evs] == ["DOCUMENT_UPLOADED", "PROCESSING_STARTED", "PROCESSING_FAILED"]
    assert problems == [] and "secret-detail" not in str(evs)
    use(recorded())  # a failed document can be processed again
    assert process(client, cid, doc_id)["status"] == "DONE"


def test_s1_a_failure_after_the_extraction_is_written_rolls_it_back(api, monkeypatch):  # noqa: F811
    client, (cid, _), engine = api
    use(recorded())
    doc_id = upload(client, cid)

    def boom(*a, **k):  # runs after the card and extraction rows have been flushed
        raise ValueError("rules crashed")

    monkeypatch.setattr(pipeline, "evaluate_extraction", boom)
    res = process(client, cid, doc_id)
    assert res["status"] == "FAILED" and res["error"] == "processing failed; try again"
    assert nothing_stored(engine)
    evs, problems = events(engine, doc_id)
    assert [t for t, _ in evs][-2:] == ["PROCESSING_STARTED", "PROCESSING_FAILED"]
    assert "DOCUMENT_CLASSIFIED" not in [t for t, _ in evs] and problems == []


def test_s1_a_failed_rerun_keeps_the_earlier_result(api):  # noqa: F811
    client, (cid, _), engine = api
    use(recorded())
    doc_id = upload(client, cid)
    first = process(client, cid, doc_id)
    use(local(Down()))
    res = process(client, cid, doc_id)
    assert res["status"] == "FAILED" and res["extraction_id"] == first["extraction_id"]
    assert count(engine, Extraction) == 1


def test_s1_an_interrupted_run_reads_as_failed_and_its_late_result_is_discarded(api):  # noqa: F811
    client, (cid, _), engine = api
    use(recorded())
    doc_id = upload(client, cid)
    with Session(engine) as s:  # a run that started long ago and never reported back
        old = append_event(
            s, chain_id=doc_chain_id(doc_id), client_id=cid,
            event_type=AuditEventType.PROCESSING_STARTED, actor_type=ActorType.SYSTEM,
            actor_id="test", payload={"document_id": doc_id},
            created_at=datetime.now(UTC) - timedelta(hours=1),
        )  # fmt: skip
        old_seq = old.seq
        s.commit()
    res = results(client, cid, doc_id).json()
    assert res["status"] == "FAILED" and "interrupted" in res["error"]
    assert process(client, cid, doc_id)["status"] == "DONE"  # allowed again

    before, _ = events(engine, doc_id)
    packs = load_packs()
    processing.run_processing(engine, doc_id, old_seq, recorded(), packs)  # the old run returns
    processing.run_processing(engine, doc_id, old_seq, local(Down()), packs)
    assert events(engine, doc_id) == (before, [])
    assert count(engine, Extraction) == 1


def test_s1_two_starts_at_once_on_postgres_only_one_wins(pg_url, monkeypatch):
    from alembic.config import Config
    from sqlalchemy import create_engine, text

    from alembic import command

    monkeypatch.setenv("DATABASE_URL", pg_url)
    eng = create_engine(pg_url)
    with eng.begin() as c:
        c.execute(text("DROP SCHEMA public CASCADE; CREATE SCHEMA public"))
    backend = FIXTURES.parents[2]
    cfg = Config(str(backend / "alembic.ini"))
    cfg.set_main_option("script_location", str(backend / "alembic"))
    cfg.set_main_option("sqlalchemy.url", pg_url)
    command.upgrade(cfg, "head")
    with Session(eng) as s:
        client = Client(name="PG (synthetic)")
        s.add(client)
        s.flush()
        doc = Document(
            client_id=client.id, sha256="a" * 64, mime="image/jpeg", size=1,
            original_filename="f", storage_key="a" * 64, content=b"x",
        )  # fmt: skip
        s.add(doc)
        s.commit()
        doc_id = doc.id

    gate = Barrier(2)

    def start(_):
        with Session(eng) as s:
            document = s.get(Document, doc_id)
            gate.wait()
            try:
                processing.start_processing(s, document)
                return "started"
            except processing.AlreadyProcessing:
                return "refused"

    with ThreadPoolExecutor(2) as pool:
        assert sorted(pool.map(start, range(2))) == ["refused", "started"]
    eng.dispose()
