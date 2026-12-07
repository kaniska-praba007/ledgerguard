"""Real model answers for three D1 bills (`just extract-live --record`), replayed with no live
call: the rule outcomes must be the ones the D1 manifest expects. D1 is development data, so this
is a regression check, not an accuracy measurement."""

import json
from hashlib import sha256
from pathlib import Path

import pytest

from app.agents.config import ModelConfig
from app.agents.document import DocumentAgent
from app.agents.llm import RecordedClient
from app.rules.base import RuleContext
from app.rules.service import run_rules
from app.runtime.port import DocumentRequest
from tests.rule_helpers import EVAL_DAY, PACKS

D1 = Path(__file__).resolve().parents[2] / "data" / "synthetic" / "d1"
RECORDED = Path(__file__).parent / "fixtures" / "model" / "recorded"
MANIFEST = {b["id"]: b for b in json.loads((D1 / "manifest.json").read_text("utf-8"))["bills"]}


@pytest.mark.parametrize("bill_id", ["d1-001", "d1-004", "d1-008"])
def test_s1_recorded_d1_rules_match_the_manifest(bill_id):
    bill = MANIFEST[bill_id]
    content = (D1 / bill["files"]["pdf"]).read_bytes()
    config = ModelConfig(extract="gemini-3.8-flash", escalate="gemini-3.8-flash")
    client = RecordedClient.from_file(RECORDED / f"{bill_id}.json")
    run = DocumentAgent(client, config).run(
        DocumentRequest(
            document_id=1,
            client_id=1,
            sha256=sha256(content).hexdigest(),
            mime="application/pdf",
            content=content,
            packs=PACKS,
            evaluated_on=EVAL_DAY,
        )  # fmt: skip
    )
    assert run.classification["doc_type"] == bill["doc_type"]
    actual = []
    if run.extraction:
        ctx = RuleContext(run.extraction.fields, run.extraction.doc_type, PACKS, EVAL_DAY)
        actual = [(o.rule_id, o.status.value) for o in run_rules(ctx, [])]
    assert actual == [(e["rule_id"], e["status"]) for e in bill["expected_rules"]]
