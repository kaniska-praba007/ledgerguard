"""StorageAdapter: where original bytes live (decision 3: Postgres bytea for the prototype).

`put` returns a key; the key is stored in `documents.storage_key` next to `storage_backend`, so a
move to object storage changes data, not schema. For POSTGRES the key is the SHA-256 (content
addressed) and the bytes are written to `documents.content` by the caller that inserts the row.
Tenant scoping is the caller's job: it looks up the document by client first.

SHARED rows keep no bytes of their own: `put_original` stores a file once in `originals`, and every
row with that SHA-256 points at it. Used for sample business copies.
"""

from dataclasses import dataclass
from hashlib import sha256 as _sha256
from typing import Protocol

from sqlmodel import Session, select

from app.db.enums import StorageBackend
from app.db.models import Document, Original

MAX_UPLOAD_BYTES = 5 * 1024 * 1024


class FileTooLarge(Exception):
    pass


class StoredObjectMissing(Exception):
    pass


class StoredObjectCorrupt(Exception):
    """Stored bytes no longer match their SHA-256."""


@dataclass(frozen=True)
class StoredBlob:
    backend: str
    key: str
    sha256: str
    size: int
    content: bytes | None  # set when the backend keeps bytes in documents.content (POSTGRES)


class StorageAdapter(Protocol):
    def put(self, data: bytes) -> StoredBlob: ...

    def get(self, key: str) -> bytes: ...

    def sha256(self, key: str) -> str:
        """SHA-256 recomputed from the stored bytes (never the recorded value)."""
        ...


def put_original(session: Session, data: bytes) -> str:
    """Store `data` once and return its SHA-256."""
    if len(data) > MAX_UPLOAD_BYTES:
        raise FileTooLarge(f"{len(data)} bytes exceeds {MAX_UPLOAD_BYTES}")
    digest = _sha256(data).hexdigest()
    if session.get(Original, digest) is None:
        session.add(Original(sha256=digest, size=len(data), content=data))
        session.flush()
    return digest


class PostgresByteaStorage:
    """Bytes are kept in `documents.content`; `put` hashes and enforces the size cap."""

    def __init__(self, session: Session) -> None:
        self._session = session

    def put(self, data: bytes) -> StoredBlob:
        if len(data) > MAX_UPLOAD_BYTES:
            raise FileTooLarge(f"{len(data)} bytes exceeds {MAX_UPLOAD_BYTES}")
        digest = _sha256(data).hexdigest()
        return StoredBlob(
            backend=StorageBackend.POSTGRES.value,
            key=digest,
            sha256=digest,
            size=len(data),
            content=data,
        )

    def get(self, key: str) -> bytes:
        stmt = select(Document.sha256, Document.content).where(
            Document.storage_backend == StorageBackend.POSTGRES.value,
            Document.storage_key == key,
        )
        row = self._session.exec(stmt).first()
        if row is None or row.content is None:
            shared = self._session.get(Original, key)
            if shared is None:
                raise StoredObjectMissing(key)
            row = (shared.sha256, shared.content)
        recorded, content = row
        if _sha256(content).hexdigest() != recorded:
            raise StoredObjectCorrupt(f"object {key} fails its SHA-256 check")
        return content

    def sha256(self, key: str) -> str:
        return _sha256(self.get(key)).hexdigest()
