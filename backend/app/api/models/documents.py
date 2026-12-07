from datetime import datetime

from pydantic import BaseModel, ConfigDict, Field

from app.db.enums import DocType


class DocumentOut(BaseModel):
    id: int
    client_id: int
    sha256: str = Field(min_length=64, max_length=64)
    mime: str
    size: int
    original_filename: str
    channel: str
    uploaded_at: datetime


class UploadResponse(BaseModel):
    document: DocumentOut
    duplicate_of: int | None = None  # existing document id when the same bytes were uploaded


class UploadBatchResponse(BaseModel):
    items: list[UploadResponse]


class LineEntry(BaseModel):
    """One field of one line item, with its own confidence."""

    value: str | None = None
    confidence: float = Field(ge=0, le=1)
    uncertain: bool = False


# Names a line item may hold (PR-3a). Money and quantities are strings (Decimal-safe).
LINE_FIELD_NAMES = (
    "hsn_code", "description", "quantity", "unit_price", "taxable_value",
    "cgst_amount", "sgst_amount", "igst_amount",
)  # fmt: skip


class ExtractedField(BaseModel):
    """`value` is a string for every field except `line_items`, whose value is a list of lines,
    each line a mapping of LINE_FIELD_NAMES to a LineEntry. For `line_items` the confidence is
    the extractor's confidence in the line list as a whole."""

    value: str | list[dict[str, LineEntry]] | None = None
    confidence: float = Field(ge=0, le=1)
    uncertain: bool = False  # below threshold: shown, never filled by guess (RQ-04)


class ExtractionOut(BaseModel):
    model_config = ConfigDict(protected_namespaces=())

    id: int
    document_id: int
    version: int
    doc_type: DocType
    fields: dict[str, ExtractedField]
    model_name: str
    prompt_version: str
    decision_card_id: str | None = None
    created_at: datetime
