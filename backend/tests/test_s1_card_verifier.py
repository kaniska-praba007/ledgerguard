import hashlib
import json

from app.agents.card import compute_card_hash, hash_ok, seal, temperature_text
from app.agents.verifier import CHECKS, verify_card
from tests.card_helpers import make_card, make_ctx


def test_k5_card_hash_follows_the_pinned_rule_independently_recomputed():
    card = make_card(prev_hash="abc123")
    body = {k: v for k, v in card.items() if k != "hash"}
    body["model"] = {**body["model"], "temperature": "0"}  # the only float: hashed as text
    text = json.dumps(body, sort_keys=True, separators=(",", ":"), ensure_ascii=False)
    assert compute_card_hash(card) == hashlib.sha256(("abc123" + text).encode()).hexdigest()


def test_k5_first_card_hashes_with_an_empty_prefix_and_null_prev_hash():
    card = make_card()
    assert card["prev_hash"] is None
    body = {k: v for k, v in card.items() if k != "hash"}
    body["model"] = {**body["model"], "temperature": "0"}
    text = json.dumps(body, sort_keys=True, separators=(",", ":"), ensure_ascii=False)
    assert compute_card_hash(card) == hashlib.sha256(text.encode()).hexdigest()


def test_k5_temperature_is_hashed_as_a_normalised_decimal_string():
    assert [temperature_text(t) for t in (0, 0.0, "0.00", 0.20, 0.5, None)] == [
        "0", "0", "0", "0.2", "0.5", None,
    ]  # fmt: skip
    a = compute_card_hash(make_card(model={"name": "m", "prompt_version": "p", "temperature": 0}))
    b = compute_card_hash(make_card(model={"name": "m", "prompt_version": "p", "temperature": 0.0}))
    assert a == b


def test_k5_hash_covers_every_field_and_chains_on_prev_hash():
    first = seal(make_card())
    assert hash_ok(first)
    tampered = {**first, "confidence": "RULE_VERIFIED"}
    assert not hash_ok(tampered)
    second = seal(make_card(decision_id="dc-test0002", prev_hash=first["hash"]))
    assert hash_ok(second, expected_prev_hash=first["hash"])
    assert not hash_ok(second, expected_prev_hash="somethingelse")


def test_k5_timestamps_hash_as_utc_z_whatever_the_input_offset():
    z = make_card(ts="2026-12-07T10:00:00.000000Z")
    plus = make_card(ts="2026-12-07T15:30:00.000000+05:30")
    assert compute_card_hash(z) == compute_card_hash(plus)


def test_ns32_a_good_card_passes_all_five_checks():
    report = verify_card(make_card(), make_ctx())
    assert report.ok and report.problems == [] and list(report.flags) == list(CHECKS)


def test_ns32_verifier_rejects_an_action_outside_the_allowed_set():
    card = make_card(proposed_action={"type": "DRAFT_SUPPLIER_QUERY"})  # a valid enum, not allowed
    report = verify_card(card, make_ctx())
    assert not report.ok and report.failed == "action_in_allowed_set"
    assert report.flags["schema_ok"] and not report.flags["citations_valid"]


def test_ns32_verifier_rejects_a_card_that_fails_the_schema():
    card = make_card(proposed_action={"type": "FILE_RETURN"})
    report = verify_card(card, make_ctx())
    assert report.failed == "schema_ok" and not any(report.flags.values())
    extra = verify_card({**make_card(), "surprise": 1}, make_ctx())
    assert extra.failed == "schema_ok"


def test_ns32_verifier_rejects_an_evidence_id_that_does_not_exist():
    for bad in ("doc:99", "rule:NOPE", "field:nothing", "ev-1"):
        card = make_card()
        card["rationale"]["claims"][0]["cites"] = [bad]
        report = verify_card(card, make_ctx())
        assert report.failed == "citations_valid", bad
        assert bad in report.problems[0]


def test_ns32_verifier_rejects_a_number_no_cited_rule_result_supports():
    card = make_card()
    card["rationale"]["claims"][0]["text"] = "CGST differs by 5,000 rupees."
    report = verify_card(card, make_ctx())
    assert report.failed == "arithmetic_recomputed" and "5000" in report.problems[0]


def test_ns32_numbers_compare_by_value_not_by_spelling():
    card = make_card()
    card["rationale"]["claims"][0]["text"] = "CGST charged 1,400.00 against 900."
    assert verify_card(card, make_ctx()).ok


def test_ns32_verifier_rejects_a_banned_phrase_in_a_claim_or_in_params():
    card = make_card()
    card["rationale"]["claims"][0]["text"] = "This invoice is eligible for ITC."
    assert verify_card(card, make_ctx()).failed == "linter_ok"
    card = make_card(proposed_action={"type": "ASK_OWNER", "params": {"note": "Legal action next"}})
    assert verify_card(card, make_ctx()).failed == "linter_ok"


def test_ns32_an_l2_card_must_require_approval_and_the_document_agent_has_no_l2():
    report = verify_card(make_card(autonomy_level="L2"), make_ctx())
    assert report.failed == "action_in_allowed_set"
    assert any("no L2" in p for p in report.problems)
