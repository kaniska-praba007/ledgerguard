"""One GSTIN check, in this order: format, which providers may be asked at all, the cache,
consent, then each provider in turn under the daily cap until one answers. Anything that stops
short answers offline, with why.

A live lookup goes out only for the business's own GSTIN (any one while it has none yet, at
onboarding) or a supplier GSTIN on a bill it uploaded (checked in app/api/gstin_routes.py), and
only after the person agrees to a line naming the services.

Every check is an audit event saying which service answered (`sandbox`, `gstinapi.in`, or
`offline` when none did) and which were sent the GSTIN. The event never holds the GSTIN or what
came back.

The result is for a person to read. It changes no rule result, figure or case.
"""

import logging
import threading
from collections.abc import Sequence
from dataclasses import dataclass, field
from datetime import UTC, datetime, timedelta

from fastapi import HTTPException
from sqlmodel import Session, func, select

from app.api.models.gstin import ConsentNotice, GstinCheckIn, GstinCheckOut
from app.api.routes import IST
from app.audit.chain import append_event, chain_rows
from app.db.enums import ActorType, AuditEventType
from app.db.models import Client, GstinLookup, User, utcnow
from app.gstin_verify.offline import OfflineCheck, check_offline
from app.gstin_verify.port import GstinProvider, NotInTestData, ProviderUnavailable
from app.gstin_verify.settings import GstinSettings
from app.gstin_verify.synthetic import synthetic_gstins
from app.reference import address_matches_gstin
from app.rules.packs import PackRegistry

log = logging.getLogger(__name__)

PACK = "ops.gstin_verification"
ANSWERED = ("found", "not_found")
OFFLINE = "offline"
_cap_lock = threading.Lock()  # one process (see Dockerfile), so this makes the cap exact
_audit_lock = threading.Lock()  # so two checks do not take the same place in the chain


@dataclass
class _Trace:
    """What happened, for the audit event."""

    sent_to: list[str] = field(default_factory=list)
    answered_by: str = OFFLINE
    lookup_id: int | None = None


def check_gstin_for(
    session: Session,
    client: Client,
    person: User,
    body: GstinCheckIn,
    packs: PackRegistry,
    settings: GstinSettings,
    providers: Sequence[GstinProvider],
) -> GstinCheckOut:
    trace = _Trace()
    out = _check(session, client, person, body, packs, settings, providers, trace)
    _record(session, client, person, body, out, trace)
    if body.pincode and out.state_code:  # our own lookup, whatever the provider said
        out.address_matches = address_matches_gstin(body.pincode, out.state_code, packs)
    return out


def _check(
    session: Session,
    client: Client,
    person: User,
    body: GstinCheckIn,
    packs: PackRegistry,
    settings: GstinSettings,
    providers: Sequence[GstinProvider],
    trace: _Trace,
) -> GstinCheckOut:
    now = utcnow()
    offline = check_offline(body.gstin, packs, now.date())

    def stop(reason: str, notice: ConsentNotice | None = None) -> GstinCheckOut:
        return _out(body.gstin, offline, "offline", "not_checked", now, reason, notice=notice)

    if not offline.format_ok:
        return stop("bad_format")
    if not providers:
        return stop("offline_only")
    # Sample data goes only to a test service, a real GSTIN only to a live one.
    sample = client.is_sample or body.gstin in synthetic_gstins()
    source = "test" if client.is_sample else "live"
    usable = [p for p in providers if p.source == source and not (source == "live" and sample)]
    if not usable:
        live = any(p.source == "live" for p in providers)
        return stop("sample_data" if sample and live else "offline_only")

    own = (client.gstin or "").strip().upper()
    if source == "live" and body.subject == "own_business" and own and body.gstin != own:
        raise HTTPException(status_code=422, detail="that is not this business's GSTIN")

    # Our own wording, not law: the newest released version applies at once.
    setting = packs.versions(PACK)[-1].value
    if cached := _cached(session, client, body.gstin, source, now, setting):
        trace.lookup_id, trace.answered_by = cached.id, _answered_by(session, client, cached.id)
        return _from_row(cached, offline, cached=True)

    notice = _consent_notice(setting, usable)
    if source == "live" and body.consent_id != notice.id:
        return stop("consent_needed", notice)

    reason = "provider_unavailable"
    for provider in usable:
        row = GstinLookup(
            client_id=client.id,
            gstin=body.gstin,
            source=source,
            subject=body.subject,
            outcome="failed",  # until an answer arrives; a failed call still counts to the cap
            requested_by=person.id,
            consent_id=notice.id if source == "live" else None,
            checked_at=now,
        )
        with _cap_lock:
            if source == "live" and _live_calls_today(session, now) >= settings.live_daily_cap:
                return stop("daily_limit_reached")
            session.add(row)
            session.commit()  # counted before the call, so a crash cannot make it free
        trace.sent_to.append(provider.service)
        try:
            found = provider.lookup(body.gstin)
        except NotInTestData:
            reason = "not_in_test_data"
            continue
        except ProviderUnavailable as exc:
            log.warning("GSTIN lookup failed: %s", exc)
            reason = "provider_unavailable"
            continue
        row.outcome = "found" if found else "not_found"
        if found:
            row.legal_name = found.legal_name
            row.trade_name = found.trade_name
            row.registration_status = found.registration_status
            row.state_name = found.state_name
        session.add(row)
        session.commit()
        trace.answered_by, trace.lookup_id = provider.service, row.id
        return _from_row(row, offline, cached=False)
    return stop(reason)


def _consent_notice(setting: dict, usable: Sequence[GstinProvider]) -> ConsentNotice:
    """The line to agree to, naming who would be asked. Its id names them too, so a person is
    asked again if the services change."""
    notice = setting["consent_notice"]
    names = setting["fallback_joiner"].join(setting["service_names"][p.service] for p in usable)
    return ConsentNotice(
        id=f"{notice['id']}:{'+'.join(p.service for p in usable)}",
        text=notice["text"].format(services=names),
    )


def _audit_chain(client: Client) -> str:
    return f"gstin:{client.id}"


def _record(
    session: Session,
    client: Client,
    person: User,
    body: GstinCheckIn,
    out: GstinCheckOut,
    trace: _Trace,
) -> None:
    with _audit_lock:
        append_event(
            session,
            chain_id=_audit_chain(client),
            client_id=client.id,
            event_type=AuditEventType.GSTIN_CHECKED,
            actor_type=ActorType.USER,
            actor_id=str(person.id),
            payload={
                "service": trace.answered_by,
                "sent_to": trace.sent_to,
                "source": out.source,
                "outcome": out.outcome,
                "reason": out.reason,
                "cached": out.cached,
                "subject": body.subject,
                "lookup_id": trace.lookup_id,
            },
        )
        session.commit()


def _answered_by(session: Session, client: Client, lookup_id: int) -> str:
    """Which service gave a cached answer, from the event written when it did."""
    for event in reversed(chain_rows(session, _audit_chain(client))):
        if event.payload.get("lookup_id") == lookup_id:
            return event.payload["service"]
    return "unknown"  # looked up before these events were written


def _cached(
    session: Session, client: Client, gstin: str, source: str, now: datetime, setting: dict
) -> GstinLookup | None:
    """The latest answer for this business, GSTIN and source, if it is recent enough."""
    since = now - timedelta(days=int(setting["cache_max_age_days"]))
    stmt = (
        select(GstinLookup)
        .where(
            GstinLookup.client_id == client.id,
            GstinLookup.gstin == gstin,
            GstinLookup.source == source,
            GstinLookup.outcome.in_(ANSWERED),
            GstinLookup.checked_at >= since,
        )
        .order_by(GstinLookup.checked_at.desc(), GstinLookup.id.desc())
    )
    return session.exec(stmt).first()


def _live_calls_today(session: Session, now: datetime) -> int:
    """Across all businesses, since 00:00 UTC."""
    start = now.replace(hour=0, minute=0, second=0, microsecond=0)
    stmt = select(func.count()).select_from(GstinLookup)
    return session.exec(
        stmt.where(GstinLookup.source == "live", GstinLookup.checked_at >= start)
    ).one()


def _from_row(row: GstinLookup, offline: OfflineCheck, *, cached: bool) -> GstinCheckOut:
    checked = row.checked_at
    if checked.tzinfo is None:  # SQLite drops the zone
        checked = checked.replace(tzinfo=UTC)
    return _out(
        row.gstin, offline, row.source, row.outcome, checked, None, cached=cached,
        legal_name=row.legal_name, trade_name=row.trade_name,
        registration_status=row.registration_status, state_name=row.state_name,
    )  # fmt: skip


def _out(
    gstin: str,
    offline: OfflineCheck,
    source: str,
    outcome: str,
    checked: datetime,
    reason: str | None,
    *,
    cached: bool = False,
    notice: ConsentNotice | None = None,
    legal_name: str | None = None,
    trade_name: str | None = None,
    registration_status: str | None = None,
    state_name: str | None = None,
) -> GstinCheckOut:
    return GstinCheckOut(
        gstin=gstin,
        source=source,
        outcome=outcome,
        checked_on=checked.astimezone(IST).date().isoformat(),
        cached=cached,
        format_ok=offline.format_ok,
        check_digit_ok=offline.check_digit_ok,
        state_code=offline.state_code,
        state_name=state_name or offline.state_name,
        legal_name=legal_name,
        trade_name=trade_name,
        registration_status=registration_status,
        reason=reason,
        consent_notice=notice,
    )
