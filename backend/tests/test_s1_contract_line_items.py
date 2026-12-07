"""PR-3a contract: line_items carry per-field confidence; new audit event types."""

from app.api.models.documents import LINE_FIELD_NAMES, ExtractedField, ExtractionOut
from app.db.enums import AuditEventType

LINE = {n: {"value": "1", "confidence": 0.9, "uncertain": False} for n in LINE_FIELD_NAMES}


def test_rq04_line_items_field_round_trips_with_per_line_confidence():
    f = ExtractedField.model_validate({"value": [LINE, LINE], "confidence": 0.9})
    assert isinstance(f.value, list) and f.value[0]["hsn_code"].confidence == 0.9
    assert ExtractedField.model_validate(f.model_dump()) == f


def test_rq04_plain_fields_keep_a_string_value():
    assert ExtractedField(value="27AAAAA0000A1Z2", confidence=0.9).value == "27AAAAA0000A1Z2"
    assert ExtractedField(confidence=0.1, uncertain=True).value is None


def test_rq04_line_contract_names_the_fields_the_rules_read():
    for name in ("hsn_code", "taxable_value", "cgst_amount", "sgst_amount", "igst_amount"):
        assert name in LINE_FIELD_NAMES


def test_rq06_line_contract_carries_a_rate_per_tax_head():
    for name in ("cgst_rate", "sgst_rate", "igst_rate"):
        assert name in LINE_FIELD_NAMES


def test_s1_extraction_out_accepts_line_items_in_fields():
    ExtractionOut.model_validate({
        "id": 1, "document_id": 1, "version": 1, "doc_type": "INVOICE", "model_name": "m",
        "prompt_version": "p-extract-01", "created_at": "2026-12-07T00:00:00Z",
        "fields": {"line_items": {"value": [LINE], "confidence": 0.9}},
    })  # fmt: skip


def test_s1_new_audit_event_types_exist():
    for name in ("DOCUMENT_CLASSIFIED", "EXTRACTION_CREATED", "DECISION_CARD_WRITTEN",
                 "CARD_REJECTED"):  # fmt: skip
        assert AuditEventType[name].value == name
