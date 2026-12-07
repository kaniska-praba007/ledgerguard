"""The AgentRuntime port (docs/14 §5-7, non-negotiable 7). Agents run behind it: `LocalRuntime` is
the default and the one tests run against; a Lyzr adapter (S7) must produce cards with the same
actions on the D1 sample (RQ-17).

Three methods, one per agent. Each produces a Decision Card. `run_document` also hands back the
structured extraction (`DocumentRun.extraction`) because a document run has a result besides its
card; the card stays the audit record and is what the verifier checks. `run_exception` and
`run_resolution` return a bare card; both arrive in S3.
"""

from collections.abc import Mapping
from dataclasses import dataclass, field
from datetime import date
from typing import Any, Protocol

from app.rules.packs import PackRegistry


@dataclass
class DocumentRequest:
    """Everything the document agent may read. No database handle: the pipeline gathers it."""

    document_id: int
    client_id: int
    sha256: str
    mime: str
    content: bytes
    packs: PackRegistry
    evaluated_on: date
    others: list[dict[str, Any]] = field(default_factory=list)  # duplicate-rule keys of other docs
    prev_card_hash: str | None = None  # last card of this document's chain, if any


@dataclass
class ExtractionDraft:
    """What `extractions` stores: `fields` = {name: {value, confidence, uncertain}}, with
    `line_items` holding a list of lines, each a mapping of field name to such an entry."""

    doc_type: str
    fields: dict[str, Any]
    model_name: str
    prompt_version: str


@dataclass
class DocumentRun:
    card: dict[str, Any]
    extraction: ExtractionDraft | None  # None when nothing was extracted (NOT_INVOICE, abstain)
    raw_outputs: Mapping[str, str] = field(default_factory=dict)  # sha256 -> raw model text
    classification: Mapping[str, Any] = field(default_factory=dict)  # doc_type, confidence


class ExceptionRequest(Protocol): ...  # S3


class ResolutionRequest(Protocol): ...  # S3


class AgentRuntime(Protocol):
    def run_document(self, request: DocumentRequest) -> DocumentRun: ...

    def run_exception(self, request: ExceptionRequest) -> dict[str, Any]: ...

    def run_resolution(self, request: ResolutionRequest) -> dict[str, Any]: ...
