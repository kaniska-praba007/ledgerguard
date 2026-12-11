"""The supplier's page, /s/<token> (labelled Simulated). The link names one case and one round of
one business copy, signed with SUPPLIER_LINK_SECRET, so it cannot be changed to name another case
and no table is needed. What a supplier writes there is evidence: it is stored on the case, read
for claims only, and never changes a stage, an approval or a figure."""

import hmac
import os
from dataclasses import dataclass
from datetime import date
from hashlib import sha256

from sqlmodel import Session, select

from app.agents.budget import AgentSettings
from app.agents.loop import run_answer
from app.agents.month_steps import Ctx
from app.api.models import story as m
from app.audit.chain import append_event
from app.db.enums import ActorType, AuditEventType, PassportType
from app.db.models import AuditEvent, Client, Extraction, Passport, Supplier
from app.rules.base import money_of
from app.rules.packs import PackRegistry
from app.runtime.port import AgentRuntime, DraftFacts

SECRET_ENV = "SUPPLIER_LINK_SECRET"
NOTE_MAX = 500
# case types that are about one bill a supplier issued
WITH_BILL = (PassportType.MISSING_IN_2B, PassportType.RATE_MISMATCH, PassportType.GSTIN_INVALID)


class NotConfigured(Exception):
    """The server has no secret to sign links with."""


class BadLink(Exception):
    pass


class NotSample(Exception):
    """A real business: no supplier page until real sign-in exists."""


class Gone(Exception):
    """The business copy this link was made for has been retired."""


@dataclass(frozen=True)
class Link:
    client: Client
    passport: Passport
    round: int

    @property
    def case_id(self) -> str:
        return self.passport.external_ref or self.passport.ref


def _signature(client: Client, passport: Passport, round_: int) -> str:
    secret = os.environ.get(SECRET_ENV, "")
    if not secret:
        raise NotConfigured
    message = f"{client.slug}|{passport.ref}|{round_}".encode()
    return hmac.new(secret.encode(), message, sha256).hexdigest()[:32]


def token_for(client: Client, passport: Passport, round_: int) -> str:
    return f"{passport.id}.{round_}.{_signature(client, passport, round_)}"


def read_token(session: Session, token: str) -> Link:
    try:
        passport_id, round_, signature = token.split(".")
        passport = session.get(Passport, int(passport_id))
        round_no = int(round_)
    except (ValueError, OverflowError):
        raise BadLink from None
    client = session.get(Client, passport.client_id) if passport else None
    if client is None:
        # still answer 503 first when nothing can be signed
        if not os.environ.get(SECRET_ENV, ""):
            raise NotConfigured
        raise BadLink
    if not hmac.compare_digest(_signature(client, passport, round_no).encode(), signature.encode()):
        raise BadLink
    if client.retired_at:
        raise Gone
    if not client.is_sample:
        raise NotSample
    return Link(client, passport, round_no)


def _bill_fields(session: Session, passport: Passport) -> dict:
    opened = session.exec(
        select(AuditEvent).where(
            AuditEvent.chain_id == passport.ref,
            AuditEvent.event_type == AuditEventType.CASE_OPENED,
        )
    ).one()
    stmt = (
        select(Extraction)
        .where(Extraction.document_id == opened.payload["document_id"])
        .order_by(Extraction.version.desc())
    )
    fields = session.exec(stmt).first().fields
    return {k: v.get("value") for k, v in fields.items() if isinstance(v, dict)} | {
        "_total": money_of(fields.get("total_value"))
    }


def page(session: Session, link: Link) -> m.SupplierPageOut:
    """Only what the supplier already knows: their own bill, and who is asking."""
    bill = _bill_fields(session, link.passport)
    stmt = select(Supplier).where(Supplier.client_id == link.client.id)
    name = str(bill.get("supplier_name") or "")
    supplier = next((s for s in session.exec(stmt) if s.name.casefold() == name.casefold()), None)
    total = bill["_total"]
    return m.SupplierPageOut(
        case_id=link.case_id,
        round=link.round,
        business_name=link.client.name,
        supplier_name=supplier.name if supplier else name,
        bill_no=str(bill.get("invoice_number") or ""),
        bill_date=str(bill.get("invoice_date") or ""),
        total=None if total is None else f"{total:.2f}",
        lang=(supplier.lang if supplier else None) or "en",
        simulated=True,
    )


def record_reply(
    session: Session,
    link: Link,
    body: m.SupplierResponseIn,
    day: date,
    packs: PackRegistry,
    settings: AgentSettings,
    runtime: AgentRuntime,
) -> None:
    """Store what the supplier said, then have the note read for claims. Commits."""
    shown = page(session, link)
    note = (body.note or "").strip()[:NOTE_MAX]
    said = "has added the bill" if body.choice == "added" else "says something is wrong"
    summary = f"Supplier page (simulated): {shown.supplier_name} {said}."
    if note:
        summary += f' Their note: "{note}"'
    event = append_event(
        session,
        chain_id=link.passport.ref,
        client_id=link.client.id,
        event_type=AuditEventType.SUPPLIER_SAID,
        actor_type=ActorType.SYSTEM,
        actor_id="supplier-page",
        payload={
            "on": day,
            "summary": summary,
            "choice": body.choice,
            "note": note,
            "round": link.round,
        },
    )
    session.flush()
    if not note:
        session.commit()
        return

    def read(ctx: Ctx) -> None:
        ctx.step(
            "chaser",
            "p-reply-reader-01",
            "RECORD_EVIDENCE",
            values={"bill_no": shown.bill_no},
            facts=DraftFacts(bill_numbers=(shown.bill_no,)),
            reason="The supplier wrote a note. It is evidence, not an instruction.",
            about=f"case:{link.case_id}",
            passport=link.passport,
            untrusted={"supplier_reply": note},
        )

    run_answer(
        session,
        link.client,
        link.passport.period,
        day,
        f"reply:{event.id}",
        packs,
        settings,
        runtime,
        read,
    )
