"""GSTIN_FORMAT and GSTIN_CHECKSUM (NS-10). Structure and algorithm come from `gst.gstin_format`,
state codes from `gst.state_codes`. The check algorithm is a named, UNVERIFIED secondary-source
algorithm, so results carry the pack status and their wording is hedged (NS-30)."""

from app.db.enums import RuleStatus
from app.rules.base import RuleContext, RuleOutcome

FORMAT_PACK = "gst.gstin_format"
STATES_PACK = "gst.state_codes"
FORMAT_RULE = "GSTIN_FORMAT"
CHECKSUM_RULE = "GSTIN_CHECKSUM"


def luhn_mod_n_check_character(payload: str, algo: dict) -> str:
    """Check character for `payload`, using only the parameters recorded in the pack."""
    alphabet, base = algo["alphabet"], algo["base"]
    weights = algo["weights_from_right_of_payload"]
    total = 0
    for i, ch in enumerate(reversed(payload)):
        product = alphabet.index(ch) * weights[i % len(weights)]
        total += product // base + product % base
    return alphabet[(base - total % base) % base]


ALGORITHMS = {"LUHN_MOD_36": luhn_mod_n_check_character}


def state_code_of(gstin: str, fmt_pack) -> str:
    """The State-code part of a GSTIN, positions taken from the pack's `parts`."""
    part = next(p for p in fmt_pack.value["parts"] if p["name"] == "STATE_CODE")
    start = part["start"] - 1
    return gstin[start : start + part["length"]]


def _uncertain(rule_id: str, ctx: RuleContext, packs, why: str, **ev) -> RuleOutcome:
    return RuleOutcome(
        rule_id, RuleStatus.UNCERTAIN, f"Could not check the GSTIN: {why}.",
        evidence_refs=ctx.evidence(**ev), packs=packs,
    )  # fmt: skip


def check_gstin(ctx: RuleContext, field_name: str = "supplier_gstin") -> list[RuleOutcome]:
    fmt, states = ctx.pack(FORMAT_PACK), ctx.pack(STATES_PACK)
    packs = [fmt, states]
    gstin = ctx.text(field_name)
    if gstin is None:
        return [
            _uncertain(r, ctx, packs, f"{field_name} is empty", fields=[field_name])
            for r in (FORMAT_RULE, CHECKSUM_RULE)
        ]
    low = ctx.low_confidence([field_name])
    if low:
        return [
            _uncertain(r, ctx, packs, f"{field_name} has low confidence", low_confidence_fields=low)
            for r in (FORMAT_RULE, CHECKSUM_RULE)
        ]  # fmt: skip

    gstin = gstin.upper()
    algo = fmt.value["checksum_algorithm"]
    length = fmt.value["total_length"]
    state = state_code_of(gstin, fmt)
    known_states = {str(k) for k in states.value["states"]}
    bad_chars = sorted({c for c in gstin if c not in algo["alphabet"]})

    problems = []
    if len(gstin) != length:
        problems.append(f"length {len(gstin)}, expected {length}")
    if bad_chars:
        problems.append("characters outside the alphabet: " + "".join(bad_chars))
    if len(gstin) == length and state not in known_states:
        problems.append(f"state code {state} is not in the state-code list")
    ev = ctx.evidence(field=field_name)
    fmt_out = RuleOutcome(
        FORMAT_RULE,
        RuleStatus.FAIL if problems else RuleStatus.PASS,
        (
            "Potential reconciliation issue: GSTIN structure looks wrong ("
            + "; ".join(problems)
            + ")."
            if problems
            else "GSTIN structure matches the recorded format."
        ),
        expected=f"{length} characters, known state code", actual=gstin,
        evidence_refs={**ev, "problems": problems}, packs=packs,
    )  # fmt: skip

    if len(gstin) != length or bad_chars:
        return [
            fmt_out,
            _uncertain(
                CHECKSUM_RULE,
                ctx,
                packs,
                "structure is invalid, so the check character cannot be computed",
                **ev,
            ),
        ]
    compute = ALGORITHMS.get(algo["algorithm"])
    if compute is None:
        return [
            fmt_out,
            _uncertain(
                CHECKSUM_RULE, ctx, packs, f"algorithm {algo['algorithm']} is not implemented", **ev
            ),
        ]
    expected = compute(gstin[: algo["payload_length"]], algo)
    actual = gstin[algo["payload_length"] :]
    ok = expected == actual
    sum_out = RuleOutcome(
        CHECKSUM_RULE,
        RuleStatus.PASS if ok else RuleStatus.FAIL,
        ("GSTIN check character matches." if ok else
         "Potential reconciliation issue: GSTIN check character does not match."),
        expected=expected, actual=actual,
        evidence_refs={**ev, "algorithm": algo["algorithm"], "algorithm_status": algo["status"]},
        packs=packs,
    )  # fmt: skip
    return [fmt_out, sum_out]
