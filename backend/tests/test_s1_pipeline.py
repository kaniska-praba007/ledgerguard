import hashlib
import io
from pathlib import Path

import pytest
from fastapi.testclient import TestClient
from sqlmodel import Session, select

from app.agents.card import hash_ok, seal
from app.agents.config import ModelConfig
from app.agents.document import DocumentAgent
from app.agents.llm import RecordedClient
from app.api.routes import get_runtime
from app.audit.chain import doc_chain_id, verify_chain
from app.db.models import AuditEvent, Client, DecisionCard, Document, Extraction, RuleResult
from app.db.session import get_session
from app.main import app
from app.runtime.local import LocalRuntime

FIXTURES = Path(__file__).parent / "fixtures" / "model"
CONFIG = ModelConfig(extract="gemini-3.8-flash", escalate="gemini-escalate-test")
BILL = b"\xff\xd8synthetic-cement-bill"


def local(client) -> LocalRuntime:
    return LocalRuntime(DocumentAgent(client, CONFIG))


class Tampered:
    """A runtime that returns a real card after changing it and re-sealing it with a valid hash,
    as a faulty or hostile agent would. The pipeline must still reject it."""

    def __init__(self, inner, change):
        self.inner, self.change = inner, change

    def run_document(self, request):
        run = self.inner.run_document(request)
        card = {k: v for k, v in run.card.items() if k != "hash"}
        self.change(card)
        run.card = seal(card)
        return run


@pytest.fixture
def api(engine):
    def override():
        with Session(engine) as s:
            yield s

    app.dependency_overrides[get_session] = override
    with Session(engine) as s:
        a, b = Client(name="A (synthetic)"), Client(name="B (synthetic)")
        s.add_all([a, b])
        s.commit()
        ids = (a.id, b.id)
    yield TestClient(app, raise_server_exceptions=False), ids, engine
    app.dependency_overrides.clear()


def use(runtime):
    app.dependency_overrides[get_runtime] = lambda: runtime


def upload(client, cid, data=BILL, mime="image/jpeg", name="bill.jpg"):
    r = client.post(
        "/documents", params={"client_id": cid}, files=[("files", (name, io.BytesIO(data), mime))]
    )
    assert r.status_code == 201
    return r.json()["items"][0]["document"]["id"]


def count(engine, model):
    with Session(engine) as s:
        return len(s.exec(select(model)).all())


def events(engine, doc_id):
    with Session(engine) as s:
        rows = s.exec(
            select(AuditEvent)
            .where(AuditEvent.chain_id == doc_chain_id(doc_id))
            .order_by(AuditEvent.seq)
        ).all()
        return [(r.event_type, r.payload) for r in rows], verify_chain(rows)


def test_s1_nov_intra_state_cement_bill_end_to_end(api):
    client, (cid, _), engine = api
    use(local(RecordedClient.from_file(FIXTURES / "cement_nov_intra.json")))
    doc_id = upload(client, cid)

    r = client.post(f"/documents/{doc_id}/process", params={"client_id": cid})
    assert r.status_code == 200, r.text
    body = r.json()
    status = {x["rule_id"]: x["status"] for x in body["rule_results"]}
    assert status["TAX_RATE"] == "FAIL" and status["TAX_TYPE"] == "PASS"
    assert body["doc_type"] == "INVOICE" and body["proposed_action"] == "OPEN_PASSPORT"
    assert body["confidence"] == "NEEDS_PROFESSIONAL_REVIEW"

    res = client.get(f"/documents/{doc_id}/results", params={"client_id": cid}).json()
    assert res["doc_type"] == "INVOICE" and res["extraction_version"] == 1
    assert res["fields"]["supplier_gstin"]["confidence"] == 0.97
    assert res["fields"]["line_items"]["value"][0]["hsn_code"]["value"] == "2523"
    rate = next(x for x in res["rule_results"] if x["rule_id"] == "TAX_RATE")
    assert rate["pack_ref"] == {
        "id": "gst.tax_rates_demo", "version": 3, "status": "UNVERIFIED", "hedged": True,
    }  # fmt: skip
    assert rate["hedged"] is True and "Potential reconciliation issue" in rate["message"]
    assert "line 1 (HSN 2523)" in rate["message"]
    tax_type = next(x for x in res["rule_results"] if x["rule_id"] == "TAX_TYPE")
    assert tax_type["message"] == "Tax heads fit the supplier and recipient States."
    assert (
        len(res["rule_results"]) == len(body["rule_results"]) == 8
    )  # GSTIN x2, total, line, tax type, tax rate, duplicate, missing

    with Session(engine) as s:
        card_row = s.get(DecisionCard, res["decision_id"])
        ex = s.exec(select(Extraction)).one()
        assert card_row.verifier_ok and all(card_row.card["verifier"].values())
        assert hash_ok(card_row.card) and ex.decision_card_id == card_row.decision_id
        assert ex.model_name == "gemini-3.8-flash" and ex.prompt_version == "p-extract-02"
        doc = s.get(Document, doc_id)
        assert doc.sha256 == hashlib.sha256(BILL).hexdigest()  # original untouched
    evs, problems = events(engine, doc_id)
    assert [t for t, _ in evs] == [
        "DOCUMENT_UPLOADED", "DOCUMENT_CLASSIFIED", "EXTRACTION_CREATED", "RULE_EVALUATED",
        "DECISION_CARD_WRITTEN",
    ]  # fmt: skip
    assert problems == []
    written = evs[-1][1]
    assert (
        written["card_hash"] == card_row.card["hash"]
        and written["proposed_action"] == "OPEN_PASSPORT"
    )
    assert any(v for v in evs[2][1]["raw_outputs"].values())  # raw model text kept for replay


def test_ns21_not_an_invoice_is_classified_and_nothing_else_is_stored(api):
    client, (cid, _), engine = api
    recorded = RecordedClient.from_file(FIXTURES / "menu_not_invoice.json")
    use(local(recorded))
    doc_id = upload(client, cid, b"\xff\xd8menu", name="menu.jpg")
    r = client.post(f"/documents/{doc_id}/process", params={"client_id": cid})
    assert r.status_code == 200
    assert r.json()["doc_type"] == "NOT_INVOICE" and r.json()["proposed_action"] == "NO_ACTION"
    assert r.json()["extraction_id"] is None and r.json()["rule_results"] == []
    assert [c[0] for c in recorded.calls] == ["classify"]
    assert count(engine, Extraction) == 0 and count(engine, RuleResult) == 0
    assert count(engine, DecisionCard) == 1
    res = client.get(f"/documents/{doc_id}/results", params={"client_id": cid}).json()
    assert res["doc_type"] == "NOT_INVOICE" and res["fields"] == {} and res["rule_results"] == []
    evs, problems = events(engine, doc_id)
    assert "EXTRACTION_CREATED" not in [t for t, _ in evs] and problems == []


@pytest.mark.parametrize(
    "change,failed",
    [
        (
            lambda c: c.update(proposed_action={"type": "DRAFT_SUPPLIER_QUERY"}),
            "action_in_allowed_set",
        ),
        (lambda c: c["rationale"]["claims"][0].update(cites=["rule:INVENTED"]), "citations_valid"),
        (
            lambda c: c["rationale"]["claims"][0].update(text="Tax differs by 99,999."),
            "arithmetic_recomputed",
        ),
        (lambda c: c["rationale"]["claims"][0].update(text="Eligible for ITC."), "linter_ok"),
        (lambda c: c.update(surprise="x"), "schema_ok"),
    ],
)
def test_ns32_pipeline_rejects_a_bad_card_and_changes_no_state(api, change, failed):
    client, (cid, _), engine = api
    use(Tampered(local(RecordedClient.from_file(FIXTURES / "cement_nov_intra.json")), change))
    doc_id = upload(client, cid)
    r = client.post(f"/documents/{doc_id}/process", params={"client_id": cid})
    assert r.status_code == 422
    assert r.json()["detail"]["failed_check"] == failed
    assert count(engine, DecisionCard) == 0
    assert count(engine, Extraction) == 0 and count(engine, RuleResult) == 0
    evs, problems = events(engine, doc_id)
    assert [t for t, _ in evs] == ["DOCUMENT_UPLOADED", "CARD_REJECTED"] and problems == []
    assert evs[1][1]["failed_check"] == failed and evs[1][1]["problems"]
    assert client.get(f"/documents/{doc_id}/results", params={"client_id": cid}).status_code == 404


def test_ns32_a_card_whose_hash_was_edited_after_sealing_is_rejected(api):
    client, (cid, _), engine = api

    class Edited(Tampered):
        def run_document(self, request):
            run = self.inner.run_document(request)
            run.card = {**run.card, "confidence": "RULE_VERIFIED"}  # edited, hash now stale
            return run

    use(Edited(local(RecordedClient.from_file(FIXTURES / "cement_nov_intra.json")), None))
    doc_id = upload(client, cid)
    r = client.post(f"/documents/{doc_id}/process", params={"client_id": cid})
    assert r.status_code == 422 and any("hash" in p for p in r.json()["detail"]["problems"])
    assert count(engine, DecisionCard) == 0


def test_k5_reprocessing_adds_a_version_and_chains_the_new_card_onto_the_last(api):
    client, (cid, _), engine = api
    use(local(RecordedClient.from_file(FIXTURES / "cement_nov_intra.json")))
    doc_id = upload(client, cid)
    for _ in range(2):
        assert (
            client.post(f"/documents/{doc_id}/process", params={"client_id": cid}).status_code
            == 200
        )
    got = client.get(f"/documents/{doc_id}/extractions", params={"client_id": cid}).json()
    assert [e["version"] for e in got] == [1, 2]
    assert got[0]["fields"]["line_items"]["value"][0]["hsn_code"]["value"] == "2523"
    with Session(engine) as s:
        cards = {c.decision_id: c.card for c in s.exec(select(DecisionCard))}
    first, second = (cards[e["decision_card_id"]] for e in got)
    assert second["prev_hash"] == first["hash"] and first["prev_hash"] is None
    assert hash_ok(second, expected_prev_hash=first["hash"])
    assert (
        client.get(f"/documents/{doc_id}/results", params={"client_id": cid}).json()[
            "extraction_version"
        ]
        == 2
    )


def test_rq01_other_clients_documents_look_absent_and_bad_input_is_refused(api):
    client, (a, b), engine = api
    use(local(RecordedClient.from_file(FIXTURES / "cement_nov_intra.json")))
    doc_id = upload(client, a)
    for path in ("process",):
        assert (
            client.post(f"/documents/{doc_id}/{path}", params={"client_id": b}).status_code == 404
        )
    for path in ("results", "extractions"):
        assert client.get(f"/documents/{doc_id}/{path}", params={"client_id": b}).status_code == 404
    csv_id = upload(client, a, b"a,b\n1,2\n", "application/zip", "x.zip")
    assert client.post(f"/documents/{csv_id}/process", params={"client_id": a}).status_code == 415
    assert count(engine, DecisionCard) == 0


def test_s1_a_failed_model_call_stores_nothing_and_returns_502(api):
    client, (cid, _), engine = api

    class Down:
        def generate(self, **kw):
            raise RuntimeError("model call failed after one retry: quota")

    use(local(Down()))
    doc_id = upload(client, cid)
    assert client.post(f"/documents/{doc_id}/process", params={"client_id": cid}).status_code == 502
    assert count(engine, DecisionCard) == 0 and count(engine, Extraction) == 0


def test_s1_lineage_stays_a_501_stub_until_passports_exist(api):
    client, _, _ = api
    assert client.get("/passports/LG-0001/lineage").status_code == 501


def test_s1_pipeline_on_postgres_card_row_precedes_the_extraction_that_points_at_it(
    pg_url, monkeypatch
):
    """Postgres enforces the extractions.decision_card_id foreign key and the append-only
    triggers; SQLite does not, so the whole flow runs once against the real schema."""
    from alembic.config import Config
    from sqlalchemy import create_engine, text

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
    use(local(RecordedClient.from_file(FIXTURES / "cement_nov_intra.json")))
    try:
        with Session(eng) as s:
            c1 = Client(name="PG (synthetic)")
            s.add(c1)
            s.commit()
            cid = c1.id
        client = TestClient(app)
        doc_id = upload(client, cid)
        r = client.post(f"/documents/{doc_id}/process", params={"client_id": cid})
        assert r.status_code == 200, r.text
        status = {x["rule_id"]: x["status"] for x in r.json()["rule_results"]}
        assert status["TAX_RATE"] == "FAIL" and status["TAX_TYPE"] == "PASS"
        assert (
            client.post(f"/documents/{doc_id}/process", params={"client_id": cid}).status_code
            == 200
        )
        evs, problems = events(eng, doc_id)
        assert problems == [] and evs[-1][0] == "DECISION_CARD_WRITTEN"
    finally:
        app.dependency_overrides.clear()
