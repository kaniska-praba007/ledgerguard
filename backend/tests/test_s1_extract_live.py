import json

from app.agents.llm import RecordedClient
from app.scripts import extract_live
from tests import model_fixtures as mf


def test_s1_extract_live_prints_fields_and_saves_a_recorded_fixture(tmp_path, monkeypatch, capsys):
    monkeypatch.setenv("GEMINI_MODEL_EXTRACT", "gemini-3.8-flash")
    monkeypatch.setenv("GEMINI_MODEL_ESCALATE", "gemini-escalate-test")
    monkeypatch.setattr(extract_live, "RECORDED_DIR", tmp_path / "recorded")
    bill = tmp_path / "bill.jpg"
    bill.write_bytes(b"\xff\xd8synthetic")  # stands in for a real image

    rc = extract_live.main([str(bill), "--record"], client=RecordedClient(mf.cement_bill()))
    out = capsys.readouterr().out

    assert rc == 0
    assert "supplier_gstin" in out and "TAX_RATE: FAIL (hedged)" in out and "line 1:" in out
    assert "GEMINI_API_KEY" not in out
    saved = tmp_path / "recorded" / "bill.json"
    body = json.loads(saved.read_text("utf-8"))
    assert body["_synthetic"] is False and set(body["steps"]) == {"classify", "extract"}
    assert RecordedClient.from_file(saved).steps["classify"]["doc_type"] == "INVOICE"


def test_s1_extract_live_without_record_writes_no_fixture(tmp_path, monkeypatch):
    monkeypatch.setenv("GEMINI_MODEL_EXTRACT", "m1")
    monkeypatch.setenv("GEMINI_MODEL_ESCALATE", "m2")
    monkeypatch.setattr(extract_live, "RECORDED_DIR", tmp_path / "recorded")
    bill = tmp_path / "menu.png"
    bill.write_bytes(b"\x89PNG")
    assert extract_live.main([str(bill)], client=RecordedClient(mf.not_an_invoice())) == 0
    assert not (tmp_path / "recorded").exists()
