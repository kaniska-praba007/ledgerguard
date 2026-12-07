"""Decision Card writer (K5, docs/14 §7): build, hash, and check the hash of a card.

A card is a plain dict that validates against `schemas/decision_card.schema.json` and the Pydantic
mirror `DecisionCardOut`. The stored form uses JSON-friendly values (`ts` as a UTC `...Z` string,
`model.temperature` as a number). The hash is

    sha256_hex(prev_hash_or_"" + canonical_json(card without "hash"))

with `canonical_json` from `app.audit.chain` (floats and naive datetimes are rejected there). Two
values need preparing before hashing: `ts` / `approval.at` become aware datetimes so they print as
UTC with microseconds and `Z`, and `model.temperature` (the only float on a card) becomes a
normalised plain decimal string (`0.0` -> "0", `0.20` -> "0.2").
"""

import copy
from datetime import UTC, datetime
from decimal import Decimal
from hashlib import sha256
from typing import Any

from app.audit.chain import canonical_json


def iso_z(dt: datetime) -> str:
    """The stored form of a timestamp: UTC, microseconds, `Z`. Naive datetimes are rejected."""
    if dt.tzinfo is None:
        raise ValueError("naive datetime is not allowed on a Decision Card")
    return dt.astimezone(UTC).strftime("%Y-%m-%dT%H:%M:%S.%fZ")


def _parse_ts(value: str) -> datetime:
    dt = datetime.fromisoformat(value.replace("Z", "+00:00"))
    if dt.tzinfo is None:
        raise ValueError(f"timestamp without a timezone: {value!r}")
    return dt


def temperature_text(t: float | int | str | None) -> str | None:
    """Normalised plain decimal string: 0 / 0.0 / "0.00" -> "0"; 0.20 -> "0.2"."""
    if t is None:
        return None
    d = Decimal(str(t))
    text = format(d.normalize(), "f")
    return "0" if Decimal(text) == 0 else text


def hashable(card: dict[str, Any]) -> dict[str, Any]:
    """The card without `hash`, with `ts`, `approval.at` and `temperature` made hashable."""
    body = copy.deepcopy({k: v for k, v in card.items() if k != "hash"})
    body["ts"] = _parse_ts(body["ts"])
    at = body.get("approval", {}).get("at")
    if at is not None:
        body["approval"]["at"] = _parse_ts(at)
    model = body.get("model", {})
    if "temperature" in model:
        model["temperature"] = temperature_text(model["temperature"])
    return body


def compute_card_hash(card: dict[str, Any]) -> str:
    prefix = card.get("prev_hash") or ""
    return sha256((prefix + canonical_json(hashable(card))).encode("utf-8")).hexdigest()


def seal(card: dict[str, Any]) -> dict[str, Any]:
    """Return a copy of `card` with its `hash` set."""
    sealed = {k: v for k, v in card.items() if k != "hash"}
    sealed["hash"] = compute_card_hash(sealed)
    return sealed


def hash_ok(card: dict[str, Any], expected_prev_hash: str | None = None) -> bool:
    """The stored hash recomputes and, if given, the card chains onto `expected_prev_hash`."""
    if card.get("hash") != compute_card_hash(card):
        return False
    return expected_prev_hash is None or (card.get("prev_hash") or "") == expected_prev_hash
