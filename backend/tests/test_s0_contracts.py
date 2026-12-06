import json
from datetime import UTC, date, datetime
from decimal import Decimal
from pathlib import Path

import pytest
from fastapi.testclient import TestClient
from jsonschema import Draft202012Validator
from sqlalchemy import text

from app.api.models.common import PackRef
from app.api.models.decision_card import DecisionCardOut
from app.api.models.rules import RuleResultOut
from app.db.models import Client, Document
from app.main import app
from app.storage import (
    MAX_UPLOAD_BYTES,
    FileTooLarge,
    PostgresByteaStorage,
    StoredObjectCorrupt,
    StoredObjectMissing,
)

ROOT = Path(__file__).resolve().parents[2]
CARD_SCHEMA = json.loads((ROOT / "schemas" / "decision_card.schema.json").read_text("utf-8"))
PACK_SCHEMA = json.loads((ROOT / "schemas" / "rule_pack.schema.json").read_text("utf-8"))

SAMPLE_CARD = {
    "decision_id": "dc-000123",
    "passport_id": 17,
    "ts": "2026-12-07T09:00:00Z",
    "agent": "RESOLUTION",
    "autonomy_level": "L2",
    "inputs": {"evidence_ids": ["ev-1"], "rule_pack_versions": {"gst.tolerances": 1}},
    "hypotheses": [{"cause": "timing", "supports": ["ev-1"], "against": [], "rank": 1}],
    "proposed_action": {"type": "DRAFT_SUPPLIER_QUERY"},
    "rationale": {"claims": [{"text": "Amounts differ", "cites": ["ev-1", "rule:M-002@v1"]}]},
    "confidence": "RULE_VERIFIED",
    "verifier": {
        "schema_ok": True, "citations_valid": True, "action_in_allowed_set": True,
        "linter_ok": True, "arithmetic_recomputed": True,
    },
    "approval": {"required": True, "by": None, "at": None},
    "model": {"name": "pinned-model", "prompt_version": "p-resolution-03", "temperature": 0},
    "prev_hash": None,
    "hash": "h",
}  # fmt: skip


def test_k5_decision_card_model_matches_schema():
    validator = Draft202012Validator(CARD_SCHEMA)
    validator.validate(SAMPLE_CARD)  # sample is schema-valid
    card = DecisionCardOut.model_validate(SAMPLE_CARD)  # schema-valid sample parses
    dumped = json.loads(card.model_dump_json(exclude_none=True))
    # keep explicit nulls the schema allows (prev_hash, approval.by/at)
    dumped["prev_hash"] = card.prev_hash
    dumped["approval"]["by"], dumped["approval"]["at"] = card.approval.by, card.approval.at
    validator.validate(dumped)  # model output is schema-valid


def test_k5_card_forbids_extra_properties_in_model_and_schema():
    validator = Draft202012Validator(CARD_SCHEMA)
    for bad in (
        {**SAMPLE_CARD, "surprise": 1},
        {**SAMPLE_CARD, "proposed_action": {"type": "DRAFT_SUPPLIER_QUERY", "allowed": True}},
        {**SAMPLE_CARD, "approval": {"required": True, "by": None, "at": None, "role": "x"}},
        {**SAMPLE_CARD, "model": {"name": "m", "prompt_version": "p", "vendor": "v"}},
        {**SAMPLE_CARD, "hypotheses": [{"cause": "c", "supports": [], "against": [], "rank": 1,
                                         "score": 0.9}]},
    ):  # fmt: skip
        assert list(validator.iter_errors(bad)), bad
        with pytest.raises(ValueError):
            DecisionCardOut.model_validate(bad)


def test_k5_card_ids_match_db_types_and_enums_are_upper_snake():
    # passport_id / approval.by are integer ids, like the decision_cards / approvals columns
    ok = {**SAMPLE_CARD, "approval": {"required": True, "by": 3, "at": "2026-12-07T10:00:00Z"}}
    Draft202012Validator(CARD_SCHEMA).validate(ok)
    assert DecisionCardOut.model_validate(ok).approval.by == 3
    for bad in (
        {**SAMPLE_CARD, "passport_id": "LG-0017"},
        {**SAMPLE_CARD, "agent": "resolution"},
        {**SAMPLE_CARD, "confidence": "rule_verified"},
        {**SAMPLE_CARD, "proposed_action": {"type": "draft_supplier_query"}},
    ):
        assert list(Draft202012Validator(CARD_SCHEMA).iter_errors(bad)), bad
        with pytest.raises(ValueError):
            DecisionCardOut.model_validate(bad)


def test_k5_model_rejects_what_schema_rejects():
    bad = {**SAMPLE_CARD, "proposed_action": {"type": "FILE_GSTR3B"}}
    with pytest.raises(ValueError):
        DecisionCardOut.model_validate(bad)
    assert list(Draft202012Validator(CARD_SCHEMA).iter_errors(bad))


def test_money_serialised_as_string():
    from pydantic import BaseModel

    class M(BaseModel):
        amount: Decimal

    assert json.loads(M(amount=Decimal("18000.00")).model_dump_json()) == {"amount": "18000.00"}


def test_ns30_unverified_pack_ref_is_hedged():
    assert PackRef(id="gst.gstin_format", version=1, status="UNVERIFIED").hedged is True
    assert PackRef(id="gst.tolerances", version=1, status="DESIGN_CHOICE").hedged is False
    r = RuleResultOut(
        id=1, rule_id="GSTIN_CHECKSUM", status="FAIL",
        pack_ref={"id": "gst.gstin_format", "version": 1, "status": "UNVERIFIED"},
        valid_date=date(2026, 11, 5), learned_at=datetime(2026, 12, 7, tzinfo=UTC),
        evaluated_at=datetime(2026, 12, 7, tzinfo=UTC),
    )  # fmt: skip
    assert json.loads(r.model_dump_json())["pack_ref"]["hedged"] is True


def test_s0_openapi_json_lists_contract_models_and_routes():
    spec = TestClient(app).get("/openapi.json").json()
    for path in ("/documents", "/passports/{ref}/lineage", "/decision-cards/{decision_id}"):
        assert path in spec["paths"]
    for model in ("DocumentOut", "ExtractionOut", "RuleResultOut", "PassportOut", "LineageOut",
                  "ApprovalOut", "DecisionCardOut", "UploadBatchResponse"):  # fmt: skip
        assert model in spec["components"]["schemas"]
    assert TestClient(app).get("/passports/LG-0001").status_code == 501


def _pack(**over):
    p = {
        "pack": "gst.example", "version": 1, "supersedes": None, "effective_from": "2017-07-01",
        "effective_to": None, "released_at": "2026-12-06", "status": "UNVERIFIED",
        "source": {"url": None, "citation": "Rule 46", "fetched_at": None, "sha256": None},
        "verified_by": None, "value": {}, "golden_tests": [],
    }  # fmt: skip
    p.update(over)
    return p


def test_k1_pack_schema_accepts_valid_and_rejects_invalid():
    v = Draft202012Validator(PACK_SCHEMA)
    assert not list(v.iter_errors(_pack()))
    assert list(v.iter_errors(_pack(status="MAYBE")))
    assert list(v.iter_errors(_pack(status="VERIFIED")))  # VERIFIED needs verified_by
    assert not list(v.iter_errors(_pack(status="VERIFIED", verified_by="A. Rao, CA — 2026-12-20")))
    no_source = _pack(source={"url": None, "citation": None, "fetched_at": None, "sha256": None})
    assert list(v.iter_errors(no_source))  # UNVERIFIED must cite what would settle it
    assert not list(v.iter_errors({**no_source, "status": "DESIGN_CHOICE"}))
    assert list(v.iter_errors({k: x for k, x in _pack().items() if k != "value"}))
    # released_at is required and must be a date string (learned_at = released_at, K2)
    assert list(v.iter_errors({k: x for k, x in _pack().items() if k != "released_at"}))
    assert list(v.iter_errors(_pack(released_at=None)))
    assert list(v.iter_errors(_pack(released_at="06/12/2026")))


def test_k1_real_packs_validate_against_schema():
    """Loads every pack file as YAML does (dates must be quoted strings, not date objects)."""
    import yaml

    files = sorted((ROOT / "rulepacks").rglob("*.yaml"))
    assert files, "no rule packs found"
    v = Draft202012Validator(PACK_SCHEMA)
    for f in files:
        pack = yaml.safe_load(f.read_text("utf-8"))
        errors = [e.message for e in v.iter_errors(pack)]
        assert not errors, f"{f.name}: {errors}"
        assert f.name == f"{pack['pack']}.v{pack['version']}.yaml", (
            f"{f.name}: name != pack+version"
        )


def test_rq01_storage_put_returns_key_and_caps_upload_size(session):
    st = PostgresByteaStorage(session)
    blob = st.put(b"abc")
    assert blob.sha256 == "ba7816bf8f01cfea414140de5dae2223b00361a396177a9cb410ff61f20015ad"
    assert blob.key == blob.sha256 and blob.backend == "POSTGRES" and blob.content == b"abc"
    with pytest.raises(FileTooLarge):
        st.put(b"x" * (MAX_UPLOAD_BYTES + 1))
    assert st.put(b"x" * MAX_UPLOAD_BYTES).size == MAX_UPLOAD_BYTES


def _store(session, data: bytes):
    st = PostgresByteaStorage(session)
    blob = st.put(data)
    client = Client(name="c")
    session.add(client)
    session.commit()
    session.add(
        Document(
            client_id=client.id,
            sha256=blob.sha256,
            mime="x",
            size=blob.size,
            original_filename="f",
            storage_backend=blob.backend,
            storage_key=blob.key,
            content=blob.content,
        )  # fmt: skip
    )
    session.commit()
    return st, blob


def test_rq01_storage_get_by_key_and_sha256(session):
    st, blob = _store(session, b"original")
    assert st.get(blob.key) == b"original"
    assert st.sha256(blob.key) == blob.sha256
    with pytest.raises(StoredObjectMissing):
        st.get("0" * 64)


def test_rq01_storage_get_detects_changed_bytes(session):
    st, blob = _store(session, b"original")
    # bypass the ORM guard the way a DB-level tamper would (SQLite has no trigger)
    session.execute(text("UPDATE documents SET content = :c"), {"c": b"altered"})
    session.commit()
    with pytest.raises(StoredObjectCorrupt):
        st.get(blob.key)
