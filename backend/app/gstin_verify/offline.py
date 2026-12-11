"""What can be said about a GSTIN without asking anyone: its format, check character and State.
Format and algorithm come from `gst.gstin_format`, State names from `gst.state_codes`."""

from dataclasses import dataclass
from datetime import date

from app.rules.gstin import ALGORITHMS, FORMAT_PACK, STATES_PACK, state_code_of
from app.rules.packs import PackRegistry


@dataclass(frozen=True)
class OfflineCheck:
    format_ok: bool
    check_digit_ok: bool | None  # None: the format is wrong, or the algorithm is not implemented
    state_code: str | None
    state_name: str | None


def check_offline(gstin: str, packs: PackRegistry, on: date) -> OfflineCheck:
    fmt = packs.resolve(FORMAT_PACK, on)
    states = {str(k): v for k, v in packs.resolve(STATES_PACK, on).value["states"].items()}
    algo = fmt.value["checksum_algorithm"]
    if len(gstin) != fmt.value["total_length"] or set(gstin) - set(algo["alphabet"]):
        return OfflineCheck(False, None, None, None)
    code = state_code_of(gstin, fmt)
    compute = ALGORITHMS.get(algo["algorithm"])
    payload = algo["payload_length"]
    digit_ok = compute(gstin[:payload], algo) == gstin[payload:] if compute else None
    return OfflineCheck(
        code in states, digit_ok, code if code in states else None, states.get(code)
    )
