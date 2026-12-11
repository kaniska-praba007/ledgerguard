"""Is it stock, or for the shop itself? (S2 PR 6)

A bill for tiles does not say whether they are for sale or for the shop floor, and the answer
decides what the accountant has to look at. The Matcher asks once, on a bill that already has an
open CA question. "Shop floor" keeps the bill held for the CA's decision and offers a rule: that
supplier's later tile bills go to the CA straight away (L1, with Undo). The rule only routes. It
never says whether credit is allowed; a named person does.
"""

from datetime import date
from typing import Any

from sqlmodel import Session, select

from app.agents.month_steps import Ctx, bill_id, possessive
from app.audit.chain import append_event, doc_chain_id
from app.db.enums import ActorType, AuditEventType, LearnedRuleStatus, Role
from app.db.models import CaFlag, Extraction
from app.passports import learning
from app.passports.bills import InvoiceBill
from app.passports.decisions import ca_decision, withdrawn_flags
from app.rules.base import money_of
from app.rules.packs import PackRegistry
from app.runtime.port import DraftFacts

PACK = "ops.ca_routing"
EFFECT = "route_to_ca"
OPTIONS = ("for_sale", "shop_floor")


def settings(packs: PackRegistry) -> dict[str, Any]:
    today = packs.settings_date()
    return packs.resolve(PACK, today, evaluated_on=today).value


def hsn_codes(extraction: Extraction) -> set[str]:
    lines = (extraction.fields.get("line_items") or {}).get("value") or []
    return {str((line.get("hsn_code") or {}).get("value") or "") for line in lines}


def _supplier_name(bill: InvoiceBill) -> str:
    return str((bill.extraction.fields.get("supplier_name") or {}).get("value") or bill.entry.gstin)


def _flags(session: Session, client_id: int, as_of: date) -> list[CaFlag]:
    gone = withdrawn_flags(session, client_id, as_of)
    stmt = select(CaFlag).where(CaFlag.client_id == client_id, CaFlag.raised_on <= as_of)
    return [f for f in session.exec(stmt.order_by(CaFlag.id)) if f.id not in gone]


def ask_use(ctx: Ctx) -> None:
    """One question about each tile bill that has an unanswered CA question."""
    wanted = set(settings(ctx.packs)["ask_use_hsn"])
    for flag in _flags(ctx.session, ctx.client.id, ctx.day):
        bill = ctx.bills.get(flag.document_id)
        if (
            flag.period != ctx.period
            or bill is None
            or not wanted & hsn_codes(bill.extraction)
            or ca_decision(ctx.session, flag, ctx.day) is not None
        ):
            continue
        number, name = bill.entry.number, _supplier_name(bill)
        why = f"Floor tiles on bill {number} from {name}: are they for sale, or for the shop floor?"
        outcome = ctx.note(
            "matcher",
            "ASK_OWNER",
            why,
            reason="The bill does not say what the tiles are for.",
            about=f"bill:{bill_id(bill)}",
            facts=DraftFacts(bill_numbers=(number,), names=(name,)),
        )
        ctx.propose(
            outcome,
            "confirm_reading",
            why,
            approvers=["owner", "bookkeeper"],
            question={"bill_id": bill_id(bill), "field": "use", "options": list(OPTIONS)},
            params={"bill_id": bill_id(bill)},
        )


def raise_flag(
    session: Session, client_id: int, bill: InvoiceBill, day: date, ref: str, packs: PackRegistry
) -> CaFlag:
    """Put the bill on the accountant's list. It is held until they answer."""
    template = settings(packs)["question_for_ca"]
    number, name = bill.entry.number, _supplier_name(bill)
    tax = sum(
        (money_of(bill.extraction.fields.get(f"{h}_amount")) or 0) for h in ("cgst", "sgst", "igst")
    )
    flag = CaFlag(
        client_id=client_id,
        external_ref=ref,
        period=bill.entry.day.strftime("%Y-%m"),
        document_id=bill.entry.id,
        title=f"{template['title']} ({number})",
        detail=f"Bill {number} from {name}: tiles said to be for the shop floor.",
        amount=tax,
        rule_ref=template["rule_ref"],
        options=template["options"],
        source="The owner's answer about what the tiles are for",
        raised_on=day,
    )
    session.add(flag)
    session.flush()
    return flag


def offer_rule(ctx: Ctx, bill: InvoiceBill, proposed_from: str) -> None:
    """After "shop floor": shall this supplier's tile bills go to the CA from now on?"""
    gstin = bill.entry.gstin.upper()
    accountant = ctx.person(Role.ACCOUNTANT)
    ca = accountant.name if accountant else "your accountant"
    title = settings(ctx.packs)["rule_title"].format(ca=ca)
    name = _supplier_name(bill)
    pattern = {"supplier_gstin": gstin, "hsn": sorted(settings(ctx.packs)["ask_use_hsn"])}
    supplier = next((s for s in ctx.suppliers() if s.gstin.upper() == gstin), None)
    learning.offer(
        ctx,
        key=f"route-ca:{gstin}",
        title=title,
        scope=f"supplier:{(supplier.slug if supplier else None) or gstin}",
        effect=EFFECT,
        pattern=pattern,
        why=f"{title}: shall I do that for tile bills from {name} from now on?",
        facts=DraftFacts(names=(name, ca)),
        proposed_from=proposed_from,
    )


def apply_rules(ctx: Ctx) -> int:
    """Send later tile bills to the CA by the rules this business accepted (L1)."""
    rules = [
        r
        for r in learning.current(ctx.session, ctx.client.id, ctx.day)
        if r.effect == EFFECT and r.status == LearnedRuleStatus.ACTIVE
    ]
    if not rules:
        return 0
    stmt = select(CaFlag).where(CaFlag.client_id == ctx.client.id)
    flagged = {f.document_id for f in ctx.session.exec(stmt)}  # withdrawn ones too
    accountant = ctx.person(Role.ACCOUNTANT)
    ca = accountant.name if accountant else "your accountant"
    count = 0
    for rule in rules:
        for document_id, bill in sorted(ctx.bills.items()):
            if (
                bill.entry.gstin.upper() != rule.pattern["supplier_gstin"]
                or document_id in flagged
                or bill.entry.day.strftime("%Y-%m") != ctx.period
                or not set(rule.pattern["hsn"]) & hsn_codes(bill.extraction)
            ):
                continue
            number = bill.entry.number
            summary = (
                f"Put bill {number} on {possessive(ca)} list; it is held for the CA's decision."
            )
            outcome = ctx.note(
                "matcher",
                "ROUTE_TO_ACCOUNTANT",
                summary,
                reason="A rule this business accepted sends these bills to the accountant.",
                about=f"bill:{bill_id(bill)}",
                facts=DraftFacts(bill_numbers=(number,), names=(ca,)),
                versions={learning.card_key(rule): rule.version},
            )
            if outcome.card is None or outcome.status != "done":
                continue
            flag = raise_flag(
                ctx.session,
                ctx.client.id,
                bill,
                ctx.day,
                f"route-{bill_id(bill)}",
                ctx.packs,
            )
            flagged.add(document_id)
            feed_key = f"routed-{document_id}"
            append_event(
                ctx.session,
                chain_id=doc_chain_id(document_id),
                client_id=ctx.client.id,
                event_type=AuditEventType.CA_ROUTED,
                actor_type=ActorType.AGENT,
                actor_id="agent:matcher",
                payload={
                    "document_id": document_id,
                    "flag_id": flag.id,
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
                rule_id=learning.rule_id(rule),
            )
            count += 1
    return count
