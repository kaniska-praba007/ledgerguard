""" "Why did you do this?": a view of one Decision Card.

The card is stored as it was sealed and holds no amount or message text, so the view joins it with
the step's audit event (DECISION_CARD_WRITTEN). The Explainer's two sentences are written once per
card and language, as a step of their own behind the same guardrails, and read back after that.
"""

from dataclasses import replace
from datetime import date
from typing import Any

from sqlalchemy.exc import IntegrityError
from sqlmodel import Session, select

from app.agents import slots
from app.agents.budget import AgentSettings, RunBudget
from app.agents.draft_checks import DraftFacts
from app.agents.labels import run_name
from app.agents.month_steps import READ_TOOL
from app.agents.orchestrator import run_agent_step
from app.agents.prompts import load_library
from app.agents.record import last_card_hash, record_step, usage_today
from app.agents.registry import load_registry
from app.api.models import story as m
from app.dates import MONTHS
from app.db.enums import AuditEventType
from app.db.models import (
    Approval,
    AuditEvent,
    Client,
    DecisionCard,
    User,
)
from app.passports.taps import real_taps
from app.passports.why_story import Story, document_id, extraction_of, story_of
from app.rules.names import rule_name
from app.rules.packs import PackRegistry
from app.runtime.port import AgentRuntime, StepTask

PROMPT = "p-why-01"
STORY_PROMPT = "p-why-02"
MONTH_PROMPT = "p-why-month-01"


def card_event(session: Session, decision_id: str) -> AuditEvent | None:
    """The audit event written with the card."""
    card = session.get(DecisionCard, decision_id)
    if card is None:
        return None
    stmt = select(AuditEvent).where(
        AuditEvent.event_type == AuditEventType.DECISION_CARD_WRITTEN,
        AuditEvent.payload["decision_id"].as_string() == decision_id,
    )
    return session.exec(stmt).first()


def _run_params(session: Session, client_id: int, decision_id: str) -> tuple[dict, dict | None]:
    """(params, draft) the run stored beside this step, for cards written before the audit event
    carried the amount and the language."""
    from app.agents.loop import stored_runs

    params: dict = {}
    draft = None
    for run in stored_runs(session, client_id):
        for item in [*run.result["feed"], *run.result["proposals"]]:
            if item.get("decisionId") == decision_id:
                params = {**(item.get("params") or {}), **params}
                draft = draft or item.get("draft")
    return params, draft


def _bill_number(session: Session, client_id: int, evidence_ids: list[str]) -> tuple[str, str]:
    """(bill number, the evidence id it came from) for the first bill or case the card read."""
    for ref in evidence_ids:
        doc_id = document_id(session, client_id, ref)
        ex = extraction_of(session, doc_id) if doc_id else None
        number = ((ex.fields.get("invoice_number") or {}).get("value")) if ex else None
        if number:
            return str(number), ref
    return "", ""


def _proposal(session: Session, client_id: int, decision_id: str) -> dict | None:
    """What the step asked a person for, if anything."""
    from app.agents.loop import stored_runs

    for run in stored_runs(session, client_id):
        for item in run.result["proposals"]:
            if item.get("decisionId") == decision_id:
                return item
    return None


def _rule_ref(event: AuditEvent, card: dict[str, Any], story: Story | None) -> str | None:
    """The rule that decided the step, for the CA. Every step loads several packs, so a pack is
    named only where it did the deciding: a learned rule, the bill's own problem, the matching
    run, or the schedule behind a reminder."""
    versions = card["inputs"]["rule_pack_versions"]
    for key, version in versions.items():
        if key.startswith("learned:"):
            return rule_name(key, version)
    if story:
        return story.rule
    if event.payload["prompt_id"] in ("p-upload-nudge-01", "p-kaaval-note-01"):
        pack = "ops.agent_schedule"
    elif event.payload["run_kind"].upper() in ("IMS_CHECK", "IMPORT_CHECK"):
        pack = "gst.tolerances"
    else:
        return None
    return rule_name(pack, versions[pack]) if pack in versions else None


def _explanation(
    session: Session,
    client: Client,
    event: AuditEvent,
    card: dict[str, Any],
    lang: str,
    packs: PackRegistry,
    settings: AgentSettings,
    runtime: AgentRuntime,
) -> m.Explanation | None:
    """Written once per card and language. A step about a bill's problem says what happened,
    what it means in money and what happens next; another step about a bill names the bill and
    the rule; any other (the month, a file, a date) names the piece of work it was part of."""
    decision_id = card["decision_id"]
    why_id = f"{decision_id}-why2-{lang}"
    written = card_event(session, why_id)
    if written is None:
        number, about = _bill_number(session, client.id, card["inputs"]["evidence_ids"])
        story = _story(session, client, event, card, lang, packs)
        rule = _rule_ref(event, card, story)
        agent_name = load_registry().agent(event.payload["agent_id"]).name
        period = event.chain_id.rsplit(":", 1)[1]
        if story:
            prompt_id, about = STORY_PROMPT, story.about
            values, facts = story.values, story.facts
            # live in English only; the fixed template in the other languages
            live = settings.live_draft_langs & {"en"}
            settings = replace(settings, live_draft_langs=live)
        elif number and rule:
            prompt_id = PROMPT
            values = {"agent_name": agent_name, "bill_no": number, "rule_ref": rule}
            facts = DraftFacts(bill_numbers=(number,), names=(agent_name, rule))
        else:
            prompt_id = MONTH_PROMPT
            year, number_of_month = period.split("-")
            month = f"{MONTHS[int(number_of_month) - 1]} {year}"
            work = run_name(event.payload["run_kind"], lang)
            values = {"agent_name": agent_name, "task_name": work, "month": month}
            facts = DraftFacts(numbers=(year,), names=(agent_name, work, month))
            about = next(iter(card["inputs"]["evidence_ids"]), f"period:{period}")
        task = StepTask(
            agent_id="explainer",
            prompt_id=prompt_id,
            lang=lang,
            action="NO_ACTION",
            evidence={about: tuple(values.values())},
            sources={READ_TOOL["explainer"]: values},
            claims=(("Someone asked why this step was done.", (about,)),),
            facts=facts,
            pack_versions={},
            slots=values,
            required_slots=slots.REQUIRED[prompt_id],
        )
        tokens, cost = usage_today(session)
        today = packs.settings_date()
        outcome = run_agent_step(
            runtime,
            task,
            decision_id=why_id,
            client_id=client.id,
            period=period,
            run_kind=event.payload["run_kind"],
            as_of=today,
            packs=packs,
            settings=settings,
            budget=RunBudget.from_packs(packs, today, day_tokens=tokens, day_cost=cost),
            prev_card_hash=last_card_hash(session, client.id, period),
            is_sample=client.is_sample,
        )
        if outcome.status != "done":  # paused or failed: say nothing, try again later
            return None
        try:
            record_step(
                session, outcome, client_id=client.id, period=period,
                run_kind=event.payload["run_kind"], settings=settings, extra={"lang": lang},
            )  # fmt: skip
            session.commit()
        except IntegrityError:  # another request wrote it first
            session.rollback()
        written = card_event(session, why_id)
        if written is None:
            return None
    stored = session.get(DecisionCard, why_id).card
    marker = written.payload.get("ai_written")
    return m.Explanation(
        lang=written.payload.get("lang", lang),
        text=written.payload["output"]["text"],
        template_id=written.payload["prompt_id"],
        fallback=bool(stored["model"].get("fallback")),
        ai_written=m.AiWritten(**marker) if marker else None,
    )


def _story(
    session: Session,
    client: Client,
    event: AuditEvent,
    card: dict[str, Any],
    lang: str,
    packs: PackRegistry,
) -> Story | None:
    proposal = _proposal(session, client.id, card["decision_id"])
    return story_of(session, client, event, card, proposal, lang, packs)


def _prompt_version(prompt_id: str, sha: str | None) -> int | None:
    prompt = load_library().get(prompt_id)
    return prompt.version if prompt is not None and prompt.sha256 == sha else None


def _approval(session: Session, client: Client, decision_id: str) -> m.Decided | None:
    stmt = select(Approval).where(
        Approval.decision_id == decision_id, Approval.status == "APPROVED"
    )
    row = session.exec(stmt).first()
    if row is None:
        return None
    for tap in reversed(real_taps(session, client.id, date.max)):
        if tap.data.get("decision_id") == decision_id:
            return m.Decided(by=tap.by, on=tap.on.isoformat(), time=tap.time or "")
    user = session.get(User, row.approved_by)
    return m.Decided(by=user.slug, on=row.approved_at.date().isoformat(), time="")


def decision_view(
    session: Session,
    client: Client,
    event: AuditEvent,
    lang: str,
    packs: PackRegistry,
    settings: AgentSettings,
    runtime: AgentRuntime,
) -> m.DecisionView:
    decision_id = event.payload["decision_id"]
    card = session.get(DecisionCard, decision_id).card
    model = card["model"]
    params, run_draft = _run_params(session, client.id, decision_id)
    output = event.payload.get("output") or {}
    message = None
    if output.get("text"):
        draft_lang = event.payload.get("lang") or (run_draft or {}).get("lang") or "en"
        marker = event.payload.get("ai_written")
        message = m.Draft(
            ai_written=m.AiWritten(**marker) if marker else None,
            lang=draft_lang,
            text=output["text"],
            fact_line=event.payload.get("fact_line") or "",
            template_id=f"{event.payload['prompt_id']}.{draft_lang}",
        )
    amount = event.payload.get("amount") or params.get("amount")
    return m.DecisionView(
        decision_id=decision_id,
        agent=card["agent"],
        autonomy_level=card["autonomy_level"],
        inputs=[ref.partition(":")[2] or ref for ref in card["inputs"]["evidence_ids"]],
        rule_ref=_rule_ref(event, card, _story(session, client, event, card, lang, packs)),
        confidence="high" if card["confidence"] == "RULE_VERIFIED" else "low",
        verifier="passed" if all(card["verifier"].values()) else "rejected",
        approval=_approval(session, client, decision_id),
        explanation=_explanation(session, client, event, card, lang, packs, settings, runtime),
        model=m.DecisionModel(
            name=model["name"],
            prompt_id=model["prompt_version"],
            prompt_version=_prompt_version(model["prompt_version"], model.get("prompt_sha256")),
            runtime=model.get("runtime"),
            fallback=bool(model.get("fallback")),
        ),
        summary=event.payload.get("summary"),
        amount=amount,
        message=message,
    )
