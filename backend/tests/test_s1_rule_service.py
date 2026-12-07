from datetime import date
from hashlib import sha256

import pytest
from sqlmodel import select

from app.audit.chain import doc_chain_id, verify_chain
from app.db.enums import AuditEventType, RuleStatus
from app.db.models import AuditEvent, Client, Document, Extraction, RuleResult
from app.rules.service import ExtractionNotFound, evaluate_extraction, to_out
from tests.rule_helpers import EVAL_DAY, PACKS, field, gstin_with_check

SUP = gstin_with_check("27AAAAA0000A1Z")
REC = gstin_with_check("29BBBBB1111B1Z")
GOOD = {
    "supplier_name": "Synthetic Traders", "supplier_address": "1 Test Road",
    "supplier_gstin": SUP, "recipient_gstin": REC, "invoice_number": "INV-1",
    "invoice_date": "2026-11-05", "hsn_code": "7318", "description": "Bolts",
    "taxable_value": "10000.00", "tax_rate": "18", "tax_amount": "1800.00",
    "total_value": "11800.00", "igst_amount": "1800.00", "reverse_charge": "N",
}  # fmt: skip


def _extraction(session, client_id, fields, data=b"bill-1", doc_type="INVOICE"):
    doc = Document(
        client_id=client_id, sha256=sha256(data).hexdigest(), mime="image/jpeg", size=len(data),
        original_filename="bill.jpg", storage_key=sha256(data).hexdigest(), content=data,
    )  # fmt: skip
    session.add(doc)
    session.commit()
    ex = Extraction(
        document_id=doc.id, version=1, doc_type=doc_type, model_name="m", prompt_version="p",
        fields={k: v if isinstance(v, dict) else field(v) for k, v in fields.items()},
    )  # fmt: skip
    session.add(ex)
    session.commit()
    return doc, ex


@pytest.fixture
def client_id(session):
    c = Client(name="Demo Traders (synthetic)")
    session.add(c)
    session.commit()
    return c.id


def _run(session, ex):
    rows = evaluate_extraction(session, ex.id, PACKS, evaluated_on=EVAL_DAY)
    session.commit()
    return rows


def test_rq06_rule_service_writes_results_and_audit_event(session, client_id):
    doc, ex = _extraction(session, client_id, GOOD)
    rows = _run(session, ex)
    stored = session.exec(select(RuleResult).where(RuleResult.extraction_id == ex.id)).all()
    assert len(stored) == len(rows)
    assert {r.rule_id for r in stored} == {
        "GSTIN_FORMAT", "GSTIN_CHECKSUM", "ARITHMETIC_TOTAL", "TAX_TYPE", "TAX_RATE",
        "DUPLICATE", "MISSING_FIELD",
    }  # fmt: skip
    assert all(r.status == RuleStatus.PASS for r in stored), [(r.rule_id, r.status) for r in stored]

    events = session.exec(
        select(AuditEvent)
        .where(AuditEvent.chain_id == doc_chain_id(doc.id))
        .order_by(AuditEvent.seq)
    ).all()
    evaluated = [e for e in events if e.event_type == AuditEventType.RULE_EVALUATED]
    assert len(evaluated) == 1  # one event per run, not per rule
    assert evaluated[0].client_id == client_id
    assert evaluated[0].payload["extraction_id"] == ex.id
    assert len(evaluated[0].payload["results"]) == len(stored)
    assert verify_chain(events) == []  # still a valid hash chain


def test_rq06_rule_service_audit_event_is_in_the_same_transaction(session, client_id):
    doc, ex = _extraction(session, client_id, GOOD)
    evaluate_extraction(session, ex.id, PACKS, evaluated_on=EVAL_DAY)
    session.rollback()  # the caller never committed
    assert session.exec(select(RuleResult)).all() == []
    kinds = [e.event_type for e in session.exec(select(AuditEvent)).all()]
    assert AuditEventType.RULE_EVALUATED not in kinds


def test_rq06_rule_service_unknown_extraction_raises(session):
    with pytest.raises(ExtractionNotFound):
        evaluate_extraction(session, 999, PACKS)


def test_k2_rule_result_stores_pack_id_version_valid_date_learned_at(session, client_id):
    _, ex = _extraction(session, client_id, GOOD)
    rows = {r.rule_id: r for r in _run(session, ex)}
    tot = rows["ARITHMETIC_TOTAL"]
    assert (tot.pack_id, tot.pack_version, tot.pack_status) == (
        "gst.tolerances",
        2,
        "DESIGN_CHOICE",
    )
    assert tot.valid_date == date(2026, 11, 5)
    assert tot.learned_at.date() == date(2026, 12, 6)
    chk = rows["GSTIN_CHECKSUM"]
    assert (chk.pack_id, chk.pack_version) == ("gst.gstin_format", 1)
    assert [p["id"] for p in chk.evidence_refs["pack_refs"]] == [
        "gst.gstin_format",
        "gst.state_codes",
    ]
    assert all("learned_at" in p for p in chk.evidence_refs["pack_refs"])


def test_ns30_unverified_pack_result_is_marked_hedged(session, client_id):
    _, ex = _extraction(session, client_id, GOOD)
    rows = {r.rule_id: r for r in _run(session, ex)}
    assert rows["TAX_TYPE"].pack_status == "UNVERIFIED" and rows["TAX_TYPE"].evidence_refs["hedged"]
    assert not rows["ARITHMETIC_TOTAL"].evidence_refs["hedged"]  # DESIGN_CHOICE pack only
    assert to_out(rows["TAX_TYPE"]).pack_ref.hedged is True


def test_rq06_rule_service_flags_a_duplicate_across_the_clients_documents(session, client_id):
    _extraction(session, client_id, GOOD, data=b"first")
    _, second = _extraction(session, client_id, GOOD, data=b"second photo of the same bill")
    dup = {r.rule_id: r for r in _run(session, second)}["DUPLICATE"]
    assert dup.status == RuleStatus.FAIL and dup.evidence_refs["duplicate_document_ids"] == [1]


def test_rq06_rule_service_does_not_see_other_clients_documents(session, client_id):
    other = Client(name="Other (synthetic)")
    session.add(other)
    session.commit()
    _extraction(session, other.id, GOOD, data=b"theirs")
    _, mine = _extraction(session, client_id, GOOD, data=b"mine")
    assert {r.rule_id: r for r in _run(session, mine)}["DUPLICATE"].status == RuleStatus.PASS


def test_rq06_rule_service_skips_missing_field_for_not_invoice(session, client_id):
    _, ex = _extraction(session, client_id, {}, doc_type="NOT_INVOICE")
    assert "MISSING_FIELD" not in {r.rule_id for r in _run(session, ex)}


def test_rq06_rule_service_uses_the_latest_version_of_other_documents(session, client_id):
    doc, _ = _extraction(session, client_id, GOOD, data=b"first")
    corrected = {**GOOD, "invoice_number": "INV-2"}
    session.add(
        Extraction(
            document_id=doc.id,
            version=2,
            doc_type="INVOICE",
            model_name="m",
            prompt_version="p",
            fields={k: field(v) for k, v in corrected.items()},
        )  # fmt: skip
    )
    session.commit()
    _, new = _extraction(
        session, client_id, GOOD, data=b"second"
    )  # INV-1: only v1 of doc 1 matched
    assert {r.rule_id: r for r in _run(session, new)}["DUPLICATE"].status == RuleStatus.PASS


def test_ns26_august_and_november_invoices_resolve_to_different_rate_pack_versions():
    aug = PACKS.resolve("gst.tax_rates_demo", date(2025, 8, 15))
    nov = PACKS.resolve("gst.tax_rates_demo", date(2025, 11, 10))
    assert (aug.version, nov.version) == (2, 3)
    assert aug.value["hsn_rates"]["2523"]["igst_rate_percent"] == "28"
    assert nov.value["hsn_rates"]["2523"]["igst_rate_percent"] == "18"
    # the boundary is the notification's date: 21 Sep is the old rate, 22 Sep the new one
    assert PACKS.resolve("gst.tax_rates_demo", date(2025, 9, 21)).version == 2
    assert PACKS.resolve("gst.tax_rates_demo", date(2025, 9, 22)).version == 3
    assert PACKS.basis("gst.tax_rates_demo") == "VALID_DATE"  # by invoice date, never today's date
    # evaluating "today" must not change which version an old invoice gets
    assert (
        PACKS.resolve(
            "gst.tax_rates_demo", date(2025, 8, 15), evaluated_on=date(2030, 1, 1)
        ).version
        == 2
    )


def test_nn6_rule_and_api_output_has_no_itc_eligibility_wording(session, client_id):
    banned = [p.lower() for p in PACKS.resolve("gst.banned_phrases", EVAL_DAY).value["phrases"]]
    bad = {
        **GOOD, "supplier_gstin": SUP[:-1] + "0", "igst_amount": "", "cgst_amount": "900",
        "sgst_amount": "900", "total_value": "17800.00", "hsn_code": "",
    }  # fmt: skip
    texts = []
    for i, fields in enumerate((GOOD, bad)):
        _, ex = _extraction(session, client_id, fields, data=f"b{i}".encode())
        for row in _run(session, ex):
            out = to_out(row)
            texts += [out.model_dump_json(), row.evidence_refs["message"]]
    assert any("Potential reconciliation issue" in t for t in texts)
    for t in texts:
        assert not [p for p in banned if p in t.lower()], t
