"""The AgentRuntime port (docs/14 §5-7, non-negotiable 7). Agents run behind it: `LocalRuntime` is
the default and the one tests run against; a Lyzr adapter (S7) must produce cards with the same
actions on the D1 sample (RQ-17).

Four methods, one per agent. Each produces a Decision Card. `run_document` also hands back the
structured extraction (`DocumentRun.extraction`) because a document run has a result besides its
card; the card stays the audit record and is what the verifier checks.

`run_exception`, `run_resolution` and `run_watcher` are the monthly loop's steps (S2 plan §7). Each
takes an `AgentStepRequest`: the facts the loop gathered with rule functions (matches, figures,
cases, timing). An agent never computes money or decides pass/fail; it cites rule results, and the
verifier recomputes every number it states. The step returns `AgentStep`: the card, plus the
proposals (L2, awaiting approval) and feed lines it wants recorded. Nothing is stored until the
verifier accepts the card.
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


@dataclass
class AgentStepRequest:
    """One scheduled step of the monthly loop. No database handle: the loop gathers the facts.

    `facts` holds rule outputs only (JSON-friendly; money as strings), keyed by what they are:
    e.g. "matches", "cases", "figures", "timing", "drafts". `learned_rules` are the business's
    ACTIVE remembered rules; an agent cites a rule's id when one shapes its proposal.
    """

    client_id: int
    period: str  # tax period, yyyy-mm
    run_kind: str  # app.db.enums.RunKind value
    as_of: date  # the business date of the run (real date, or the demo's "run as of")
    packs: PackRegistry
    facts: dict[str, Any] = field(default_factory=dict)
    learned_rules: list[dict[str, Any]] = field(default_factory=list)
    prev_card_hash: str | None = None


@dataclass
class ExceptionRequest(AgentStepRequest):
    """The 8th: IMS/2A view against purchase bills; opens chase, unknown and timing cases."""


@dataclass
class ResolutionRequest(AgentStepRequest):
    """The 9th: chase drafts in each supplier's language (template-first, linted)."""


@dataclass
class WatcherRequest(AgentStepRequest):
    """The 14th (2B), the 20th (deposit reminder) and the next 14th (closure check)."""


@dataclass
class AgentStep:
    card: dict[str, Any]
    proposals: list[dict[str, Any]] = field(default_factory=list)  # L2: awaiting approval
    feed: list[dict[str, Any]] = field(default_factory=list)  # plain-English lines for the feed


class AgentRuntime(Protocol):
    def run_document(self, request: DocumentRequest) -> DocumentRun: ...

    def run_exception(self, request: ExceptionRequest) -> AgentStep: ...

    def run_resolution(self, request: ResolutionRequest) -> AgentStep: ...

    def run_watcher(self, request: WatcherRequest) -> AgentStep: ...
