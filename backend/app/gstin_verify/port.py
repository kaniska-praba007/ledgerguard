"""The GSTIN lookup port. A provider asks someone about a GSTIN; the offline check
(offline.py) asks nobody. Which provider runs is set by the environment."""

from dataclasses import dataclass
from typing import Any, Literal, Protocol


@dataclass(frozen=True)
class Taxpayer:
    """Everything kept from a lookup. No addresses, no people's names beyond these."""

    legal_name: str | None
    trade_name: str | None
    registration_status: str | None
    state_name: str | None


class ProviderUnavailable(Exception):
    """No usable answer. The message never holds the GSTIN, the key or the response."""


class NotInTestData(ProviderUnavailable):
    """A test service that knows only its own examples was asked about something else."""


class GstinProvider(Protocol):
    source: Literal["live", "test"]
    service: str  # who is asked, for the audit event and the consent line

    def lookup(self, gstin: str) -> Taxpayer | None:
        """None: the registry has no such GSTIN. Raises ProviderUnavailable otherwise."""
        ...


def _text(value: Any) -> str | None:
    return value.strip()[:200] or None if isinstance(value, str) else None


def taxpayer_from_gstn(record: Any, gstin: str) -> Taxpayer:
    """The GST system's own field names (`lgnm`, `tradeNam`, `sts`, `pradr.addr.stcd`)."""
    address = record.get("pradr") if isinstance(record, dict) else None
    address = address.get("addr") if isinstance(address, dict) else None
    state = address.get("stcd") if isinstance(address, dict) else None
    return taxpayer(record, gstin, legal="lgnm", trade="tradeNam", status="sts", state=state)


def taxpayer(
    record: Any, gstin: str, *, legal: str, trade: str, status: str, state: Any
) -> Taxpayer:
    """What we keep, from a provider's record. Refuses an answer about another GSTIN."""
    if not isinstance(record, dict) or record.get("gstin") != gstin:
        raise ProviderUnavailable("the answer is not about the GSTIN asked for")
    found = Taxpayer(
        legal_name=_text(record.get(legal)),
        trade_name=_text(record.get(trade)),
        registration_status=_text(record.get(status)),
        state_name=_text(state),
    )
    if found.legal_name is None and found.registration_status is None:
        raise ProviderUnavailable("the answer has neither a legal name nor a status")
    return found
