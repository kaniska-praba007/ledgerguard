"""Builders for rule tests. All values are synthetic."""

from datetime import date

from app.db.enums import DocType
from app.rules.base import RuleContext
from app.rules.packs import load_packs

PACKS = load_packs()
EVAL_DAY = date(2026, 12, 7)  # after gst.tolerances v2 takes effect (2026-12-06)

# Synthetic GSTINs: 14-character payload plus a check character computed by the pack's algorithm
# (see test_s0_packs). Not evidence that the algorithm matches GSTN. State codes 27 and 29 exist.
SUPPLIER_OK = "27AAAAA0000A1Z2"
RECIPIENT_SAME_STATE = "27BBBBB1111B1Z" + "N"  # fixed up by good_gstin() below


def field(value, confidence=0.95, uncertain=False):
    return {"value": value, "confidence": confidence, "uncertain": uncertain}


def ctx(fields: dict, doc_type: str = DocType.INVOICE.value, evaluated_on: date = EVAL_DAY):
    return RuleContext(
        {k: v if isinstance(v, dict) else field(v) for k, v in fields.items()},
        doc_type,
        PACKS,
        evaluated_on,
    )


def gstin_with_check(payload: str) -> str:
    from app.rules.gstin import ALGORITHMS

    algo = PACKS.get("gst.gstin_format", 1).value["checksum_algorithm"]
    return payload + ALGORITHMS[algo["algorithm"]](payload, algo)
