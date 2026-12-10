"""S2 PR 2: tiered matching, timing and case opening. Synthetic data."""

from datetime import date

from sqlmodel import select

from app.audit.chain import verify_chain
from app.db.enums import ImportKind
from app.db.models import AuditEvent, Match, Passport, RuleResult
from app.rules.matching import number_key
from tests.rule_helpers import PACKS
from tests.s2_helpers import (
    EVAL_DAY,
    NANDI,
    TILES,
    bill,
    business,
    gstr2b,
    hosur_bill,
    ims_view,
    load,
    row,
    run,
    supplier,
)

DEC_8, DEC_10, DEC_14 = date(2026, 12, 8), date(2026, 12, 10), date(2026, 12, 14)
JAN_14 = date(2027, 1, 14)


def _by_type(session) -> dict[str, list[Passport]]:
    out: dict[str, list[Passport]] = {}
    for p in session.exec(select(Passport).order_by(Passport.id)):
        out.setdefault(p.type, []).append(p)
    return out


def _opened_payload(session, passport) -> dict:
    stmt = select(AuditEvent).where(
        AuditEvent.chain_id == passport.ref, AuditEvent.event_type == "CASE_OPENED"
    )
    return session.exec(stmt).one().payload


def test_ns02_same_amount_never_matches_two_different_invoices(session):
    c = business(session)
    first = bill(session, c, "101", "2026-11-03")
    second = bill(session, c, "102", "2026-11-05")
    # one record, same amount as both bills, same date as the first, but the second's number
    load(session, c, ImportKind.GSTR_2B, gstr2b([row("102", "2026-11-05")]), DEC_14)
    out = run(session, c, DEC_14)
    assert [(p.bill.id, p.tier) for p in out.matched] == [(second.id, "EXACT")]
    [missing] = _by_type(session)["MISSING_IN_2B"]
    assert missing.subject_ref == f"2b:bill:{first.id}"


def test_ns02_a_record_with_only_the_amount_in_common_matches_nothing(session):
    c = business(session)
    bill(session, c, "101", "2026-11-03")
    load(session, c, ImportKind.GSTR_2B, gstr2b([row("999", "2026-11-03")]), DEC_14)
    out = run(session, c, DEC_14)
    assert out.matched == [] and out.candidates == []
    assert set(_by_type(session)) == {"MISSING_IN_2B", "UNKNOWN_IN_2B"}


def test_ns03_normalised_number_matches_and_both_forms_are_kept(session):
    c = business(session)
    bill(session, c, "INV/24-25/0045", "2026-11-03")
    load(session, c, ImportKind.GSTR_2B, gstr2b([row("45", "2026-11-04")]), DEC_14)
    out = run(session, c, DEC_14)
    assert [p.tier for p in out.matched] == ["NORMALISED"]
    stored = session.exec(select(Match)).one()
    assert stored.tier == "NORMALISED"
    assert (stored.keys["bill_number"], stored.keys["record_number"]) == ("INV/24-25/0045", "45")
    assert out.opened == []


def test_ns03_number_key_drops_year_zeros_and_generic_prefix_but_keeps_series():
    tolerances = PACKS.resolve("gst.tolerances", EVAL_DAY, evaluated_on=EVAL_DAY)
    key = lambda n: number_key(n, tolerances).text  # noqa: E731
    assert key("INV/24-25/0045") == key("2024-25/45") == key("45") == "45"
    assert key("A-045") == "A/45" != key("B-045")
    assert key("0457") == "457"


def test_rq08_two_possible_partners_are_candidates_and_open_nothing(session):
    c = business(session)
    bill(session, c, "45", "2026-11-03")
    rows = [row("A-45", "2026-11-03"), row("B-45", "2026-11-03")]
    load(session, c, ImportKind.GSTR_2B, gstr2b(rows), DEC_14)
    out = run(session, c, DEC_14)
    assert out.matched == [] and [p.tier for p in out.candidates] == ["CANDIDATE"] * 2
    assert out.opened == []  # a person decides: no chase and no unknown record
    assert {m.tier for m in session.exec(select(Match))} == {"CANDIDATE"}


def test_rq08_conflicting_series_letters_are_a_candidate(session):
    c = business(session)
    bill(session, c, "A-045", "2026-11-03")
    load(session, c, ImportKind.GSTR_2B, gstr2b([row("B-045", "2026-11-03")]), DEC_14)
    out = run(session, c, DEC_14)
    assert out.matched == [] and len(out.candidates) == 1 and out.opened == []


def test_s2_value_mismatch_18000_against_16000_opens_a_passport(session):
    c = business(session)
    bill(session, c, "77", "2026-11-03", taxable="100000.00", igst="18000.00")
    record = row("77", "2026-11-03", taxable="100000.00", igst="16000.00")
    load(session, c, ImportKind.GSTR_2B, gstr2b([record]), DEC_14)
    run(session, c, DEC_14)
    [passport] = _by_type(session)["VALUE_MISMATCH"]
    assert _opened_payload(session, passport)["differences"] == {
        "igst": {"bill": "18000.00", "record": "16000.00"}
    }


def test_ns04_unknown_record_warns_that_no_action_means_accepted(session):
    c = business(session)
    rows = [row("T-9", "2026-11-12", gstin=TILES, taxable="40000.00", igst="7200.00")]
    load(session, c, ImportKind.IMS_2A_VIEW, ims_view(rows, on="10-12-2026"), DEC_10)
    run(session, c, DEC_10)
    [passport] = _by_type(session)["UNKNOWN_IN_2B"]
    facts = _opened_payload(session, passport)
    assert facts["deemed_accept_on"] == "2026-12-14" and facts["tax"] == "7200.00"
    assert "deemed accepted" in facts["warning"]
    assert facts["suggested_ims_action"].startswith("Reject or keep Pending")


def test_ns04_a_record_already_rejected_opens_nothing(session):
    c = business(session)
    rows = [row("T-9", "2026-11-12", gstin=TILES, ims="R")]
    load(session, c, ImportKind.IMS_2A_VIEW, ims_view(rows), DEC_8)
    assert run(session, c, DEC_8).opened == []


def test_rq10_monthly_supplier_bill_absent_is_a_chase(session):
    c = business(session)
    supplier(session, c, NANDI, "MONTHLY")
    doc = hosur_bill(session, c, "hosur-013")  # bill 0457
    load(session, c, ImportKind.IMS_2A_VIEW, ims_view([]), DEC_8)
    run(session, c, DEC_8)
    [chase] = _by_type(session)["MISSING_IN_2B"]
    facts = _opened_payload(session, chase)
    assert chase.subject_ref == f"2b:bill:{doc.id}" and chase.state == "OPEN"
    assert facts["expected_by"] == "2026-12-11" and not facts["filing_frequency_assumed"]


def test_rq10_unknown_filing_frequency_is_treated_as_monthly_and_says_so(session):
    c = business(session)
    bill(session, c, "5", "2026-11-03")
    load(session, c, ImportKind.IMS_2A_VIEW, ims_view([]), DEC_8)
    run(session, c, DEC_8)
    [chase] = _by_type(session)["MISSING_IN_2B"]
    assert _opened_payload(session, chase)["filing_frequency_assumed"] is True


def test_ns06_quarterly_supplier_is_not_late_yet(session):
    c = business(session)
    supplier(session, c, NANDI, "QRMP")
    bill(session, c, "5", "2026-11-03")
    load(session, c, ImportKind.GSTR_2B, gstr2b([]), DEC_14)
    run(session, c, DEC_14)
    found = _by_type(session)
    assert set(found) == {"TIMING"}  # no supplier chase
    assert found["TIMING"][0].expected_by == date(2027, 1, 13)


def test_ns06_timing_becomes_a_chase_only_once_the_expected_2b_is_in(session):
    c = business(session)
    supplier(session, c, NANDI, "QRMP")
    bill(session, c, "5", "2026-11-03")
    load(session, c, ImportKind.GSTR_2B, gstr2b([]), DEC_14)
    run(session, c, DEC_14)
    # the date has passed but December's 2B has not been imported: still not shown as late
    assert run(session, c, JAN_14).recategorised == []
    empty_december = gstr2b([], period="2026-12", on="14-01-2027")
    load(session, c, ImportKind.GSTR_2B, empty_december, JAN_14, period="2026-12")
    out = run(session, c, JAN_14)
    [passport] = out.recategorised
    assert passport.type == "MISSING_IN_2B" and passport.expected_by is None
    assert len(session.exec(select(Passport)).all()) == 1  # the same passport, not a new one


def test_ns07_month_end_bill_is_timing_then_matched_in_the_next_period(session):
    c = business(session)
    supplier(session, c, NANDI, "MONTHLY")
    bill(session, c, "88", "2026-11-30")
    load(session, c, ImportKind.GSTR_2B, gstr2b([]), DEC_14)
    run(session, c, DEC_14)
    [timing] = _by_type(session)["TIMING"]
    december = gstr2b([row("88", "2026-11-30")], period="2026-12", on="14-01-2027")
    load(session, c, ImportKind.GSTR_2B, december, JAN_14, period="2026-12")
    out = run(session, c, JAN_14)
    assert [p.tier for p in out.matched] == ["EXACT"]
    assert "2026-12" in session.exec(select(Match)).one().timing_note
    assert out.found_since == [timing] and timing.state == "OPEN"  # advancing it is PR 4
    assert set(_by_type(session)) == {"TIMING"}  # never a mismatch


def test_ns26_rate_case_uses_the_pack_in_force_on_the_invoice_date(session):
    c = business(session)
    doc = hosur_bill(session, c, "hosur-004")  # cement charged at 28%
    out = run(session, c, DEC_8)  # no government record needed
    assert not out.has_records
    [passport] = _by_type(session)["RATE_MISMATCH"]
    facts = _opened_payload(session, passport)
    [line] = facts["lines"]
    assert (line["charged_tax"]["IGST"], line["expected_tax"]["IGST"]) == ("7756.98", "4986.63")
    result = session.get(RuleResult, facts["rule_result_id"])
    assert result.passport_id == passport.id and passport.subject_ref == f"rate:bill:{doc.id}"
    rates = next(r for r in facts["pack_refs"] if r["id"] == "gst.tax_rates_demo")
    assert (rates["version"], rates["status"]) == (3, "UNVERIFIED")


def test_s2_reconcile_twice_writes_nothing_new(session):
    c = business(session)
    hosur_bill(session, c, "hosur-004")
    bill(session, c, "101", "2026-11-03")
    bill(session, c, "102", "2026-11-05")
    rows = [row("102", "2026-11-05"), row("T-9", "2026-11-12", gstin=TILES)]
    load(session, c, ImportKind.IMS_2A_VIEW, ims_view(rows), DEC_8)
    first = run(session, c, DEC_8)
    count = lambda m: len(session.exec(select(m)).all())  # noqa: E731
    before = (count(Passport), count(Match), count(AuditEvent))
    second = run(session, c, DEC_8)
    assert first.opened and second.opened == []
    assert (count(Passport), count(Match), count(AuditEvent)) == before


def test_s2_only_what_had_been_received_by_as_of_is_read(session):
    c = business(session)
    bill(session, c, "101", "2026-11-03")
    load(session, c, ImportKind.IMS_2A_VIEW, ims_view([]), DEC_8)
    out = run(session, c, date(2026, 12, 7))
    assert not out.has_records and out.opened == []


def test_s2_the_gstr2b_outranks_a_later_ims_view(session):
    c = business(session)
    bill(session, c, "101", "2026-11-03")
    load(session, c, ImportKind.GSTR_2B, gstr2b([row("101", "2026-11-03")]), DEC_14)
    load(session, c, ImportKind.IMS_2A_VIEW, ims_view([], on="15-12-2026"), date(2026, 12, 15))
    out = run(session, c, date(2026, 12, 15))
    assert len(out.matched) == 1 and out.opened == []


def test_ns29_every_chain_reconcile_writes_verifies(session):
    c = business(session)
    hosur_bill(session, c, "hosur-004")
    load(session, c, ImportKind.IMS_2A_VIEW, ims_view([row("T-9", "2026-11-12")]), DEC_8)
    run(session, c, DEC_8)
    events = session.exec(select(AuditEvent).order_by(AuditEvent.chain_id, AuditEvent.seq)).all()
    chains: dict[str, list] = {}
    for e in events:
        chains.setdefault(e.chain_id, []).append(e)
    assert any(k.startswith("import:") for k in chains) and f"period:{c.id}:2026-11" in chains
    assert [p for rows in chains.values() for p in verify_chain(rows)] == []
