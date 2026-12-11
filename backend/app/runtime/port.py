"""The AgentRuntime port (docs/14 §5-7, non-negotiable 7). Agents run behind it: `LocalRuntime` is
the default and the one tests run against; a Lyzr adapter (S7) must pass the same contract tests
(tests/test_rq17_runtime_contract.py) and give the same actions on the sample month (RQ-17).

Four methods, one per card agent. Each produces a Decision Card. `run_document` also hands back
the structured extraction (`DocumentRun.extraction`) because a document run has a result besides
its card; the card stays the audit record and is what the verifier checks.

`run_exception`, `run_resolution` and `run_watcher` serve the monthly loop. Each takes an
`AgentStepRequest`: one `StepTask` whose action the rules have already decided. The runtime only
writes the words, and returns `AgentStep`: the card and the structured output.

A runtime is trusted with nothing. It gets copies of the task and read-only tools, no database
and no write tool. The verifier, the autonomy policy, the budget, the kill switch, the fallback
templates and the audit log are all outside it (app/agents/orchestrator.py), so changing the
runtime cannot skip any of them.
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


@dataclass(frozen=True)
class DraftFacts:
    """Everything a message may state. An amount, bill number, GSTIN, date or name that is not
    here is made up, and the verifier rejects it."""

    money: tuple[str, ...] = ()  # decimal strings in rupees
    bill_numbers: tuple[str, ...] = ()
    gstins: tuple[str, ...] = ()
    dates: tuple[str, ...] = ()  # yyyy-mm-dd
    numbers: tuple[str, ...] = ()  # other figures, e.g. a rate or an HSN code
    names: tuple[str, ...] = ()  # people, businesses, towns, as written in Latin script


@dataclass(frozen=True)
class StepTask:
    """One thing for one agent to word. Code has gathered the facts with rule functions and
    decided the action; no part of this comes from a model."""

    agent_id: str  # registry id, e.g. "chaser"
    prompt_id: str
    lang: str
    action: str  # app.db.enums.ActionType value
    evidence: Mapping[str, tuple[str, ...]]  # citable id -> the values it holds
    sources: Mapping[str, Mapping[str, str]]  # read tool -> the template values it returns
    claims: tuple[tuple[str, tuple[str, ...]], ...]  # (reason, cited ids), written by code
    facts: DraftFacts = DraftFacts()
    required: tuple[str, ...] = ()  # strings the text must contain, e.g. the bill number
    untrusted: Mapping[str, str] = field(default_factory=dict)  # bill text, supplier replies
    pack_versions: Mapping[str, int] = field(default_factory=dict)
    passport_id: int | None = None
    params: Mapping[str, Any] | None = None  # the card's proposed_action.params
    # Set: the model writes `{name}` and code fills these in (app/agents/slots.py)
    slots: Mapping[str, str] = field(default_factory=dict)
    required_slots: tuple[str, ...] = ()


@dataclass
class ModelCall:
    """One attempted model call, for the budget and the `model_calls` table."""

    prompt_id: str
    prompt_version: int
    provider: str
    model: str
    input_sha256: str
    output_sha256: str | None = None
    tokens_in: int = 0
    tokens_out: int = 0
    outcome: str = "OK"  # app.db.enums.CallOutcome value
    prompt_sha256: str = ""


@dataclass
class AgentStepRequest:
    """One step of the monthly loop. No database handle and no write tool."""

    client_id: int
    period: str  # tax period, yyyy-mm
    run_kind: str  # app.db.enums.RunKind value
    as_of: date  # the business date of the run (real date, or the demo's "run as of")
    decision_id: str
    task: StepTask
    agent: Any  # app.agents.registry.AgentSpec
    prompt: Any  # app.agents.prompts.Prompt
    tools: Any  # app.agents.tools.Toolbox: this agent's read tools
    pack_versions: Mapping[str, int]  # what the card must record, registry version included
    max_output_tokens: int = 800
    retry: tuple[str, ...] = ()  # why the checks refused the last attempt
    calls: list[ModelCall] = field(default_factory=list)  # the runtime reports its calls here
    learned_rules: list[dict[str, Any]] = field(default_factory=list)


@dataclass
class ExceptionRequest(AgentStepRequest):
    """Matcher: matching, cases and candidate-match questions."""


@dataclass
class ResolutionRequest(AgentStepRequest):
    """Chaser: supplier messages and reading replies."""


@dataclass
class WatcherRequest(AgentStepRequest):
    """Kaaval and the Explainer: reminders, summaries and "Why?"."""


@dataclass
class AgentStep:
    card: dict[str, Any]
    output: dict[str, Any]  # matches the prompt's output schema


class AgentRuntime(Protocol):
    name: str  # "local" or "lyzr"; recorded on every card

    def run_document(self, request: DocumentRequest) -> DocumentRun: ...

    def run_exception(self, request: ExceptionRequest) -> AgentStep: ...

    def run_resolution(self, request: ResolutionRequest) -> AgentStep: ...

    def run_watcher(self, request: WatcherRequest) -> AgentStep: ...
