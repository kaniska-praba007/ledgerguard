"""Shared shapes for the rule functions (PR-2): pure `(RuleContext) -> list[RuleOutcome]`.

Rules decide pass/fail; nothing here calls a model. Thresholds, tolerances, state codes and
required-field lists come from rule packs only. Money is `Decimal`.

Extraction fields look like `{name: {"value": str, "confidence": number, "uncertain": bool}}`
(`extractions.fields`). Field names are the proposed ones in `gst.invoice_required_fields`, plus
`line_items`, `cgst_amount`, `sgst_amount` and `igst_amount`, which are ASSUMED until lane A
confirms them in a contract PR.
"""

from collections.abc import Mapping
from dataclasses import dataclass, field
from datetime import date
from decimal import Decimal, InvalidOperation
from typing import Any

from app.db.enums import PackStatus, RuleStatus
from app.rules.packs import Pack, PackRegistry

TOLERANCES = "gst.tolerances"


@dataclass
class RuleOutcome:
    rule_id: str
    status: RuleStatus
    message: str
    expected: str | None = None
    actual: str | None = None
    evidence_refs: dict[str, Any] = field(default_factory=dict)
    packs: list[Pack] = field(default_factory=list)  # every pack version the result relied on

    @property
    def pack_status(self) -> str:
        """Weakest status wins: any UNVERIFIED pack makes the whole result UNVERIFIED (NS-30)."""
        statuses = {p.status for p in self.packs}
        if PackStatus.UNVERIFIED in statuses:
            return PackStatus.UNVERIFIED.value
        if PackStatus.DESIGN_CHOICE in statuses and PackStatus.VERIFIED not in statuses:
            return PackStatus.DESIGN_CHOICE.value
        return PackStatus.VERIFIED.value if statuses else PackStatus.DESIGN_CHOICE.value

    @property
    def hedged(self) -> bool:
        return self.pack_status == PackStatus.UNVERIFIED.value


class RuleContext:
    def __init__(
        self,
        fields: Mapping[str, Any],
        doc_type: str,
        packs: PackRegistry,
        evaluated_on: date,
    ) -> None:
        self.fields = fields
        self.doc_type = doc_type
        self.packs = packs
        self.evaluated_on = evaluated_on

    def raw(self, name: str) -> Any:
        entry = self.fields.get(name)
        return entry.get("value") if isinstance(entry, Mapping) else None

    def text(self, name: str) -> str | None:
        v = self.raw(name)
        if v is None:
            return None
        s = str(v).strip()
        return s or None

    def money(self, name: str) -> Decimal | None:
        s = self.text(name)
        if s is None:
            return None
        try:
            d = Decimal(s.replace(",", ""))
        except InvalidOperation:
            return None
        return d if d.is_finite() else None

    @property
    def valid_date(self) -> date | None:
        s = self.text("invoice_date")
        try:
            return date.fromisoformat(s) if s else None
        except ValueError:
            return None

    @property
    def date_assumed(self) -> bool:
        return self.valid_date is None

    def pack(self, pack_id: str) -> Pack:
        """Version in force: regulatory packs by invoice date, DESIGN_CHOICE by evaluation date.
        With no usable invoice date the evaluation date stands in; `evidence()` says so."""
        return self.packs.resolve(
            pack_id, self.valid_date or self.evaluated_on, evaluated_on=self.evaluated_on
        )

    def low_confidence(self, names: list[str]) -> list[str]:
        """Fields below `field_confidence_min` (DESIGN_CHOICE) or flagged `uncertain`."""
        floor = Decimal(self.pack(TOLERANCES).value["field_confidence_min"])
        out = []
        for n in names:
            entry = self.fields.get(n)
            if not isinstance(entry, Mapping):
                continue
            conf = entry.get("confidence")
            if entry.get("uncertain") or (conf is not None and Decimal(str(conf)) < floor):
                out.append(n)
        return out

    def evidence(self, **extra: Any) -> dict[str, Any]:
        ev: dict[str, Any] = {}
        if self.date_assumed:
            ev["valid_date_assumed"] = "no usable invoice_date; evaluation date used to pick packs"
        ev.update(extra)
        return ev
