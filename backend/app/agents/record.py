"""Store the outcome of an agent step: the card, its audit events, the model calls and, for an
L2 step, the pending approval. The caller commits, so it is all one transaction.

It never changes a case: what an L1 step changes is applied by the caller (the monthly loop),
and an L2 step changes nothing until a person approves it.
"""

from datetime import UTC, datetime, time
from decimal import Decimal

from sqlmodel import Session, select

from app.agents.budget import AgentSettings
from app.agents.orchestrator import StepOutcome
from app.audit.chain import append_event
from app.db.enums import ActorType, ApprovalStatus, AuditEventType
from app.db.models import Approval, AuditEvent, DecisionCard, ModelCallRow


def period_chain_id(client_id: int, period: str) -> str:
    return f"period:{client_id}:{period}"


def last_card_hash(session: Session, client_id: int, period: str) -> str | None:
    stmt = (
        select(AuditEvent)
        .where(
            AuditEvent.chain_id == period_chain_id(client_id, period),
            AuditEvent.event_type == AuditEventType.DECISION_CARD_WRITTEN,
        )
        .order_by(AuditEvent.seq.desc())
    )
    last = session.exec(stmt).first()
    return last.payload["card_hash"] if last else None


def usage_today(session: Session, now: datetime | None = None) -> tuple[int, Decimal]:
    """Tokens and cost of all model calls since midnight UTC, across all businesses."""
    start = datetime.combine((now or datetime.now(UTC)).date(), time(), tzinfo=UTC)
    rows = session.exec(select(ModelCallRow).where(ModelCallRow.created_at >= start)).all()
    tokens = sum(r.tokens_in + r.tokens_out for r in rows)
    return tokens, sum((r.cost_usd or Decimal(0) for r in rows), Decimal(0))


def record_step(
    session: Session,
    outcome: StepOutcome,
    *,
    client_id: int,
    period: str,
    run_kind: str,
    settings: AgentSettings,
    extra: dict | None = None,
) -> Approval | None:
    """`extra` goes into the card's audit event: facts the card does not hold (the amount and
    the language), so "Why?" can show them."""
    chain, actor = period_chain_id(client_id, period), f"agent:{outcome.agent_id}"

    def event(kind: AuditEventType, payload: dict) -> None:
        append_event(
            session, chain_id=chain, client_id=client_id, event_type=kind,
            actor_type=ActorType.AGENT, actor_id=actor, payload=payload,
        )  # fmt: skip

    for call in outcome.calls:
        session.add(
            ModelCallRow(
                client_id=client_id,
                period=period,
                run_kind=run_kind,
                agent_id=outcome.agent_id,
                decision_id=outcome.decision_id,
                prompt_id=call.prompt_id,
                prompt_version=call.prompt_version,
                prompt_sha256=call.prompt_sha256,
                provider=call.provider,
                model=call.model,
                input_sha256=call.input_sha256,
                output_sha256=call.output_sha256,
                tokens_in=call.tokens_in,
                tokens_out=call.tokens_out,
                cost_usd=settings.cost(call.tokens_in, call.tokens_out),
                outcome=call.outcome,
            )
        )
    for r in outcome.rejections:
        event(
            AuditEventType.CARD_REJECTED,
            {
                "decision_id": outcome.decision_id,
                "attempt": r.attempt,
                "failed_check": r.failed_check,
                "problems": r.problems,
                "card_hash": r.card_hash,
            },
        )
    card = outcome.card
    if card is None:
        event(
            AuditEventType.AGENT_STEP_FAILED,
            {"decision_id": outcome.decision_id, "run_kind": run_kind, "summary": outcome.summary},
        )
        session.flush()
        return None
    session.add(
        DecisionCard(
            decision_id=card["decision_id"], passport_id=card["passport_id"],
            agent=card["agent"], card=card, verifier_ok=True,
        )
    )  # fmt: skip
    session.flush()  # the card row must exist before an approval points at it
    event(
        AuditEventType.DECISION_CARD_WRITTEN,
        {
            "decision_id": card["decision_id"],
            "card_hash": card["hash"],
            "prev_hash": card["prev_hash"],
            "agent": card["agent"],
            "agent_id": outcome.agent_id,
            "run_kind": run_kind,
            "proposed_action": card["proposed_action"]["type"],
            "autonomy_level": card["autonomy_level"],
            "confidence": card["confidence"],
            "verifier": card["verifier"],
            "prompt_id": outcome.prompt_id,
            "status": outcome.status,
            "fallback_reason": outcome.fallback_reason,
            "summary": outcome.summary,
            "output": outcome.output,
            "fact_line": outcome.fact_line,
            "ai_written": outcome.ai_written,
            **{k: v for k, v in (extra or {}).items() if v is not None},
        },
    )
    approval = None
    # A proposal with no case lives in the run's stored result until PR 5 (S2 plan, decision 4).
    if outcome.effect == "propose" and card["passport_id"] is not None:
        approval = Approval(
            passport_id=card["passport_id"],
            decision_id=card["decision_id"],
            action_type=card["proposed_action"]["type"],
            requested_by=actor,
            status=ApprovalStatus.PENDING.value,
        )
        session.add(approval)
    session.flush()
    return approval
