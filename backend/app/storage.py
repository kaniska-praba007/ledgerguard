"""StorageAdapter: where original bytes live (decision 3: Postgres bytea for the prototype)."""

from dataclasses import dataclass
from hashlib import sha256
from typing import Protocol

from app.db.models import Document

MAX_UPLOAD_BYTES = 5 * 1024 * 1024


class FileTooLarge(Exception):
    pass


class StoredObjectCorrupt(Exception):
    """Stored bytes no longer match their SHA-256."""


@dataclass(frozen=True)
class StoredBlob:
    sha256: str
    size: int
    content: bytes


class StorageAdapter(Protocol):
    def put(self, data: bytes) -> StoredBlob: ...

    def get(self, document: Document) -> bytes: ...


class PostgresByteaStorage:
    """Bytes are kept in `documents.content`; `put` hashes and enforces the size cap."""

    def put(self, data: bytes) -> StoredBlob:
        if len(data) > MAX_UPLOAD_BYTES:
            raise FileTooLarge(f"{len(data)} bytes exceeds {MAX_UPLOAD_BYTES}")
        return StoredBlob(sha256=sha256(data).hexdigest(), size=len(data), content=data)

    def get(self, document: Document) -> bytes:
        if sha256(document.content).hexdigest() != document.sha256:
            raise StoredObjectCorrupt(f"document {document.id} fails its SHA-256 check")
        return document.content
