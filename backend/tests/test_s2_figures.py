"""S2 PR 3: the four numbers and the sample business. Every number is computed from the files in
data/synthetic/sms-2026-11 loaded through the real rules, import and reconcile code."""

import json
from datetime import date, datetime
from decimal import Decimal

import pytest
from fastapi.testclient import TestClient
from sqlmodel import Session, select

from app.db.enums import DataBadge, ImportKind, StorageBackend
from app.db.models import (
    AuditEvent,
    CaFlag,
    Client,
    Document,
    Extraction,
    ImportBatch,
    Original,
    Passport,
    RuleResult,
    User,
)
from app.db.session import get_session
from app.main import app
from app.passports.businesses import find_business
from app.passports.decisions import NotAllowed, record_ca_decision, record_owner_answer
from app.passports.imports import receive_import
from app.passports.month import build_month, to_trace
from app.passports.sample import KEEP_COPIES, SAMPLE_DIR, load_sample, read_manifest
from app.rules.figures import Heads, set_off
from app.scripts import gen_sample
from app.storage import PostgresByteaStorage
from tests.rule_helpers import PACKS
from tests.s2_helpers import bill, business, ims_view, load, run

PERIOD = "2026-11"
DEC_8, DEC_10, DEC_14 = date(2026, 12, 8), date(2026, 12, 10), date(2026, 12, 14)
FIGURES = (
    "tax_collected",
    "credit_confirmed",
    "stuck",
    "to_pay",
    "to_pay_if_fixed",
    "credit_if_fixed",
)


@pytest.fixture
def sample(session) -> Client:
    client = load_sample(session, PACKS)
    session.commit()
    return client


def month(session, client, as_of=DEC_14):
    return build_month(session, client, PERIOD, as_of, PACKS)


def heads(igst, cgst, sgst) -> Heads:
    return Heads(Decimal(igst), Decimal(cgst), Decimal(sgst))


def totals(m) -> dict[str, Decimal]:
    return {name: getattr(m, name).value for name in FIGURES}


EXPECTED = {
    "tax_collected": Decimal("90600"),
    "credit_confirmed": Decimal("59000"),
    "stuck": Decimal("9000"),
    "to_pay": Decimal("31600"),
    "to_pay_if_fixed": Decimal("22600"),
    "credit_if_fixed": Decimal("68000"),
}


def person(session, client, slug) -> User:
    stmt = select(User).where(User.client_id == client.id, User.slug == slug)
    return session.exec(stmt).one()


def case(session, client, external_ref) -> Passport:
    stmt = select(Passport).where(
        Passport.client_id == client.id, Passport.external_ref == external_ref
    )
    return session.exec(stmt).one()


def line(figure, ref):
    return next(x for x in figure.lines if x.ref == ref)


# ---------- the golden numbers ----------


def test_r2s9_four_numbers_exact(session, sample):
    m = month(session, sample)
    assert totals(m) == EXPECTED
    # head by head: R2 §9.1 to §9.4
    assert m.tax_collected.heads == heads("9000", "40800", "40800")
    assert m.credit_confirmed.heads == heads("27000", "16000", "16000")
    assert m.stuck.heads == heads("9000", "0", "0")
    assert m.to_pay.heads == heads("0", "15800", "15800")
    assert m.credit_if_fixed.heads == heads("36000", "16000", "16000")
    assert m.to_pay_if_fixed.heads == heads("0", "11300", "11300")
    assert (m.fix_by, m.pay_by) == (date(2026, 12, 11), date(2026, 12, 20))
    assert m.basis == "final_2b"


@pytest.mark.parametrize(
    "as_of,basis",
    [
        (DEC_8, "estimate_ims"),
        (DEC_10, "estimate_ims"),
        (DEC_14, "final_2b"),
        (date(2027, 1, 14), "final_2b"),  # November stays as it was: 0457 is December's credit
    ],
)
def test_r2s9_same_numbers_on_every_story_date(session, sample, as_of, basis):
    m = month(session, sample, as_of)
    assert (totals(m), m.basis) == (EXPECTED, basis)


def test_r2s9_set_off_order_step_by_step(session, sample):
    steps = [x for x in month(session, sample).to_pay.lines if x.ref.startswith("setoff-")]
    assert [x.tax for x in steps] == [
        heads("-9000", "0", "0"),  # IGST credit against IGST first
        heads("0", "-9000", "-9000"),  # the rest of it, split evenly
        heads("0", "-16000", "0"),  # CGST credit against CGST only
        heads("0", "0", "-16000"),  # SGST credit against SGST only
    ]


@pytest.mark.parametrize(
    "liability,credit,cash",
    [
        # no cross-use between CGST and SGST: spare CGST credit does not pay SGST
        (("0", "100", "100"), ("0", "300", "0"), ("0", "0", "100")),
        # CGST then SGST credit may pay IGST
        (("100", "0", "0"), ("0", "60", "60"), ("0", "0", "0")),
        # one head needs less than half: the other takes what is left
        (("0", "10", "100"), ("80", "0", "0"), ("0", "0", "30")),
        # an odd paisa is not lost
        (("0", "1", "1"), ("0.01", "0", "0"), ("0", "0.99", "1")),
    ],
)
def test_s2_set_off_rules(liability, credit, cash):
    utilisation = PACKS.resolve("gst.credit_utilisation", date(2026, 11, 1))
    day = PACKS.settings_date()
    tolerances = PACKS.resolve("gst.tolerances", day, evaluated_on=day)
    owed, _ = set_off(heads(*liability), heads(*credit), utilisation, tolerances)
    assert owed == heads(*cash)


def test_s2_set_off_pack_names_its_law_and_is_unverified():
    pack = PACKS.resolve("gst.credit_utilisation", date(2026, 11, 1))
    assert pack.status == "UNVERIFIED"
    assert "section 49" in pack.source["citation"]
    assert "Rule 88A" in pack.source["citation"]


def test_s2_trace_lines_add_up_to_each_figure(session, sample):
    trace = to_trace(month(session, sample)).model_dump()
    values = {}
    for key in ("taxCollected", "creditConfirmed", "stuck", "toPay", "toPayIfFixed",
                "creditIfFixed"):  # fmt: skip
        figure = trace[key]
        counted = [x for x in figure["lines"] if x["included"]]
        added = sum(Decimal(x[h]) for x in counted for h in ("igst", "cgst", "sgst"))
        assert added == Decimal(figure["value"]), key
        assert all(x["reason"] for x in figure["lines"])
        values[key] = figure["value"]
    assert values["toPay"] == "31600.00"
    behind = {x["ref"] for x in trace["creditConfirmed"]["lines"] if x["included"]}
    assert behind == {f"sms-00{n}" for n in range(1, 7)}
    assert [x["ref"] for x in trace["stuck"]["lines"] if x["included"]] == ["hosur-013"]


# ---------- what is left out, and why ----------


def test_ns10_failed_gstin_bill_is_left_out_with_the_reason_and_not_chased(session, sample):
    m = month(session, sample)
    for figure in (m.credit_confirmed, m.stuck, m.credit_if_fixed):
        found = [x for x in figure.lines if x.ref == "hosur-007"]
        assert all(not x.included and "GSTIN" in x.reason for x in found)
    assert line(m.stuck, "hosur-007").reason.startswith("Left out:")
    cases = session.exec(select(Passport).where(Passport.client_id == sample.id)).all()
    # the bill has a case for the bookkeeper to check the GSTIN, and no reminder case
    assert sorted(p.external_ref for p in cases) == [
        "case-0457",
        "gstin-hosur-007",
        "ims-tiles",
        "rate-hosur-004",
    ]


def test_ns26_cement_bill_is_held_by_its_rate_case(session, sample):
    held = line(month(session, sample).credit_confirmed, "hosur-004")
    assert not held.included
    assert "rate case rate-hosur-004" in held.reason


# ---------- the CA's decision (the shop-floor tiles, ₹3,600) ----------


def decide(session, client, option, on=DEC_14, who="prakash"):
    flag = session.exec(select(CaFlag).where(CaFlag.client_id == client.id)).one()
    event = record_ca_decision(session, flag, person(session, client, who), option, "note", on)
    session.commit()
    return event


def test_s2_undecided_tiles_are_held_for_the_ca_and_never_called_blocked(session, sample):
    m = month(session, sample)
    held = line(m.credit_confirmed, "sms-007")
    assert not held.included
    assert held.reason == "Held for the CA's decision (p5-own-shop-tiles)."
    assert "blocked" not in to_trace(m).model_dump_json().lower()


def test_r2s9_ca_not_blocked_moves_credit_and_cash(session, sample):
    decide(session, sample, "not_blocked")
    m = month(session, sample)
    assert (m.credit_confirmed.value, m.to_pay.value) == (Decimal("62600"), Decimal("28000"))
    assert m.credit_confirmed.heads == heads("27000", "17800", "17800")
    assert m.to_pay.heads == heads("0", "14000", "14000")
    assert (m.tax_collected.value, m.stuck.value) == (Decimal("90600"), Decimal("9000"))
    kept = line(m.credit_confirmed, "sms-007")
    assert kept.included and "Prakash" in kept.reason


@pytest.mark.parametrize("option", ["blocked", "temporary"])
def test_s2_other_ca_choices_keep_the_numbers(session, sample, option):
    decide(session, sample, option)
    m = month(session, sample)
    assert totals(m) == EXPECTED
    reason = line(m.credit_confirmed, "sms-007").reason
    assert reason.startswith("Left out: the CA (Prakash) chose")


def test_s2_ca_decision_is_an_audit_event_with_who_and_when(session, sample):
    event = decide(session, sample, "not_blocked")
    stored = session.get(AuditEvent, event.id)
    assert stored.event_type == "CA_DECIDED"
    assert stored.actor_id == str(person(session, sample, "prakash").id)
    assert stored.payload["on"] == "2026-12-14" and stored.created_at is not None
    # before the day it was made, it does not count
    assert month(session, sample, DEC_10).credit_confirmed.value == Decimal("59000")


def test_ns12_only_the_ca_can_decide(session, sample):
    with pytest.raises(NotAllowed):
        decide(session, sample, "not_blocked", who="ramesh")


# ---------- the record with no bill (₹7,200) ----------


def second_2b(session, client, ims: str) -> None:
    """The November GSTR-2B again, with the unknown record in another IMS state."""
    body = json.loads((SAMPLE_DIR / "GSTR-2B-2026-11.sample.json").read_text("utf-8"))
    invoices = [i for s in body["data"]["docdata"]["b2b"] for i in s["inv"]]
    next(i for i in invoices if i["inum"] == "TS/118")["imsStatus"] = ims
    receive_import(
        session, client, kind=ImportKind.GSTR_2B, period=PERIOD, filename="2b.json",
        data=json.dumps(body).encode(), received_on=DEC_14, received_by=None,
        badge=DataBadge.SAMPLE, packs=PACKS, evaluated_on=PACKS.settings_date(), shared=True,
    )  # fmt: skip
    session.commit()


@pytest.mark.parametrize(
    "answer,ims,reason,risk",
    [
        ("reject", "R", "rejected in IMS", False),  # "not mine"
        ("pending", "P", "kept pending in IMS", False),
        ("mine", "A", "accepted in IMS, but there is no bill", False),
        (None, "N", "nobody has acted. It counts as accepted (deemed accepted)", True),
    ],
    ids=["not_mine", "pending", "mine", "no_action_deemed_accepted"],
)
def test_ns04_unknown_record_never_counts_and_numbers_match_the_mock(
    session, sample, answer, ims, reason, risk
):
    second_2b(session, sample, ims)
    if answer:
        record_owner_answer(
            session, case(session, sample, "ims-tiles"), person(session, sample, "ramesh"),
            answer, DEC_10,
        )  # fmt: skip
        session.commit()
    m = month(session, sample)
    assert totals(m) == EXPECTED  # the mock shows the same numbers in every state
    record = line(m.credit_confirmed, "ims-tiles")
    assert not record.included
    assert record.tax.total == Decimal("7200")
    assert reason in record.reason
    assert record.reason.startswith("Risk") is risk


@pytest.mark.parametrize("answer", [None, "reject", "pending", "mine"])
def test_ns04_before_the_14th_with_nothing_done_in_ims_it_is_a_risk(session, sample, answer):
    if answer:
        record_owner_answer(
            session, case(session, sample, "ims-tiles"), person(session, sample, "ramesh"),
            answer, DEC_10,
        )  # fmt: skip
        session.commit()
    m = month(session, sample, DEC_10)
    record = line(m.credit_confirmed, "ims-tiles")
    assert not record.included and record.reason.startswith("Risk, not counted:")
    assert "by 14 Dec 2026, it counts as accepted" in record.reason
    assert totals(m) == EXPECTED


def test_ns04_the_record_is_not_there_before_it_was_seen(session, sample):
    refs = {x.ref for x in month(session, sample, DEC_8).credit_confirmed.lines}
    assert "ims-tiles" not in refs


# ---------- received on ----------


def test_s2_a_bill_counts_from_the_day_it_was_received(session):
    client = business(session)
    assert bill(session, client, "77", "2026-11-03").received_on is None  # uses invoice date
    bill(session, client, "78", "2026-11-04", taxable="1000.00", igst="180.00",
         received_on=date(2026, 12, 9))  # fmt: skip
    load(session, client, ImportKind.IMS_2A_VIEW, ims_view([]), DEC_8)

    first = run(session, client, DEC_8)
    assert len(first.opened) == 1  # only bill 77 was in hand
    assert month(session, client, DEC_8).stuck.value == Decimal("9000")
    assert len(run(session, client, date(2026, 12, 9)).opened) == 1
    assert month(session, client, date(2026, 12, 9)).stuck.value == Decimal("9180")


# ---------- only the data and as_of ----------


def test_s2_results_do_not_depend_on_todays_date(session, monkeypatch):
    def run_on(today: datetime) -> list[str]:
        class Clock(datetime):
            @classmethod
            def now(cls, tz=None):
                return today.replace(tzinfo=tz)

        monkeypatch.setattr("app.rules.packs.datetime", Clock)
        client = load_sample(session, PACKS)
        session.commit()
        return [to_trace(month(session, client, d)).model_dump_json() for d in (DEC_8, DEC_14)]

    assert run_on(datetime(2001, 1, 1)) == run_on(datetime(2040, 6, 30))


# ---------- the sample business and its copies ----------


def test_s2_loading_twice_makes_two_copies_that_share_the_stored_files(session, sample):
    stored = len(session.exec(select(Original)).all())
    again = load_sample(session, PACKS)
    session.commit()
    assert (sample.slug, again.slug) == ("sri-murugan-run-1", "sri-murugan-run-2")
    manifest = read_manifest()
    assert stored == len(manifest["bills"]) + len(manifest["imports"])
    assert len(session.exec(select(Original)).all()) == stored  # nothing stored again
    documents = session.exec(select(Document)).all()
    assert len(documents) == 2 * len(manifest["bills"])
    assert all(d.storage_backend == StorageBackend.SHARED and d.content is None for d in documents)
    assert all(b.content is None for b in session.exec(select(ImportBatch)))
    assert PostgresByteaStorage(session).sha256(documents[-1].storage_key) == documents[-1].sha256
    assert to_trace(month(session, sample)) == to_trace(month(session, again))
    assert find_business(session, "sri-murugan").id == again.id


def test_s2_only_the_last_ten_copies_stay_usable(session):
    copies = []
    for _ in range(KEEP_COPIES + 1):
        copies.append(load_sample(session, PACKS))
        session.commit()
    session.expire_all()
    assert copies[0].retired_at is not None
    assert all(c.retired_at is None for c in copies[1:])
    assert find_business(session, "sri-murugan-run-1") is None
    assert find_business(session, "sri-murugan-run-2").id == copies[1].id
    assert find_business(session, "sri-murugan").id == copies[-1].id
    assert len(session.exec(select(Client)).all()) == KEEP_COPIES + 1  # rows are kept


def test_s2_sample_bills_pass_every_rule_but_the_two_seeded_errors(session, sample):
    stmt = (
        select(Document.external_ref, RuleResult.rule_id)
        .join(Extraction, Extraction.document_id == Document.id)
        .join(RuleResult, RuleResult.extraction_id == Extraction.id)
        .where(RuleResult.status != "PASS")
    )
    # the learning pair is nil-rated: with no tax charged there is no type or rate to confirm
    nil_rated = [(b, r) for b in ("sms-008", "sms-009") for r in ("TAX_RATE", "TAX_TYPE")]
    assert sorted(session.exec(stmt).all()) == [
        ("hosur-004", "TAX_RATE"),
        ("hosur-007", "GSTIN_CHECKSUM"),
        *nil_rated,
    ]


def test_s2_sample_files_are_what_the_generator_writes(tmp_path, monkeypatch):
    monkeypatch.setattr(gen_sample, "OUT", tmp_path)
    gen_sample.generate()
    written = {p.name: p.read_bytes() for p in tmp_path.iterdir()}
    # story.json is written by hand: the demo script, not a generated file
    assert written == {
        p.name: p.read_bytes() for p in SAMPLE_DIR.iterdir() if p.name != "story.json"
    }


# ---------- the trace endpoint ----------


@pytest.fixture
def api(engine, sample):
    def override():
        with Session(engine) as s:
            yield s

    app.dependency_overrides[get_session] = override
    yield TestClient(app, raise_server_exceptions=False)
    app.dependency_overrides.clear()


def trace_of(api, business_id="sri-murugan", query="?as_of=2026-12-14"):
    url = f"/api/businesses/{business_id}/figures/{PERIOD}/trace{query}"
    return api.get(url, headers={"X-Person-Id": "ramesh"})


def test_s2_trace_endpoint_explains_each_number(api):
    response = trace_of(api)
    assert response.status_code == 200, response.text
    body = response.json()
    assert body["basis"] == "final_2b"
    assert [body[k]["value"] for k in ("taxCollected", "creditConfirmed", "stuck", "toPay")] == [
        "90600.00",
        "59000.00",
        "9000.00",
        "31600.00",
    ]
    assert body["toPay"]["packs"][0]["id"] == "gst.credit_utilisation"
    assert body["toPay"]["packs"][0]["status"] == "UNVERIFIED"


@pytest.mark.parametrize(
    "asked,served", [("2020-01-01", "2026-12-08"), ("2030-01-01", "2027-01-14")]
)
def test_s2_trace_holds_as_of_inside_the_data(api, asked, served):
    assert trace_of(api, query=f"?as_of={asked}").json()["asOf"] == served


def test_s2_trace_refuses_unknown_and_real_businesses(api, session):
    business(session, sample=False)
    assert trace_of(api, "nobody").status_code == 404
    assert trace_of(api, "real-co").status_code == 403
    assert trace_of(api, query="?as_of=2026-13-45").status_code == 422
