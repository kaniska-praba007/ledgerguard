"""S3 PR 7a: the Telegram bot, driven through its webhook. Telegram's HTTP is faked; the adapter,
the bot, the actions and the pipeline are the real ones (RQ-17, NS-12, K7).
"""

import itertools
import json
import logging
import re
from datetime import timedelta
from pathlib import Path

import httpx
import pytest
from fastapi.testclient import TestClient
from sqlmodel import select

from app.agents.config import ModelConfig
from app.agents.document import DocumentAgent
from app.agents.llm import RecordedClient
from app.api.story_routes import get_loop_runtime
from app.channels import bot, links
from app.channels.deps import get_reader, get_telegram
from app.channels.telegram import SECRET_HEADER, TelegramAdapter, TelegramConfig
from app.channels.texts import KEYS, LANGUAGES, say
from app.db.models import (
    AgentRun,
    AuditEvent,
    ChannelLink,
    Client,
    Document,
    User,
)
from app.db.session import get_session
from app.main import app
from app.passports.ask import texts
from app.passports.sample import load_sample
from app.ratelimit import limiter
from app.runtime.catch_up import DEMO_MODE_ENV
from app.runtime.local import LocalRuntime
from tests.test_s2_snapshot_matches_mock import PACKS

TOKEN = "123456:TEST-TOKEN-never-logged"
SECRET = "test-webhook-secret"
OWNER, BOOKKEEPER, CA = "ramesh", "lakshmi", "prakash"
JPEG = b"\xff\xd8\xff" + b"synthetic-cement-bill"
FIXTURES = Path(__file__).parent / "fixtures" / "model"
_ids = itertools.count(1000)


class FakeTelegram:
    """Telegram's side of the Bot API."""

    def __init__(self):
        self.sent: list[dict] = []
        self.acknowledged: list[str] = []
        self.files: dict[str, bytes] = {}
        self.calls: list[str] = []
        self.blocked: set[str] = set()

    def __call__(self, request: httpx.Request) -> httpx.Response:
        path = request.url.path
        if path.startswith("/file/"):
            return httpx.Response(200, content=self.files[path.rsplit("/", 1)[1]])
        method = path.rsplit("/", 1)[1]
        self.calls.append(method)
        body = json.loads(request.content)
        if method == "sendMessage":
            if body["chat_id"] in self.blocked:
                return httpx.Response(403, json={"ok": False})
            self.sent.append(body)
            return httpx.Response(200, json={"ok": True, "result": {}})
        if method == "getFile":
            ref = body["file_id"]
            result = {"file_path": ref, "file_size": len(self.files[ref])}
            return httpx.Response(200, json={"ok": True, "result": result})
        self.acknowledged.append(body["callback_query_id"])
        return httpx.Response(200, json={"ok": True, "result": True})


class Chat:
    def __init__(self, api, telegram, chat_id: int):
        self.api, self.telegram, self.id = api, telegram, chat_id

    def post(self, update: dict, secret: str | None = SECRET):
        headers = {SECRET_HEADER: secret} if secret is not None else {}
        return self.api.post("/api/channels/telegram/webhook", json=update, headers=headers)

    def deliver(self, update: dict) -> list[dict]:
        """Send an update; return what the bot sent to this chat because of it."""
        before = len(self.telegram.sent)
        assert self.post(update).status_code == 200
        return [m for m in self.telegram.sent[before:] if m["chat_id"] == str(self.id)]

    def message(self, **content) -> dict:
        return {
            "update_id": next(_ids),
            "message": {"chat": {"id": self.id, "type": "private"}, **content},
        }

    def say(self, text: str) -> list[dict]:
        return self.deliver(self.message(text=text))

    def press(self, button_id: str) -> list[dict]:
        return self.deliver(
            {
                "update_id": next(_ids),
                "callback_query": {
                    "id": f"press-{next(_ids)}",
                    "from": {"id": self.id},
                    "message": {"chat": {"id": self.id, "type": "private"}},
                    "data": button_id,
                },
            }
        )

    def photo(self, data: bytes, reported: int | None = None) -> list[dict]:
        ref = f"file{next(_ids)}"
        self.telegram.files[ref] = data
        size = len(data) if reported is None else reported
        return self.deliver(self.message(photo=[{"file_id": ref, "file_size": size}]))

    def pdf(self, data: bytes, name: str = "bill.pdf") -> list[dict]:
        ref = f"file{next(_ids)}"
        self.telegram.files[ref] = data
        document = {"file_id": ref, "file_size": len(data), "file_name": name}
        return self.deliver(self.message(document=document))

    def link(self, person: str, lang: str = "en") -> list[dict]:
        headers = {"X-Person-Id": person}
        assert (
            self.api.put("/api/me/prefs", json={"lang": lang}, headers=headers).status_code == 200
        )
        made = self.api.post("/api/me/channels/telegram/link", headers=headers)
        assert made.status_code == 200, made.text
        return self.say(f"/start {made.json()['code']}")


def text_of(messages: list[dict]) -> str:
    return "\n".join(m["text"] for m in messages)


def buttons(message: dict) -> dict[str, str]:
    rows = message.get("reply_markup", {}).get("inline_keyboard", [])
    return {b["text"]: b["callback_data"] for row in rows for b in row}


def card(messages: list[dict], *containing: str) -> dict:
    return next(m for m in messages if all(c in m["text"] for c in containing))


@pytest.fixture
def telegram():
    return FakeTelegram()


@pytest.fixture
def reader():
    return {"runtime": None}


@pytest.fixture
def api(session, monkeypatch, telegram, reader):
    monkeypatch.setenv(DEMO_MODE_ENV, "1")
    monkeypatch.setattr(bot, "PUSH_GAP_SECONDS", 0)
    limiter.reset()
    load_sample(session, PACKS)
    session.commit()
    adapter = TelegramAdapter(
        TelegramConfig(TOKEN, SECRET, "KaavalTestBot"),
        httpx.Client(transport=httpx.MockTransport(telegram)),
    )
    app.dependency_overrides[get_session] = lambda: session
    app.dependency_overrides[get_loop_runtime] = lambda: LocalRuntime()
    app.dependency_overrides[get_telegram] = lambda: adapter
    app.dependency_overrides[get_reader] = lambda: reader["runtime"]
    yield TestClient(app)
    app.dependency_overrides.clear()
    limiter.reset()


@pytest.fixture
def owner(api, telegram):
    chat = Chat(api, telegram, 111)
    chat.link(OWNER)
    return chat


@pytest.fixture
def bookkeeper(api, telegram):
    chat = Chat(api, telegram, 222)
    chat.link(BOOKKEEPER)
    return chat


def web(api, day: str, who: str = OWNER) -> dict:
    """The web demo stepping to a date, which is what runs the agents' steps."""
    response = api.get(
        f"/api/businesses/sri-murugan/snapshot?as_of={day}", headers={"X-Person-Id": who}
    )
    assert response.status_code == 200, response.text
    return response.json()


def recorded(session) -> list[dict]:
    session.expire_all()
    stmt = select(AuditEvent).where(AuditEvent.event_type == "ACTION_RECORDED")
    return [e.payload for e in session.exec(stmt.order_by(AuditEvent.id))]


# ---------------------------------------------------------------- the webhook


@pytest.mark.parametrize("secret", [None, "", "wrong-secret", SECRET + "x"])
def test_s3_telegram_a_wrong_or_missing_secret_is_401_and_nothing_happens(api, telegram, secret):
    chat = Chat(api, telegram, 111)
    assert chat.post(chat.message(text="/numbers"), secret=secret).status_code == 401
    assert telegram.calls == []


def test_s3_telegram_off_until_configured(api, telegram):
    app.dependency_overrides[get_telegram] = lambda: None
    chat = Chat(api, telegram, 111)
    assert chat.post(chat.message(text="/numbers")).status_code == 503
    headers = {"X-Person-Id": OWNER}
    assert api.get("/api/me/channels", headers=headers).json() == {"available": [], "linked": []}
    assert api.post("/api/me/channels/telegram/link", headers=headers).status_code == 503


def test_s3_telegram_a_redelivered_update_does_nothing(owner):
    update = owner.message(text="/numbers")
    assert owner.deliver(update)
    assert owner.deliver(update) == []


def test_s3_telegram_group_chats_are_ignored(api, telegram):
    chat = Chat(api, telegram, 111)
    update = {"update_id": 1, "message": {"chat": {"id": -5, "type": "group"}, "text": "/numbers"}}
    assert chat.post(update).status_code == 200
    assert telegram.calls == []


# ---------------------------------------------------------------- linking


def test_s3_telegram_linking_with_a_one_time_code(api, telegram):
    headers = {"X-Person-Id": OWNER}
    made = api.post("/api/me/channels/telegram/link", headers=headers).json()
    assert made["deepLink"] == f"https://t.me/KaavalTestBot?start={made['code']}"
    first, second = Chat(api, telegram, 111), Chat(api, telegram, 222)
    assert "Sri Murugan" in text_of(first.say(f"/start {made['code']}"))
    assert say("en", "bad_code") in text_of(second.say(f"/start {made['code']}"))  # used
    assert say("en", "link_first") in text_of(second.say("/numbers"))
    mine = api.get("/api/me/channels", headers=headers).json()
    assert [c["channel"] for c in mine["linked"]] == ["telegram"]


def test_s3_telegram_an_expired_code_does_not_link(api, telegram, monkeypatch):
    monkeypatch.setenv("CHANNEL_LINK_TTL_MIN", "-1")
    chat = Chat(api, telegram, 111)
    assert say("en", "bad_code") in text_of(chat.link(OWNER))


@pytest.mark.parametrize("words", ["/numbers", "/needs", "/bills", "/day 14 Dec", "hello"])
def test_s3_telegram_an_unlinked_chat_learns_nothing(api, telegram, words):
    replies = Chat(api, telegram, 999).say(words)
    assert [m["text"] for m in replies] == [say("en", "link_first")]


def test_s3_telegram_a_chat_can_never_reach_a_real_business(session, api, telegram):
    real = Client(name="A real business", slug="real-co")
    session.add(real)
    session.commit()
    session.add(User(client_id=real.id, name="Real Owner", role="OWNER", slug="real-owner"))
    session.commit()
    chat = Chat(api, telegram, 333)
    # no code can be made for them: the web sign-in refuses
    made = api.post("/api/me/channels/telegram/link", headers={"X-Person-Id": "real-owner"})
    assert made.status_code == 401
    # and even a code or a link row that names them gets nowhere
    code, _ = links.new_code(session, "telegram", "real-co", "real-owner", timedelta(minutes=5))
    session.commit()
    assert say("en", "bad_code") in text_of(chat.say(f"/start {code}"))
    session.add(
        ChannelLink(
            channel="telegram",
            chat_id="333",
            business_id="real-co",
            person_id="real-owner",
            event="linked",
        )
    )
    session.commit()
    for words in ("/numbers", "/needs", "/bills"):
        assert text_of(chat.say(words)) == say("en", "link_first")
    assert text_of(chat.photo(JPEG)) == say("en", "link_first")
    assert session.exec(select(Document).where(Document.client_id == real.id)).all() == []


def test_s3_telegram_stop_unlinks_and_nothing_more_is_pushed(api, owner, telegram):
    assert say("en", "unlinked") in text_of(owner.say("/stop"))
    before = len(telegram.sent)
    web(api, "2026-12-14")
    assert len(telegram.sent) == before
    assert say("en", "link_first") in text_of(owner.say("/numbers"))


def test_s3_telegram_the_web_can_unlink(api, owner):
    headers = {"X-Person-Id": OWNER}
    assert api.delete("/api/me/channels/telegram", headers=headers).json()["linked"] == []
    assert say("en", "link_first") in text_of(owner.say("/numbers"))


def test_s3_telegram_the_link_survives_a_demo_reset(api, owner):
    reset = api.post("/api/businesses/sri-murugan/demo/reset", headers={"X-Person-Id": OWNER})
    assert reset.status_code == 200, reset.text
    reply = text_of(owner.say("/numbers"))  # a reset also puts the person's language back
    assert "Sri Murugan" in reply and "₹" in reply


# ---------------------------------------------------------------- reading


def test_s3_telegram_the_four_numbers_for_this_chats_date(api, owner):
    web(api, "2026-12-14")
    owner.say("/day 14 Dec")
    reply = text_of(owner.say("/numbers"))
    for figure in ("₹90,600", "₹59,000", "₹9,000", "₹31,600"):
        assert figure in reply
    assert "14 Dec 2026" in reply and "sample data" in reply


def runs_of(session) -> int:
    session.expire_all()
    return len(session.exec(select(AgentRun)).all())


def test_s3_telegram_a_read_runs_what_is_due_once_then_replays(session, api, owner, bookkeeper):
    owner.say("/day 9 Dec")
    assert runs_of(session) == 0  # choosing a date runs nothing
    reply = text_of(owner.say("/numbers"))
    ran = runs_of(session)
    assert ran and say("en", "not_run") not in reply
    owner.say("/needs")
    web(api, "2026-12-09")  # the web sees the same steps, and none runs again
    assert runs_of(session) == ran
    assert "9 Dec 2026" not in text_of(bookkeeper.say("/day 8 Dec"))  # a date is per chat


def test_s3_telegram_over_the_rate_limit_nothing_runs(session, api, owner, monkeypatch):
    monkeypatch.setenv("RATE_LIMIT_PROCESS_PER_HOUR", "1")
    owner.say("/day 14 Jan")
    reply = text_of(owner.say("/numbers"))
    assert say("en", "not_run") in reply and runs_of(session) == 0


def test_s3_telegram_without_demo_mode_a_read_runs_nothing(session, api, owner, monkeypatch):
    monkeypatch.delenv(DEMO_MODE_ENV)
    owner.say("/numbers")
    assert runs_of(session) == 0


def test_s3_telegram_the_whole_chase_on_the_9th(session, api, owner):
    """From a cold start: no web read first. /needs, approve, send."""
    owner.say("/day 9 Dec")
    chase = card(owner.say("/needs"), say("en", "send_chase"), "0457")
    assert {say("en", "approve"), say("en", "skip")} <= set(buttons(chase))

    replies = owner.press(buttons(chase)[say("en", "approve")])
    assert "Recorded: Ramesh, 9 Dec 2026 at " in text_of(replies)
    approved = recorded(session)[-1]
    assert (approved["type"], approved["by"], approved["on"]) == (
        "proposal_approved",
        OWNER,
        "2026-12-09",
    )
    assert approved["time"]

    to_send = card(replies, say("en", "send_it"), "https://wa.me/?text=")
    assert "0457" in to_send["text"]
    done = text_of(owner.press(buttons(to_send)[say("en", "i_sent_it")]))
    assert "Recorded: Ramesh" in done
    assert [r["type"] for r in recorded(session)[-2:]] == ["message_opened", "message_sent"]
    assert {r["by"] for r in recorded(session)[-2:]} == {OWNER}


def test_s3_telegram_why_a_bill_number_without_needs_first(owner):
    owner.say("/day 9 Dec")
    reply = text_of(owner.say("/why 0457"))
    assert "0457" in reply and say("en", "why_usage") not in reply
    assert say("en", "why_usage") in text_of(owner.say("/why 9999"))


def test_s3_telegram_day_refuses_a_date_outside_the_data(owner):
    assert "/day 14 Dec" in text_of(owner.say("/day 1 Mar"))


def test_s3_telegram_bills(api, owner):
    web(api, "2026-12-14")
    owner.say("/day 14 Dec")
    reply = text_of(owner.say("/bills"))
    assert "⚠" in reply and "₹" in reply


# ---------------------------------------------------------------- deciding


def test_s3_telegram_approving_records_who_and_when(session, api, owner):
    web(api, "2026-12-09")
    owner.say("/day 9 Dec")
    listed = owner.say("/needs")
    chase = next(m for m in listed if say("en", "send_chase") in m["text"])
    approve = buttons(chase)[say("en", "approve")]
    reply = text_of(owner.press(approve))
    assert "Recorded: Ramesh" in reply and "9 Dec 2026" in reply
    last = recorded(session)[-1]
    assert (last["type"], last["by"], last["on"]) == ("proposal_approved", OWNER, "2026-12-09")
    assert last["time"]
    assert len(owner.telegram.acknowledged) == 1
    count = len(recorded(session))
    assert say("en", "gone") in text_of(owner.press(approve))  # a second tap
    assert len(recorded(session)) == count


def test_s3_telegram_why(api, owner):
    web(api, "2026-12-09")
    owner.say("/day 9 Dec")
    listed = owner.say("/needs")
    chase = next(m for m in listed if say("en", "send_chase") in m["text"])
    by_button = text_of(owner.press(buttons(chase)[say("en", "why")]))
    assert by_button
    number = chase["text"].split(".", 1)[0]
    assert text_of(owner.say(f"/why {number}")) == by_button
    assert say("en", "why_usage") in text_of(owner.say("/why 99"))


def test_s3_telegram_why_cites_the_rule_that_decided_and_says_it_plainly(owner):
    owner.say("/day 9 Dec")
    missing = text_of(owner.say("/why 0457"))
    assert "has not added bill 0457 to their GST filing yet." in missing
    assert "If they add it by 11 Dec 2026, the ₹9,000 credit should show on 14 Dec 2026" in missing
    assert "you would pay ₹9,000 less" in missing
    assert "Rule: GST filing dates (" in missing and "matching limits" not in missing
    rate = text_of(owner.say("/why A-045"))
    assert "charges 28% tax on HSN 2523, but the rate list shows 18%" in rate
    assert "Rule: GST rate list (" in rate and "matching limits" not in rate
    for reply in (missing, rate):  # no line is a bare amount
        assert not [line for line in reply.splitlines() if re.fullmatch(r"₹[\d,.]+", line)]


@pytest.mark.parametrize("lang", ["ta", "kn", "hi"])
def test_s3_telegram_why_in_other_languages_is_the_template(api, telegram, lang):
    chat = Chat(api, telegram, 333)
    chat.link(OWNER, lang)
    chat.say("/day 9 Dec")
    for number in ("0457", "A-045"):
        reply = text_of(chat.say(f"/why {number}"))
        assert number in reply and ", v" in reply and "has not" not in reply
        assert "gst." not in reply


def test_s3_telegram_every_card_on_the_14th_can_say_why(owner):
    owner.say("/day 14 Dec")
    cards = [m for m in owner.say("/needs") if say("en", "why") in buttons(m)]
    assert cards
    for item in cards:
        reply = text_of(owner.press(buttons(item)[say("en", "why")]))
        assert reply and say("en", "failed") not in reply


def test_s3_telegram_a_draft_in_the_suppliers_language_says_what_it_means(owner):
    owner.say("/day 9 Dec")
    chase = card(owner.say("/needs"), say("en", "send_chase"), "0457")
    meaning = "What it says: asks Nandi Paint Distributors to add bill 0457 (₹59,000)"
    assert meaning in chase["text"] and "by 11 Dec 2026." in chase["text"]
    assert "Nandi Paint Distributors' filing" in chase["text"]
    replies = owner.press(buttons(chase)[say("en", "approve")])
    assert meaning in card(replies, say("en", "send_it"))["text"]  # again before sending
    assert "more waiting: /needs" in replies[-1]["text"]
    assert len(replies) == 3  # recorded, the message to send, the count


def test_s3_telegram_a_button_works_only_for_the_chat_it_was_sent_to(
    session, api, owner, bookkeeper
):
    web(api, "2026-12-09")
    owner.say("/day 9 Dec")
    chase = next(m for m in owner.say("/needs") if say("en", "send_chase") in m["text"])
    approve = buttons(chase)[say("en", "approve")]
    count = len(recorded(session))
    assert say("en", "gone") in text_of(bookkeeper.press(approve))
    assert say("en", "gone") in text_of(owner.press("made-up-id"))
    assert len(recorded(session)) == count


def test_s3_telegram_each_person_is_offered_only_what_their_role_may_decide(api, owner, bookkeeper):
    web(api, "2026-12-09")
    for chat in (owner, bookkeeper):
        chat.say("/day 9 Dec")
    assert say("en", "send_chase") in text_of(owner.say("/needs"))
    assert say("en", "send_chase") not in text_of(bookkeeper.say("/needs"))
    assert say("en", "q_gstin") in text_of(bookkeeper.say("/needs"))


def test_s3_telegram_the_role_is_checked_again_when_pressing(session, api, owner):
    web(api, "2026-12-09")
    owner.say("/day 9 Dec")
    chase = next(m for m in owner.say("/needs") if say("en", "send_chase") in m["text"])
    user = session.exec(select(User).where(User.slug == OWNER)).one()
    user.role = "STAFF"
    session.add(user)
    session.commit()
    count = len(recorded(session))
    assert "Not done" in text_of(owner.press(buttons(chase)[say("en", "approve")]))
    assert len(recorded(session)) == count


def test_s3_telegram_answering_a_question_and_the_rule_it_offers(session, api, owner):
    web(api, "2026-12-14")
    owner.say("/day 14 Dec")
    tiles = card(owner.say("/needs"), say("en", "q_use"))
    replies = owner.press(buttons(tiles)[say("en", "a_shop_floor")])
    assert "Recorded: Ramesh" in text_of(replies)
    assert "more waiting: /needs" in text_of(replies)  # a count, not the list again
    assert len(replies) == 2
    assert say("en", "remember_rule") in text_of(owner.say("/needs"))
    assert recorded(session)[-1]["data"]["value"] == "shop_floor"


@pytest.mark.parametrize("answer", ["for_sale", "shop_floor"])
def test_s3_telegram_the_tiles_question_buttons(session, owner, answer):
    owner.say("/day 14 Dec")
    tiles = card(owner.say("/needs"), say("en", "q_use"))
    offered = buttons(tiles)
    assert {say("en", "a_for_sale"), say("en", "a_shop_floor")} <= set(offered)
    assert "Recorded: Ramesh" in text_of(owner.press(offered[say("en", f"a_{answer}")]))
    last = recorded(session)[-1]
    assert (last["type"], last["by"], last["data"]["value"]) == ("capture_corrected", OWNER, answer)


@pytest.mark.parametrize("answer", ["same", "different"])
def test_s3_telegram_the_match_question_buttons(session, owner, answer):
    owner.say("/day 14 Dec")
    question = card(owner.say("/needs"), say("en", "confirm_match"))
    offered = buttons(question)
    assert {say("en", "a_same"), say("en", "a_different")} <= set(offered)
    press = offered[say("en", f"a_{answer}")]
    assert "Recorded: Ramesh" in text_of(owner.press(press))
    assert recorded(session)[-1]["data"]["value"] == answer
    assert say("en", "gone") in text_of(owner.press(press))  # answered already


# ---------------------------------------------------------------- pushed reminders


def test_s3_telegram_reminders_are_pushed_once_to_whoever_must_act(
    api, owner, bookkeeper, telegram
):
    before = len(telegram.sent)
    web(api, "2026-12-09")
    pushed = telegram.sent[before:]
    to_owner = text_of([m for m in pushed if m["chat_id"] == "111"])
    to_bookkeeper = text_of([m for m in pushed if m["chat_id"] == "222"])
    assert say("en", "send_chase") in to_owner and say("en", "send_chase") not in to_bookkeeper
    assert say("en", "q_gstin") in to_bookkeeper
    after = len(telegram.sent)
    web(api, "2026-12-09")
    assert len(telegram.sent) == after


def test_s3_telegram_a_blocked_bot_is_unlinked(session, api, owner, telegram):
    telegram.blocked.add("111")
    web(api, "2026-12-09")
    session.expire_all()
    assert links.current(session, "telegram", "111") is None


# ---------------------------------------------------------------- languages


@pytest.mark.parametrize("lang", list(LANGUAGES))
def test_s3_telegram_replies_in_the_persons_language(api, telegram, lang):
    chat = Chat(api, telegram, 111)
    chat.link(OWNER, lang)
    web(api, "2026-12-14")
    chat.say("/day 14 Dec")
    reply = text_of(chat.say("/numbers"))
    assert say(lang, "basis_final") in reply and "₹31,600" in reply


def test_s3_telegram_changing_the_language(owner):
    [asked] = owner.say("/lang")
    replies = owner.press(buttons(asked)["தமிழ்"])
    assert text_of(replies) == say("ta", "lang_set")
    assert text_of(owner.say("hello")) == say("ta", "help")


def test_s3_telegram_no_reply_states_credit_eligibility():
    values = dict.fromkeys(
        "name business date reason rule count number supplier total period collected credit "
        "stuck pay_by to_pay basis first last time tax passed what".split(),
        "x",
    )
    for key in KEYS:
        assert "eligib" not in say("en", key, **values).lower()


# ---------------------------------------------------------------- bills sent in


def uploaded(session) -> list[Document]:
    session.expire_all()
    return list(session.exec(select(Document).where(Document.channel == "telegram")))


def test_s3_telegram_a_photo_is_stored_as_the_persons_upload(session, owner):
    reply = text_of(owner.photo(JPEG))
    assert say("en", "read_later") in reply  # no model is set up in this test
    [doc] = uploaded(session)
    assert doc.mime == "image/jpeg" and doc.content == JPEG
    assert session.get(User, doc.uploaded_by).slug == OWNER
    assert say("en", "duplicate") in text_of(owner.photo(JPEG))
    assert len(uploaded(session)) == 1


def test_s3_telegram_a_photo_goes_through_the_same_reading_pipeline(session, api, owner, reader):
    recorded_model = RecordedClient.from_file(FIXTURES / "cement_nov_intra.json")
    config = ModelConfig(extract="gemini-3.8-flash", escalate="gemini-escalate-test")
    reader["runtime"] = LocalRuntime(DocumentAgent(recorded_model, config))
    reply = text_of(owner.photo(JPEG))
    assert "Bill INV-1001" in reply and "₹" in reply
    [doc] = uploaded(session)
    web(api, "2026-12-14")  # the screens still open with the new bill there


@pytest.mark.parametrize("kind", ["photo", "pdf"])
def test_s3_telegram_upload_a_photo_or_a_pdf_to_a_read_bill(session, owner, reader, kind):
    """The whole flow: received, stored as the person's own upload, read, and listed."""
    recorded_model = RecordedClient.from_file(FIXTURES / "cement_nov_intra.json")
    config = ModelConfig(extract="gemini-3.8-flash", escalate="gemini-escalate-test")
    reader["runtime"] = LocalRuntime(DocumentAgent(recorded_model, config))
    data = JPEG if kind == "photo" else b"%PDF-1.4\n% synthetic-cement-bill\n%%EOF"
    replies = owner.photo(data) if kind == "photo" else owner.pdf(data)
    assert replies[0]["text"] == say("en", "got_file")
    result = replies[1]["text"]
    assert "Bill INV-1001 from Sample Traders" in result
    assert "Date: 10 Nov 2025 · Total: ₹" in result and "Tax: ₹" in result
    assert "• the rate charged differs from the rate list" in result
    assert "Send /why INV-1001" in result and "in the app" not in result
    assert result.endswith("Practice upload: read and checked, not added to Sri Murugan's numbers.")
    why = text_of(owner.say("/why INV-1001"))
    assert "the rate charged differs from the rate list" in why
    assert "Rule: GST rate list (" in why
    [doc] = uploaded(session)
    assert doc.mime == ("image/jpeg" if kind == "photo" else "application/pdf")
    assert doc.content == data and session.get(User, doc.uploaded_by).slug == OWNER


def test_s3_telegram_upload_a_clean_bill_then_the_same_bill_again(session, owner, reader):
    recorded_model = RecordedClient.from_file(FIXTURES / "recorded" / "d1-001.json")
    config = ModelConfig(extract="gemini-3.8-flash", escalate="gemini-escalate-test")
    reader["runtime"] = LocalRuntime(DocumentAgent(recorded_model, config))
    first = owner.photo(JPEG)[-1]["text"]
    assert "✅ All 6 checks passed." in first and "Orchid Agencies" in first
    assert "/why" not in first
    same_file = text_of(owner.photo(JPEG))
    assert say("en", "duplicate") in same_file and "Orchid Agencies" in same_file
    assert len(uploaded(session)) == 1
    another_photo = owner.photo(JPEG + b"again")[-1]["text"]
    assert "• DUPLICATE: a bill from this supplier with this number" in another_photo


@pytest.mark.parametrize(
    ("data", "reported", "key"),
    [
        (JPEG, 6 * 1024 * 1024, "too_big"),  # refused before downloading
        (b"\xff\xd8\xff" + b"0" * (5 * 1024 * 1024), 10, "too_big"),  # the size was not true
        (b"MZ not a picture", None, "wrong_type"),
    ],
)
def test_s3_telegram_uploads_are_checked(session, owner, data, reported, key):
    assert say("en", key) in text_of(owner.photo(data, reported))
    assert uploaded(session) == []


def test_s3_telegram_uploads_are_rate_limited(session, owner, monkeypatch):
    monkeypatch.setenv("RATE_LIMIT_UPLOADS_PER_HOUR", "1")
    owner.photo(JPEG)
    assert say("en", "slow_down") in text_of(owner.photo(JPEG + b"2"))
    assert len(uploaded(session)) == 1


# ---------------------------------------------------------------- secrets


def test_s3_telegram_logs_hold_no_token_text_or_file_content(api, owner, caplog):
    caplog.set_level(logging.DEBUG)
    owner.say("my private words about money")
    owner.say("/numbers")
    owner.photo(JPEG)
    logged = caplog.text
    assert "api.telegram.org" in logged  # the HTTP library did log its requests
    for secret in (TOKEN, SECRET, "private words", "synthetic-cement-bill"):
        assert secret not in logged


def test_s3_telegram_a_failure_is_logged_without_content(api, owner, caplog, monkeypatch):
    def broken(*args, **kwargs):
        raise ValueError("my private words")

    monkeypatch.setattr(bot.Bot, "_numbers", broken)
    assert say("en", "failed") in text_of(owner.say("/numbers"))
    assert "private words" not in caplog.text and "ValueError" in caplog.text


def test_s3_ask_on_telegram_answers_from_the_records_and_refuses_eligibility(owner):
    owner.say("/day 9 Dec")
    reply = text_of(owner.say("/ask how much tax do I have to pay?"))
    assert say("en", "from_records") in reply and "₹" in reply
    assert say("en", "ai_written") not in reply  # no model is set up in this test
    refused = text_of(owner.say("/ask can I claim ITC on bill 0457?"))
    assert texts()["en"]["refusal"]["itc_eligibility"] in refused
    assert say("en", "from_records") not in refused
    assert say("en", "ask_usage") in text_of(owner.say("/ask"))
