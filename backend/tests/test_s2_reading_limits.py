"""One switch stops every model call, bill reading included, and every call counts toward one cap
(decision of 11 Dec 2026). A bill is still stored, unchanged, and is read later."""

from datetime import UTC, datetime
from decimal import Decimal

from sqlmodel import Session, select

from app.agents.llm import ModelResponse, RecordedClient
from app.agents.metering import MeteredClient
from app.agents.prompts import load_library
from app.agents.record import usage_today
from app.db.models import Document, ModelCallRow
from app.runtime.catch_up import RUN_TOKEN_ENV
from tests.test_s1_pipeline import BILL, FIXTURES, api, local, upload, use  # noqa: F401

SWITCH = "AGENT_KILL_SWITCH"


class Counting(RecordedClient):
    """The recorded cement bill, reporting tokens as a real model would."""

    def generate(self, **call) -> ModelResponse:
        answer = super().generate(**call)
        return ModelResponse(answer.text, answer.model, 1000, 200)


def reader():
    recorded = Counting(RecordedClient.from_file(FIXTURES / "cement_nov_intra.json").steps)
    use(local(MeteredClient(recorded)))
    return recorded


def results(client, cid, doc_id):
    return client.get(f"/documents/{doc_id}/results", params={"client_id": cid}).json()


def ask_to_read(client, cid, doc_id):
    r = client.post(f"/documents/{doc_id}/process", params={"client_id": cid})
    assert r.status_code == 202, r.text
    return r.json()["status"]


def calls(engine):
    with Session(engine) as s:
        return list(s.exec(select(ModelCallRow).order_by(ModelCallRow.id)))


def test_s2_every_reading_call_is_recorded_and_counted(api):  # noqa: F811
    client, (cid, _), engine = api
    recorded = reader()
    doc = upload(client, cid)
    assert ask_to_read(client, cid, doc) == "PROCESSING"
    assert results(client, cid, doc)["status"] == "DONE"
    rows = calls(engine)
    assert len(rows) == len(recorded.calls) >= 2
    assert {(r.agent_id, r.run_kind, r.outcome) for r in rows} == {("reader", "DOCUMENT", "OK")}
    first = load_library()["p-bill-classify-01"]  # versioned like every other model call
    assert (rows[0].prompt_id, rows[0].prompt_version, rows[0].prompt_sha256) == (
        first.id,
        first.version,
        first.sha256,
    )
    assert rows[0].output_sha256
    with Session(engine) as s:
        assert usage_today(s)[0] == 1200 * len(rows)


def test_s2_a_failed_reading_call_is_still_recorded(api):  # noqa: F811
    client, (cid, _), engine = api
    use(local(MeteredClient(RecordedClient({}))))  # the model "fails"
    doc = upload(client, cid)
    ask_to_read(client, cid, doc)
    assert results(client, cid, doc)["status"] == "FAILED"
    assert [r.outcome for r in calls(engine)] == ["ERROR"]


def test_s2_kill_switch_stores_the_bill_and_reads_it_later(api, monkeypatch):  # noqa: F811
    client, (cid, _), engine = api
    recorded = reader()
    monkeypatch.setenv(SWITCH, "1")
    doc = upload(client, cid)
    with Session(engine) as s:
        assert s.get(Document, doc).content == BILL  # stored unchanged
    waiting = results(client, cid, doc)
    assert waiting["status"] == "WAITING" and "kill switch" in waiting["error"]
    assert ask_to_read(client, cid, doc) == "WAITING"
    assert recorded.calls == [] and calls(engine) == []

    # the daily tick leaves it alone while the switch is on, and reads it once it is off
    monkeypatch.setenv(RUN_TOKEN_ENV, "s3cret-token")
    token = {"Authorization": "Bearer s3cret-token"}
    assert client.post("/api/agent-runs/tick", headers=token).status_code == 200
    assert recorded.calls == []
    monkeypatch.setenv(SWITCH, "0")
    from app.api import story_routes

    monkeypatch.setattr(story_routes, "get_runtime", lambda request: local(MeteredClient(recorded)))
    assert client.post("/api/agent-runs/tick", headers=token).status_code == 200
    assert results(client, cid, doc)["status"] == "DONE"


def test_s2_switching_on_during_a_read_leaves_the_bill_waiting(api, monkeypatch):  # noqa: F811
    client, (cid, _), engine = api
    inner = Counting(RecordedClient.from_file(FIXTURES / "cement_nov_intra.json").steps)

    class SwitchesOn:
        def generate(self, **call):
            answer = inner.generate(**call)
            monkeypatch.setenv(SWITCH, "1")  # after the first call
            return answer

    use(local(MeteredClient(SwitchesOn())))
    doc = upload(client, cid)
    ask_to_read(client, cid, doc)
    out = results(client, cid, doc)
    assert out["status"] == "WAITING" and out["extraction_id"] is None
    assert len(inner.calls) == 1 and len(calls(engine)) == 1  # the call made is still counted


def test_s2_the_daily_cap_covers_reading(api, monkeypatch):  # noqa: F811
    client, (cid, _), engine = api
    recorded = reader()
    monkeypatch.setenv("AGENT_DAILY_COST_CAP_USD", "1")
    monkeypatch.setenv("AGENT_PRICE_INPUT_USD_PER_MTOK", "1")
    monkeypatch.setenv("AGENT_PRICE_OUTPUT_USD_PER_MTOK", "1")
    with Session(engine) as s:  # an agent has already spent the day's money
        s.add(
            ModelCallRow(
                client_id=cid, period="2026-11", run_kind="CHASE", agent_id="chaser",
                decision_id="d", prompt_id="p-chase-r1-01", prompt_version=1, prompt_sha256="s",
                provider="recorded", model="recorded", input_sha256="h", outcome="OK",
                cost_usd=Decimal("1"), created_at=datetime.now(UTC),
            )
        )  # fmt: skip
        s.commit()
    doc = upload(client, cid)
    assert ask_to_read(client, cid, doc) == "WAITING"
    assert "cost cap" in results(client, cid, doc)["error"]
    assert recorded.calls == []
