"""S2 PR 6 on the sample business, through the API, as the demo does it: the tiles question on the
₹3,600 shop-floor tiles bill, and the learning pair S-212 / T-212."""

# ruff: noqa: F811  (`api` is a fixture imported from the actions tests)

from datetime import date

from sqlmodel import select

from app.db.models import Client, Document, Extraction
from tests.s2_helpers import store_bill
from tests.test_s2_actions import CA, OWNER, act, api, snap  # noqa: F401

TILES_RULE = "Shop-floor tile bills go to Prakash"


def proposal(snapshot, kind, **question):
    found = [
        p
        for p in snapshot["proposals"]
        if p["kind"] == kind
        and all((p.get("question") or {}).get(k) == v for k, v in question.items())
    ]
    return found[-1] if found else None


def use(value):
    return {"type": "capture_corrected", "billId": "sms-007", "field": "use", "value": value}


def rule_lines(snapshot):
    return [i for i in snapshot["feed"] if i["kind"] == "rule_applied"]


# ---------------------------------------------------------------- the tiles


def test_s2_the_tiles_question_is_on_the_3600_bill(api):
    first = snap(api, "2026-12-14")
    asked = proposal(first, "confirm_reading", field="use")
    q = asked["question"]
    assert (q["billId"], q["options"]) == ("sms-007", ["for_sale", "shop_floor"])
    assert "for sale, or for the shop floor" in asked["why"]
    assert first["caFlags"][0]["amount"] == "3600.00"
    assert proposal(first, "remember_rule") is None


def test_s2_shop_floor_holds_the_bill_for_the_ca_and_offers_the_rule(api):
    before = snap(api, "2026-12-14")
    after = act(api, OWNER, "2026-12-14", use("shop_floor"))["snapshot"]
    assert proposal(after, "confirm_reading", field="use")["question"]["answer"] == "shop_floor"
    assert after["month"] == before["month"]  # held before and after: only the CA releases it
    assert [f["id"] for f in after["caFlags"]] == [f["id"] for f in before["caFlags"]]
    assert after["caFlags"][0].get("decision") is None

    offered = proposal(after, "remember_rule")
    assert offered["status"] == "pending" and TILES_RULE in offered["why"]
    [rule] = after["learnedRules"]
    assert (rule["title"], rule["status"], rule["effect"]) == (
        TILES_RULE,
        "proposed",
        "route_to_ca",
    )

    url = "/api/businesses/sri-murugan/figures/2026-11/trace?as_of=2026-12-14"
    trace = api.get(url, headers={"X-Person-Id": OWNER}).text
    assert "Held for the CA's decision" in trace
    spoken = [offered["why"], *(i["summary"] for i in after["feed"]), rule["title"]]
    assert not any("blocked" in text.lower() for text in spoken)


def test_s2_for_sale_offers_nothing_and_leaves_the_cas_question_to_the_ca(api):
    after = act(api, OWNER, "2026-12-14", use("for_sale"))["snapshot"]
    assert proposal(after, "remember_rule") is None and after["learnedRules"] == []
    assert after["caFlags"][0].get("decision") is None


def test_s2_the_tiles_rule_routes_the_next_tile_bill_at_l1_with_undo(session, api):
    act(api, OWNER, "2026-12-14", use("shop_floor"))
    rule_id = snap(api, "2026-12-14")["learnedRules"][0]["id"]
    act(api, OWNER, "2026-12-14", {"type": "rule_accepted", "ruleId": rule_id})

    # the same supplier's next tile bill, arriving in January (synthetic)
    client = session.exec(select(Client)).one()
    original = session.exec(select(Document).where(Document.external_ref == "sms-007")).one()
    fields = dict(
        session.exec(select(Extraction).where(Extraction.document_id == original.id)).one().fields
    )
    fields["invoice_number"] = {**fields["invoice_number"], "value": "HTH-131"}
    # one of the sample's own bills, not a practice upload
    store_bill(session, client, fields, received_on=date(2027, 1, 12), badge="SAMPLE")

    later = snap(api, "2027-01-14")
    [line] = rule_lines(later)
    assert line["level"] == "L1" and line["ruleId"] == rule_id
    assert "HTH-131" in line["summary"] and "CA's decision" in line["summary"]
    assert len(later["caFlags"]) == 2
    why = api.get(f"/api/decisions/{line['decisionId']}", headers={"X-Person-Id": OWNER}).json()
    assert why["ruleRef"].startswith("A rule learned from your answer, v")

    undone = act(api, OWNER, "2027-01-14", {"type": "step_undone", "feedId": line["id"]})
    assert len(undone["snapshot"]["caFlags"]) == 1
    assert rule_lines(undone["snapshot"])[0]["undone"]["by"] == OWNER
    gone = later["caFlags"][1]["id"]
    answer = {"type": "ca_decided", "flagId": gone, "option": "blocked", "note": ""}
    act(api, CA, "2027-01-14", answer, expect=404)


# ---------------------------------------------------------------- the learning pair


def test_s2_demo_confirm_once_then_the_next_bill_matches_by_itself(api):
    first = snap(api, "2026-12-14")
    asked = proposal(first, "confirm_match", billId="sms-008")
    assert "T-212" in asked["why"] and "S-212" in asked["why"]
    confirm = {
        "type": "capture_corrected",
        "billId": "sms-008",
        "field": asked["question"]["field"],
        "value": "same",
    }
    after = act(api, OWNER, "2026-12-14", confirm)["snapshot"]
    offered = proposal(after, "remember_rule")
    assert offered["status"] == "pending"
    assert after["month"] == first["month"]  # nil-rated: no figure moves
    accepted = act(api, OWNER, "2026-12-14", {"type": "proposal_approved",
                                              "proposalId": offered["id"]})  # fmt: skip
    [rule] = accepted["snapshot"]["learnedRules"]
    assert rule["status"] == "active" and rule["acceptedBy"]["by"] == OWNER

    january = snap(api, "2027-01-14")
    [line] = rule_lines(january)
    assert line["level"] == "L1" and line["ruleId"] == rule["id"]
    assert "T-231" in line["summary"] and "S-231" in line["summary"]
    assert proposal(january, "confirm_match", billId="sms-009") is None  # nobody is asked
    why = api.get(f"/api/decisions/{line['decisionId']}", headers={"X-Person-Id": OWNER})
    assert why.status_code == 200, why.text
    assert why.json()["ruleRef"].startswith("A rule learned from your answer, v")

    undone = act(api, OWNER, "2027-01-14", {"type": "step_undone", "feedId": line["id"]})
    assert proposal(undone["snapshot"], "confirm_match", billId="sms-009")["status"] == "pending"
