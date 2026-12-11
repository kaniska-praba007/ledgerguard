"""What the matcher learned from people (S2 PR 6), per business: how a supplier numbers bills
(here) and which bills go to the accountant (app/passports/ca_routing.py).

A rule is proposed after a person's answer, and does nothing until a person accepts it. An active
numbering rule confirms later matches at L1, each with its own Decision Card
naming the rule and version, and each can be undone. Rows are versions and are never edited.
"""

from datetime import date
from typing import Any

from sqlmodel import Session, select

from app.agents.month_steps import Ctx, ask_match, bill_id
from app.audit.chain import append_event, doc_chain_id
from app.db.enums import ActorType, AuditEventType, LearnedRuleStatus
from app.db.models import AuditEvent, LearnedRuleRow, ReturnRecord, Supplier
from app.rules import numbering
from app.rules.matching import Pair
from app.rules.packs import Pack, PackRegistry
from app.runtime.port import DraftFacts

PACK = "ops.learning"
EFFECT = "normalise_invoice_no"
SOURCE = "A match a person confirmed"


def settings(packs: PackRegistry, day: date) -> dict[str, Any]:
    return packs.resolve(PACK, day, evaluated_on=packs.settings_date()).value


def rule_id(row: LearnedRuleRow) -> str:
    return row.rule_key.replace(":", "-")


def card_key(row: LearnedRuleRow) -> str:
    """How a rule appears among a Decision Card's rule versions."""
    return f"learned:{row.rule_key}"


def current(session: Session, client_id: int, as_of: date = date.max) -> list[LearnedRuleRow]:
    """The version of each rule in force on that date, oldest rule first."""
    stmt = (
        select(LearnedRuleRow)
        .where(LearnedRuleRow.client_id == client_id, LearnedRuleRow.effective_on <= as_of)
        .order_by(LearnedRuleRow.rule_key, LearnedRuleRow.version)
    )
    latest = {row.rule_key: row for row in session.exec(stmt)}
    return sorted(latest.values(), key=lambda r: (r.proposed_on, r.id))


def find(session: Session, client_id: int, ref: str, as_of: date) -> LearnedRuleRow | None:
    return next((r for r in current(session, client_id, as_of) if rule_id(r) == ref), None)


def add_version(session: Session, previous: LearnedRuleRow, **changes: Any) -> LearnedRuleRow:
    stmt = select(LearnedRuleRow.version).where(
        LearnedRuleRow.client_id == previous.client_id,
        LearnedRuleRow.rule_key == previous.rule_key,
    )
    highest = max(session.exec(stmt))
    values = previous.model_dump(exclude={"id", "created_at"})
    row = LearnedRuleRow(**{**values, **changes, "version": highest + 1, "supersedes": highest})
    session.add(row)
    session.flush()
    return row


def worth_proposing(session: Session, client_id: int, key: str, pattern: dict[str, Any]) -> bool:
    """Not if the same pattern is already proposed, in use or was declined."""
    return not any(r.rule_key == key and r.pattern == pattern for r in current(session, client_id))


def _supplier(ctx: Ctx, gstin: str) -> Supplier | None:
    return next((s for s in ctx.suppliers() if s.gstin.upper() == gstin.upper()), None)


def _ask(ctx: Ctx, row_values: dict[str, Any], why: str, facts: DraftFacts) -> str | None:
    """One card asking a person about a rule. `facts` is every number the question may state.
    Returns its decision id."""
    key = f"learned:{row_values['rule_key']}"
    outcome = ctx.note(
        "matcher",
        "ASK_OWNER",
        why,
        reason="A person's answer suggests something worth remembering.",
        about=f"rule:{row_values['rule_key']}",
        facts=facts,
        versions={key: row_values["version"]},
    )
    ctx.propose(
        outcome,
        "remember_rule",
        why,
        approvers=["owner", "bookkeeper"],
        rule_id=row_values["rule_key"].replace(":", "-"),
    )
    return outcome.decision_id if outcome.card and outcome.status == "done" else None


def offer(
    ctx: Ctx,
    *,
    key: str,
    title: str,
    scope: str,
    effect: str,
    pattern: dict[str, Any],
    why: str,
    facts: DraftFacts,
    proposed_from: str,
) -> None:
    """Ask a person whether to remember something. The rule does nothing until they accept."""
    stmt = select(LearnedRuleRow.version).where(
        LearnedRuleRow.client_id == ctx.client.id, LearnedRuleRow.rule_key == key
    )
    earlier = max(ctx.session.exec(stmt), default=0)
    decision_id = _ask(ctx, {"rule_key": key, "version": earlier + 1}, why, facts)
    if decision_id is None:
        return
    ctx.session.add(
        LearnedRuleRow(
            client_id=ctx.client.id,
            rule_key=key,
            version=earlier + 1,
            supersedes=earlier or None,
            title=title,
            scope=scope,
            effect=effect,
            pattern=pattern,
            # neither kind of rule decides tax: one reads a number, the other only routes
            changes_tax_outcome=settings(ctx.packs, ctx.day)["changes_tax_outcome"][effect],
            status=LearnedRuleStatus.PROPOSED.value,
            effective_on=ctx.day,
            proposed_on=ctx.day,
            proposed_from=proposed_from,
            decision_id=decision_id,
        )
    )


def propose(
    ctx: Ctx,
    gstin: str,
    pattern: dict[str, Any],
    bill_number: str,
    record_number: str,
    proposed_from: str,
) -> None:
    """A numbering rule, from a match a person confirmed."""
    supplier = _supplier(ctx, gstin)
    name = supplier.name if supplier else "this supplier"
    offer(
        ctx,
        key=f"numbering:{gstin.upper()}",
        title=f"{name}: {numbering.describe(pattern)}",
        scope=f"supplier:{(supplier.slug if supplier else None) or gstin.upper()}",
        effect=EFFECT,
        pattern=pattern,
        why=(
            f"You said record {record_number} is bill {bill_number}. Shall I remember that for "
            f"this supplier, {numbering.describe(pattern)}?"
        ),
        facts=DraftFacts(bill_numbers=(bill_number, record_number)),
        proposed_from=proposed_from,
    )


def _usable(pair: Pair, rule: LearnedRuleRow, tolerances: Pack) -> bool:
    """The rule stands in for the number only: date window and amounts must still agree."""
    window = int(tolerances.value["match_date_window_days"])
    return (
        numbering.fits(rule.pattern, pair.bill.number, pair.record.number, tolerances)
        and abs((pair.bill.day - pair.record.day).days) <= window
        and pair.bill.amounts.get("taxable") is not None
        and pair.record.amounts.get("taxable") is not None
        and not pair.differences
    )


def apply(ctx: Ctx, pair: Pair) -> bool:
    """Confirm a candidate by an active rule (L1). False: ask a person as usual."""
    key = f"numbering:{pair.bill.gstin.upper()}"
    rule = next(
        (
            r
            for r in current(ctx.session, ctx.client.id, ctx.day)
            if r.rule_key == key and r.status == LearnedRuleStatus.ACTIVE
        ),
        None,
    )
    if rule is None or not _usable(pair, rule, ctx.tolerances):
        return False
    rivals = [
        p
        for p in ctx.reconciled.candidates
        if p is not pair
        and (p.bill.id == pair.bill.id or p.record.id == pair.record.id)
        and _usable(p, rule, ctx.tolerances)
    ]
    bill = ctx.bills.get(pair.bill.id)
    if rivals or bill is None:
        return False
    record = ctx.session.get(ReturnRecord, pair.record.id)
    feed_key = f"ruleapplied-{pair.bill.id}-{record.invoice_no_normalised}"
    if not ctx.new(feed_key):
        return False  # applied before and undone: a person decides from here
    summary = (
        f"Matched record {record.invoice_no} with bill {bill.entry.number}, using what you "
        f"told me about this supplier's numbering."
    )
    outcome = ctx.note(
        "matcher",
        "UPDATE_CASE_STAGE",
        summary,
        reason="A rule this business accepted fits, and the date and amounts agree.",
        about=f"bill:{bill_id(bill)}",
        facts=DraftFacts(bill_numbers=(record.invoice_no, bill.entry.number)),
        versions={card_key(rule): rule.version},
    )
    if outcome.card is None or outcome.status != "done":
        return False
    append_event(
        ctx.session,
        chain_id=doc_chain_id(pair.bill.id),
        client_id=ctx.client.id,
        event_type=AuditEventType.MATCH_ANSWERED,
        actor_type=ActorType.AGENT,
        actor_id="agent:matcher",
        payload={
            "document_id": pair.bill.id,
            "record_no": record.invoice_no,
            "record_id": record.id,
            "same": True,
            "on": ctx.day,
            "rule_key": rule.rule_key,
            "rule_version": rule.version,
            "feed_id": f"f-{ctx.client.id}-{feed_key}",
        },
    )
    ctx.feed(
        feed_key,
        outcome,
        "rule_applied",
        summary,
        evidence=[bill_id(bill)],
        params={"bill_id": bill_id(bill)},
        rule_id=rule_id(rule),
    )
    return True


def application(session: Session, client_id: int, feed_id: str) -> dict[str, Any] | None:
    """The match a `rule_applied` line made."""
    stmt = select(AuditEvent).where(
        AuditEvent.client_id == client_id,
        AuditEvent.event_type == AuditEventType.MATCH_ANSWERED,
    )
    return next(
        (e.payload for e in session.exec(stmt) if e.payload.get("feed_id") == feed_id), None
    )


def _undone(session: Session, client_id: int, rule_key: str, version: int) -> int:
    stmt = select(AuditEvent).where(
        AuditEvent.client_id == client_id,
        AuditEvent.event_type.in_(
            [AuditEventType.MATCH_ANSWERED.value, AuditEventType.CA_ROUTE_UNDONE.value]
        ),
    )
    return sum(
        1
        for e in session.exec(stmt)
        if e.payload.get("undid") == rule_key and e.payload.get("rule_version") == version
    )


def after_undo(ctx: Ctx, applied: dict[str, Any]) -> None:
    """A person undid what a rule did: ask about a match again, and after enough undos stop using
    the rule until someone says to carry on."""
    if "record_id" in applied:  # it was a match
        bill = ctx.bills.get(applied["document_id"])
        record = ctx.session.get(ReturnRecord, applied["record_id"])
        if bill is not None:
            ask_match(ctx, bill, record, f"again-{ctx.prefix}")
    rule = next(
        (
            r
            for r in current(ctx.session, ctx.client.id, ctx.day)
            if r.rule_key == applied["rule_key"] and r.version == applied["rule_version"]
        ),
        None,
    )
    if rule is None or rule.status != LearnedRuleStatus.ACTIVE:
        return
    count = _undone(ctx.session, ctx.client.id, rule.rule_key, rule.version)
    if count < int(settings(ctx.packs, ctx.day)["ask_again_after_undos"]):
        return
    why = (
        f"You have undone this rule {count} times, so I have stopped using it. "
        f"Shall I use it again?"
    )
    values = {"rule_key": rule.rule_key, "version": rule.version + 1}
    decision_id = _ask(ctx, values, why, DraftFacts(numbers=(str(count),)))
    if decision_id is None:
        return
    add_version(
        ctx.session,
        rule,
        status=LearnedRuleStatus.PROPOSED.value,
        effective_on=ctx.day,
        proposed_on=ctx.day,
        decision_id=decision_id,
        accepted_by=None,
        accepted_on=None,
        accepted_time=None,
    )
