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

    def lookup(self, gstin: str) -> Taxpayer | None:
        """None: the registry has no such GSTIN. Raises ProviderUnavailable otherwise."""
        ...


def _text(value: Any) -> str | None:
    return value.strip()[:200] or None if isinstance(value, str) else None


def taxpayer_from_gstn(record: Any, gstin: str) -> Taxpayer:
    """The GST system's own field names (`lgnm`, `tradeNam`, `sts`, `pradr.addr.stcd`)."""
    if not isinstance(record, dict) or record.get("gstin") != gstin:
        raise ProviderUnavailable("the answer is not about the GSTIN asked for")
    address = record.get("pradr")
    address = address.get("addr") if isinstance(address, dict) else None
    found = Taxpayer(
        legal_name=_text(record.get("lgnm")),
        trade_name=_text(record.get("tradeNam")),
        registration_status=_text(record.get("sts")),
        state_name=_text(address.get("stcd")) if isinstance(address, dict) else None,
    )
    if found.legal_name is None and found.registration_status is None:
        raise ProviderUnavailable("the answer has neither a legal name nor a status")
    return found
