"""Build agent steps from the prompts' own eval cases. SYNTHETIC data; no live model calls."""

from datetime import date

from app.agents.budget import AgentSettings, RunBudget
from app.agents.orchestrator import StepOutcome, run_agent_step
from app.agents.prompts import load_library
from app.agents.registry import load_registry
from app.agents.textmodel import RecordedText
from app.rules.packs import load_packs
from app.runtime.local import LocalRuntime
from app.runtime.port import DraftFacts, StepTask

PACKS = load_packs()
LIBRARY = load_library()
REGISTRY = load_registry()
AS_OF = date(2026, 12, 9)
LIVE = AgentSettings(live_draft_langs=frozenset({"en", "ta", "kn", "hi"}))
OFF = AgentSettings()

ACTIONS = {
    "p-chase-r1-01": "DRAFT_SUPPLIER_QUERY",
    "p-chase-r2-01": "DRAFT_SUPPLIER_QUERY",
    "p-corrected-bill-01": "DRAFT_SUPPLIER_QUERY",
    "p-candidate-match-01": "ASK_OWNER",
    "p-bookkeeper-gstin-01": "ASK_BOOKKEEPER",
    "p-reply-reader-01": "RECORD_EVIDENCE",
    "p-corrected-bill-02": "DRAFT_SUPPLIER_QUERY",
    "p-why-01": "NO_ACTION",
    "p-why-02": "NO_ACTION",
    "p-month-summary-01": "NO_ACTION",
    "p-ca-note-01": "NO_ACTION",
    "p-upload-nudge-01": "SEND_REMINDER",
    "p-matcher-note-01": "OPEN_PASSPORT",
    "p-kaaval-note-01": "UPDATE_CASE_STAGE",
    "p-ask-01": "NO_ACTION",
    "p-ask-02": "NO_ACTION",
    "p-month-summary-02": "NO_ACTION",
    "p-why-month-01": "NO_ACTION",
}

GOOD_DRAFT = LIBRARY["p-chase-r1-01"].eval_cases[0]["model_output"]


def task_for(
    prompt_id: str = "p-chase-r1-01",
    case: dict | None = None,
    *,
    lang: str | None = None,
    passport_id: int | None = None,
    untrusted: dict[str, str] | None = None,
) -> StepTask:
    prompt = LIBRARY[prompt_id]
    case = case or prompt.eval_cases[0]
    agent = REGISTRY.agent(prompt.agent)
    given = case["input"]
    read = next(t for t in agent.tools if t.startswith("read_"))
    return StepTask(
        agent_id=agent.id,
        prompt_id=prompt_id,
        lang=lang or case["lang"],
        action=ACTIONS[prompt_id],
        evidence={"case:eval": tuple(given["values"].values())},
        sources={read: given["values"]},
        claims=(("Checked against your records.", ("case:eval",)),),
        facts=DraftFacts(**{k: tuple(v) for k, v in given.get("facts", {}).items()}),
        required=tuple(given.get("required", ())),
        untrusted=untrusted if untrusted is not None else given.get("untrusted", {}),
        passport_id=passport_id,
    )


def recorded(prompt_id: str, *answers) -> LocalRuntime:
    return LocalRuntime(model=RecordedText({prompt_id: list(answers)}))


def run(
    runtime,
    task: StepTask,
    settings: AgentSettings = LIVE,
    budget: RunBudget | None = None,
    **more,
) -> StepOutcome:
    return run_agent_step(
        runtime,
        task,
        decision_id=more.pop("decision_id", "dc-1-2026-11-test"),
        client_id=more.pop("client_id", 1),
        period="2026-11",
        run_kind="CHASE",
        as_of=AS_OF,
        packs=PACKS,
        settings=settings,
        budget=budget or RunBudget.from_packs(PACKS, AS_OF),
        **more,
    )
