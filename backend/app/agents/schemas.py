"""JSON Schemas handed to the model (structured output), built from the contract field names so
the model's field names cannot drift from the ones the rules read."""

from typing import Any

from app.agents.fields import FLAT_FIELDS, LINE_ITEMS
from app.api.models.documents import LINE_FIELD_NAMES
from app.db.enums import DocType

UNSURE = "UNSURE"
CLASSES = [*(d.value for d in DocType), UNSURE]

_ENTRY: dict[str, Any] = {
    "type": "object",
    "properties": {
        "value": {"type": ["string", "null"]},
        "confidence": {"type": "number", "minimum": 0, "maximum": 1},
    },
    "required": ["value", "confidence"],
}


def _object(names) -> dict[str, Any]:
    return {
        "type": "object",
        "properties": {n: _ENTRY for n in names},
        "required": list(names),
    }


CLASSIFY_SCHEMA: dict[str, Any] = {
    "type": "object",
    "properties": {
        "doc_type": {"type": "string", "enum": CLASSES},
        "confidence": {"type": "number", "minimum": 0, "maximum": 1},
        "reason": {"type": "string"},
    },
    "required": ["doc_type", "confidence", "reason"],
}

EXTRACT_SCHEMA: dict[str, Any] = {
    "type": "object",
    "properties": {
        "fields": _object(FLAT_FIELDS),
        LINE_ITEMS: {"type": "array", "items": _object(LINE_FIELD_NAMES)},
    },
    "required": ["fields", LINE_ITEMS],
}

ESCALATE_SCHEMA: dict[str, Any] = {
    "type": "object",
    "properties": {
        "fields": {
            "type": "array",
            "items": {
                "type": "object",
                "properties": {"path": {"type": "string"}, **_ENTRY["properties"]},
                "required": ["path", "value", "confidence"],
            },
        }
    },
    "required": ["fields"],
}
