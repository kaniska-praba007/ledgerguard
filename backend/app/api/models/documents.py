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


class ExtractedField(BaseModel):
    value: str | None = None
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
