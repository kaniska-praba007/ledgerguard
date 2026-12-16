"""What happens when a linked person writes to Kaaval, and what Kaaval pushes to them.

Everything goes through the services the web uses: the snapshot for reading, `actions.perform`
for anything a person decides (so the approver matrix, the recorded who-and-when and the audit
chain are the same), and the web upload's own storage and pipeline for bills. A read runs the
agent steps due by its date exactly as the web's snapshot read does (sample businesses in
DEMO_MODE only, each step once, the same rate limit).

Nothing here logs message text, file contents or tokens.
"""

import logging
import re
import secrets
import time
from collections.abc import Callable
from dataclasses import dataclass
from datetime import date, datetime
from urllib.parse import quote

from fastapi import HTTPException
from pydantic import TypeAdapter
from sqlalchemy import Engine
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm.exc import StaleDataError
from sqlmodel import Session

from app import processing
from app.agents.budget import AgentSettings
from app.agents.loop import due_runs, has_run
from app.agents.metering import paused_reason
from app.agents.month_steps import inr
from app.api.models import story as m
from app.api.routes import IST
from app.channels import links
from app.channels.bill_checks import latest_extraction, result_text, why_text
from app.channels.lines import localize
from app.channels.port import (
    Button,
    ChannelAdapter,
    InboundEvent,
    OutboundMessage,
    SendFailed,
    Unreachable,
)
from app.channels.texts import LANGUAGES, say
from app.channels.voice import (
    MAX_VOICE_BYTES,
    MAX_VOICE_SECONDS,
    SpeechFailed,
    SpeechProvider,
)
from app.dates import day_text as nice
from app.db.enums import ActorType, ProcessingStatus
from app.db.models import (
    ChannelButton,
    ChannelChat,
    ChannelOutbox,
    ChannelUpdate,
    Client,
    Document,
)
from app.passports import practice
from app.passports.actions import Doer, Refused, perform
from app.passports.ask import answer, texts
from app.passports.month import data_window
from app.passports.people import choose_language, chosen_language
from app.passports.snapshot import NoData, build_snapshot, business_id
from app.passports.why import card_event, decision_view
from app.ratelimit import ASKS, PROCESSING, UPLOADS, limiter
from app.rules.base import money_of
from app.rules.packs import PackRegistry
from app.runtime.catch_up import demo_mode
from app.runtime.demo_steps import catch_up
from app.runtime.port import AgentRuntime
from app.storage import MAX_UPLOAD_BYTES, FileTooLarge
from app.uploads import store_upload

log = logging.getLogger(__name__)

ACTIONS = TypeAdapter(m.Action)
MAX_LISTED = 8
MAX_PUSHED = 5
MAX_BILLS = 10
MAX_FACTS = 8
MAX_QUESTION = 500
PUSH_GAP_SECONDS = 1.0  # Telegram asks for about one message a second to a chat

_VOICE_ACTION_WORDS = re.compile(
    r"(?:\b(?:approve|send it|skip|reject|didn'?t buy|i paid|mark paid|for sale|shop floor|"
    r"kalisu|tagondilla|bhej do|pannu|vaangala|katti|bhar diya)\b|அனுப்ப|ஒப்புதல்|வாங்கல|"
    r"ಕಳುಹಿಸು|ಅನುಮೋದಿಸಿ|ಖರೀದಿಸಿಲ್ಲ|भेज दो|मंज़ूरी|नहीं खरीदा)",
    re.I,
)
_VOICE_WHY_CMD = re.compile(r"^\s*/?why\s+([a-z0-9-]+)\s*$", re.I)
_VOICE_NUMBERS_CMD = re.compile(r"^(?:show\s+)?(?:my\s+)?numbers\b")
_VOICE_NEEDS_CMD = re.compile(r"^(?:what\s+needs\s+me|show\s+needs)\b")
MAGIC = (
    (b"\xff\xd8\xff", "image/jpeg"),
    (b"\x89PNG\r\n\x1a\n", "image/png"),
    (b"%PDF-", "application/pdf"),
)


def sniff(data: bytes) -> str | None:
    """The type from the first bytes, never from the file's name."""
    return next((mime for magic, mime in MAGIC if data.startswith(magic)), None)


def amount(value: str) -> str:
    return inr(money_of({"value": value}))


def parse_day(text: str, first: date, last: date) -> date | None:
    """ "2026-12-14", "14 Dec" or "14 Jan": the year is whichever falls inside the data."""
    try:
        day = date.fromisoformat(text)
        return day if first <= day <= last else None
    except ValueError:
        pass
    for year in range(first.year, last.year + 1):
        for layout in ("%d %b %Y", "%d %B %Y", "%d-%m %Y", "%d/%m %Y"):
            try:
                day = datetime.strptime(f"{text} {year}", layout).date()
            except ValueError:
                continue
            if first <= day <= last:
                return day
    return None


@dataclass
class Bot:
    session: Session
    adapter: ChannelAdapter
    packs: PackRegistry
    runtime: AgentRuntime  # for "Why?" and the follow-ups an action causes
    reader: Callable[[], AgentRuntime | None]  # reads bills; None: no model is set up
    pause: Callable[[float], None] = time.sleep
    speech: SpeechProvider | None = None

    @property
    def channel(self) -> str:
        return self.adapter.name

    def send(self, chat_id: str, text: str, buttons: tuple = ()) -> None:
        self.adapter.send(chat_id, OutboundMessage(text, buttons))

    # ---------- coming in ----------

    def handle(self, event: InboundEvent) -> None:
        self.session.add(ChannelUpdate(channel=self.channel, update_id=event.update_id))
        try:
            self.session.commit()
        except IntegrityError:  # delivered again
            self.session.rollback()
            return
        if event.kind == "button":
            self.adapter.acknowledge(event.press_id)
        if event.kind == "command" and event.command == "start" and event.args:
            self._start(event.chat_id, event.args)
            return
        who = links.identity(self.session, self.channel, event.chat_id)
        if who is None:  # an unlinked chat learns nothing and can do nothing
            self.send(event.chat_id, say("en", "link_first"))
            return
        lang = chat_language(self.session, who.user)
        if event.kind == "button":
            self._press(who, lang, event.button)
        elif event.kind == "file":
            self._file(who, lang, event)
        elif event.kind == "voice":
            self._voice(who, lang, event)
        elif event.kind == "command":
            handler = {
                "numbers": self._numbers,
                "needs": self._needs,
                "bills": self._bills,
                "why": self._why_command,
                "ask": self._ask,
                "lang": self._lang,
                "day": self._day_command,
                "stop": self._stop,
            }.get(event.command)
            if handler:
                handler(who, lang, event.args)
            else:
                self.send(who.chat_id, say(lang, "help"))
        else:
            self.send(who.chat_id, say(lang, "help"))

    def _start(self, chat_id: str, code: str) -> None:
        who = links.redeem(self.session, self.channel, code, chat_id)
        if who is None:
            self.send(chat_id, say("en", "bad_code"))
            return
        lang = chat_language(self.session, who.user)
        hello = say(lang, "linked", name=who.user.name, business=who.client.name)
        self.send(chat_id, f"{hello}\n\n{say(lang, 'help')}")

    def _stop(self, who: links.Identity, lang: str, args: str) -> None:
        links.unlink(self.session, self.channel, who.chat_id)
        self.send(who.chat_id, say(lang, "unlinked"))

    # ---------- the chat's date ----------

    def _chat(self, chat_id: str) -> ChannelChat:
        chat = self.session.get(ChannelChat, (self.channel, chat_id))
        if chat is None:
            chat = ChannelChat(channel=self.channel, chat_id=chat_id)
            self.session.add(chat)
        return chat

    def day_of(self, who: links.Identity) -> date:
        """This chat's date: the one chosen with /day, else today, inside the data."""
        window = data_window(self.session, who.client.id)
        if window is None:
            raise NoData("no data")
        chat = self.session.get(ChannelChat, (self.channel, who.chat_id))
        day = (chat.demo_day if chat and demo_mode() else None) or datetime.now(IST).date()
        return min(max(day, window[0]), window[1])

    def _day_command(self, who: links.Identity, lang: str, args: str) -> None:
        window = data_window(self.session, who.client.id)
        if window is None or not demo_mode():
            self.send(who.chat_id, say(lang, "no_data"))
            return
        first, last = window
        back = args.lower() == "today"
        day = None if back else parse_day(args, first, last)
        if day is None and not back:
            self.send(who.chat_id, say(lang, "day_usage", first=nice(first), last=nice(last)))
            return
        self._chat(who.chat_id).demo_day = day
        self.session.commit()
        shown = self.day_of(who)
        self.send(who.chat_id, say(lang, "day_set", date=nice(shown)))

    def _view(self, who: links.Identity, lang: str) -> tuple[m.StorySnapshot, str] | None:
        """The snapshot for this chat's date, and the heading that says what it is."""
        try:
            day = self.day_of(who)
            self._catch_up(who, day)
            snapshot = build_snapshot(self.session, who.client, day, self.packs)
        except NoData:
            self.send(who.chat_id, say(lang, "no_data"))
            return None
        heading = say(lang, "header", business=who.client.name, date=nice(snapshot.as_of))
        if any(
            not has_run(self.session, who.client.id, due, day)
            for due in due_runs(self.session, who.client, day, self.packs)
        ):
            heading = f"{heading}\n{say(lang, 'not_run')}"
        return snapshot, heading

    def _catch_up(self, who: links.Identity, day: date) -> None:
        """Run what is due by this chat's date, as a web read of that date would. Over the
        hourly limit nothing runs, and the heading says the checks have not run."""
        client_id, chat_id = who.client.id, who.chat_id
        person = f"person:{who.business_id}:{who.person_id}"
        try:
            ran = catch_up(
                None, self.session, who.client, day, self.packs, self.runtime, who=person
            )
        except HTTPException:
            return
        if ran:  # tell the others who now have something to do
            self.push(client_id, day, skip=chat_id)

    # ---------- reading ----------

    def _numbers(self, who: links.Identity, lang: str, args: str) -> None:
        if (view := self._view(who, lang)) is None:
            return
        snapshot, heading = view
        month = snapshot.month
        basis = "basis_final" if month.basis == "final_2b" else "basis_estimate"
        body = say(
            lang,
            "numbers",
            period=month.period,
            collected=amount(month.tax_collected),
            credit=amount(month.credit_confirmed),
            stuck=amount(month.stuck),
            pay_by=nice(month.pay_by),
            to_pay=amount(month.to_pay),
            basis=say(lang, basis),
        )
        self.send(who.chat_id, f"{heading}\n\n{body}")

    def _bills(self, who: links.Identity, lang: str, args: str) -> None:
        if (view := self._view(who, lang)) is None:
            return
        snapshot, heading = view
        names = {s.id: s.name for s in snapshot.suppliers}
        flagged = {getattr(c, "bill_id", None) for c in snapshot.cases}
        flagged |= {getattr(f, "bill_id", None) for f in snapshot.ca_flags if not f.decision}
        recent = sorted(snapshot.bills, key=lambda b: (b.invoice_date, b.id), reverse=True)
        lines = [
            f"• {b.invoice_number} · {names.get(b.supplier_id, b.supplier_id)} · {amount(b.total)}"
            + (f" · ⚠ {say(lang, 'attention')}" if b.id in flagged else "")
            for b in recent[:MAX_BILLS]
        ]
        body = "\n".join([say(lang, "bills"), *lines]) if lines else say(lang, "no_bills")
        self.send(who.chat_id, f"{heading}\n\n{body}")

    def _mine(self, who: links.Identity, snapshot: m.StorySnapshot) -> list[m.Proposal]:
        role = next((p.role for p in snapshot.people if p.id == who.person_id), None)
        return [p for p in snapshot.proposals if p.status == "pending" and role in p.approver_roles]

    def _facts(self, snapshot: m.StorySnapshot, p: m.Proposal) -> str:
        """Supplier, bill number and amount, taken from the records."""
        case = next((c for c in snapshot.cases if c.id == p.case_id), None)
        bill_id = (
            (p.question.bill_id if p.question else None)
            or (p.params.bill_id if p.params else None)
            or getattr(case, "bill_id", None)
        )
        bill = next((b for b in snapshot.bills if b.id == bill_id), None)
        parts = []
        if bill:
            names = {s.id: s.name for s in snapshot.suppliers}
            parts = [names.get(bill.supplier_id, bill.supplier_id), bill.invoice_number]
        if p.params and p.params.amount:
            parts.append(amount(p.params.amount))
        elif bill:
            parts.append(amount(bill.total))
        return " · ".join(parts)

    def _button(self, who: links.Identity, label: str, **data: str) -> Button:
        key = secrets.token_urlsafe(9)
        self.session.add(
            ChannelButton(
                id=key,
                channel=self.channel,
                chat_id=who.chat_id,
                business_id=who.business_id,
                person_id=who.person_id,
                data=data,
            )
        )
        return Button(key, label)

    def _card(
        self, who: links.Identity, lang: str, snapshot: m.StorySnapshot, p: m.Proposal, n: int
    ) -> OutboundMessage:
        """One thing that needs this person, with its buttons."""
        title = p.kind
        if p.question:
            if p.question.field == "use":
                title = "q_use"
            elif p.kind == "confirm_reading":
                title = "q_gstin"
        lines = [f"{n}. {say(lang, title)}", self._facts(snapshot, p), localize(p.why, lang)]
        if p.draft:
            # a supplier message stays in the supplier's language; Kaaval's own questions don't
            draft = p.draft.text if p.kind == "send_chase" else localize(p.draft.text, lang)
            lines += ["", draft]
            if meaning := _meaning(snapshot, p, lang):
                lines += ["", meaning]
        day = snapshot.as_of
        row: list[Button] = []
        if p.question:
            for option in p.question.options:
                row.append(
                    self._button(
                        who,
                        say(lang, f"a_{option}"),
                        verb="answer",
                        proposal=p.id,
                        value=option,
                        day=day,
                    )
                )
        elif p.kind not in ("upload_needed", "close_case"):
            for verb in ("approve", "skip"):
                row.append(self._button(who, say(lang, verb), verb=verb, proposal=p.id, day=day))
        why = self._button(who, say(lang, "why"), verb="why", decision=p.decision_id)
        rows = (tuple(row), (why,)) if row else ((why,),)
        return OutboundMessage("\n".join(line for line in lines if line is not None), rows)

    def _needs(self, who: links.Identity, lang: str, args: str) -> None:
        if (view := self._view(who, lang)) is None:
            return
        snapshot, heading = view
        mine = self._mine(who, snapshot)
        shown = mine[:MAX_LISTED]
        self._chat(who.chat_id).listed = [p.decision_id for p in shown]
        cards = [self._card(who, lang, snapshot, p, n) for n, p in enumerate(shown, 1)]
        self.session.commit()
        intro = heading if shown else f"{heading}\n\n{say(lang, 'nothing_needed')}"
        self.send(who.chat_id, intro)
        for card in cards:
            self.adapter.send(who.chat_id, card)
        if len(mine) > len(shown):
            self.send(who.chat_id, say(lang, "more", count=len(mine) - len(shown)))

    def _why_command(self, who: links.Identity, lang: str, args: str) -> None:
        """/why 0457 (a bill number), or /why 1 (the first item of the last list)."""
        if not args:
            self.send(who.chat_id, say(lang, "why_usage"))
            return
        if (view := self._view(who, lang)) is None:
            return
        snapshot, _ = view
        wanted = args.casefold()
        bills = [b for b in snapshot.bills if b.invoice_number.casefold() == wanted]
        if bills and (decision := _decision_about(snapshot, {b.id for b in bills})):
            self._why(who, lang, decision)
            return
        # an uploaded bill no step is about yet: say what its checks found
        if found := why_text(self.session, who.client.id, args, lang):
            self.send(who.chat_id, found)
            return
        if bills:
            self.send(who.chat_id, say(lang, "why_nothing", number=bills[0].invoice_number))
            return
        chat = self.session.get(ChannelChat, (self.channel, who.chat_id))
        listed = chat.listed if chat else []
        if not args.isdigit() or not 1 <= int(args) <= len(listed):
            self.send(who.chat_id, say(lang, "why_usage"))
            return
        self._why(who, lang, listed[int(args) - 1])

    def _why(self, who: links.Identity, lang: str, decision_id: str) -> None:
        event = card_event(self.session, decision_id)
        if event is None or event.client_id != who.client.id:
            self.send(who.chat_id, say(lang, "gone"))
            return
        view = decision_view(
            self.session,
            who.client,
            event,
            lang,
            self.packs,
            AgentSettings.from_env(),
            self.runtime,
        )
        self.session.commit()
        lines = [view.explanation.text if view.explanation else view.summary or ""]
        if view.rule_ref:
            lines.append(say(lang, "rule", rule=view.rule_ref))
        self.send(who.chat_id, "\n".join(line for line in lines if line))

    def _ask(self, who: links.Identity, lang: str, args: str) -> None:
        """Ask Kaaval, about this person's own business only. The question is not stored."""
        self._ask_reply(who, lang, args)

    def _ask_reply(
        self, who: links.Identity, lang: str, args: str, *, charge_limit: bool = True
    ) -> str | None:
        if not args:
            self.send(who.chat_id, say(lang, "ask_usage"))
            return None
        if charge_limit:
            try:
                limiter.acquire(None, ASKS, who.client.id, who=f"user:{who.user.id}")
            except HTTPException:
                self.send(who.chat_id, texts()[lang]["too_many"])
                return None
        if (view := self._view(who, lang)) is None:
            return None
        snapshot, heading = view
        reply = answer(
            self.session,
            who.client,
            snapshot,
            args[:MAX_QUESTION],
            lang,
            packs=self.packs,
            settings=AgentSettings.from_env(),
            runtime=self.runtime,
        )
        lines = [heading, "", reply.text]
        if not reply.ai_written.fallback and not reply.refused:
            lines.append(say(lang, "ai_written"))
        if facts := reply.ai_written.facts[:MAX_FACTS]:
            lines += ["", say(lang, "from_records")]
            lines += [f"• {f.label}: {f.value}" for f in facts]
        self.send(who.chat_id, "\n".join(lines))
        return reply.text

    def _speak(self, chat_id: str, text: str, lang: str) -> None:
        """Send TTS audio if speech and channel support it; never fail after text went out."""
        send_voice = getattr(self.adapter, "send_voice", None)
        if self.speech is None or send_voice is None or not text.strip():
            return
        if AgentSettings.from_env().kill_switch:
            return
        try:
            audio, mime = self.speech.synthesize(text, lang=lang, codec="opus")
            if mime == "audio/ogg":
                send_voice(chat_id, audio, filename="kaaval.ogg", mime=mime)
            elif send_audio := getattr(self.adapter, "send_audio", None):
                ext = "mp3" if mime == "audio/mpeg" else "wav"
                send_audio(chat_id, audio, filename=f"kaaval.{ext}", mime=mime)
            else:
                send_voice(chat_id, audio, filename="kaaval.ogg", mime=mime)
        except (SpeechFailed, SendFailed):
            return

    def _voice(self, who: links.Identity, lang: str, event: InboundEvent) -> None:
        """Transcribe a voice note, echo what was heard in text, and route safely."""
        if self.speech is None:
            self.send(who.chat_id, say(lang, "voice_off"))
            return
        if AgentSettings.from_env().kill_switch:
            self.send(who.chat_id, say(lang, "voice_paused"))
            return
        file = event.file
        if file is None:
            self.send(who.chat_id, say(lang, "voice_unclear"))
            return
        if (file.duration and file.duration > MAX_VOICE_SECONDS) or (
            file.size and file.size > MAX_VOICE_BYTES
        ):
            self.send(who.chat_id, say(lang, "voice_too_long"))
            return
        try:
            limiter.acquire(None, ASKS, who.client.id, who=f"user:{who.user.id}")
        except HTTPException:
            self.send(who.chat_id, texts()[lang]["too_many"])
            return
        try:
            raw = self.adapter.download(file.ref, MAX_VOICE_BYTES)
            transcript = self.speech.transcribe(
                raw, filename=file.name, mime=file.mime or "audio/ogg", lang=lang
            )
        except (FileTooLarge, SpeechFailed, SendFailed):
            self.send(who.chat_id, say(lang, "voice_unclear"))
            return
        if not transcript:
            self.send(who.chat_id, say(lang, "voice_unclear"))
            return

        # Spoken actions never execute on voice alone; show read-back + tap cards.
        if _VOICE_ACTION_WORDS.search(transcript):
            self.send(who.chat_id, say(lang, "voice_confirm_tap", what=transcript))
            self._needs(who, lang, "")
            return

        self.send(who.chat_id, say(lang, "voice_heard", what=transcript))
        if m_why := _VOICE_WHY_CMD.match(transcript):
            self._why_command(who, lang, m_why.group(1))
            return
        lower = transcript.casefold().strip()
        if lower in {"numbers", "/numbers", "summary"} or _VOICE_NUMBERS_CMD.match(lower):
            self._numbers(who, lang, "")
            return
        if lower in {"needs", "/needs", "pending"} or _VOICE_NEEDS_CMD.match(lower):
            self._needs(who, lang, "")
            return
        if lower in {"bills", "/bills"}:
            self._bills(who, lang, "")
            return

        # Default: treat as a grounded business question via Ask Kaaval + spoken TTS reply.
        if reply_text := self._ask_reply(who, lang, transcript, charge_limit=False):
            self._speak(who.chat_id, reply_text, lang)

    def _lang(self, who: links.Identity, lang: str, args: str) -> None:
        row = tuple(
            self._button(who, label, verb="lang", value=code) for code, label in LANGUAGES.items()
        )
        self.session.commit()
        self.send(who.chat_id, say(lang, "choose_lang"), (row[:2], row[2:]))

    # ---------- deciding ----------

    def _press(self, who: links.Identity, lang: str, key: str) -> None:
        button = self.session.get(ChannelButton, key)
        if (
            button is None
            or button.channel != self.channel
            or button.chat_id != who.chat_id
            or (button.business_id, button.person_id) != (who.business_id, who.person_id)
        ):
            self.send(who.chat_id, say(lang, "gone"))
            return
        data = button.data
        if data["verb"] == "why":
            self._why(who, lang, data["decision"])
        elif data["verb"] == "sent":
            self._sent(who, lang, data)
        elif data["verb"] == "lang" and data["value"] in LANGUAGES:
            choose_language(self.session, who.client, who.user, data["value"])
            self.session.commit()
            self.send(who.chat_id, say(data["value"], "lang_set"))
        else:
            self._decide(who, lang, data)

    def _decide(self, who: links.Identity, lang: str, data: dict) -> None:
        """A press is the person's own action, recorded with who and when (L2)."""
        day = date.fromisoformat(data["day"])
        client_id = who.client.id
        snapshot = build_snapshot(self.session, who.client, day, self.packs)
        proposal = next((p for p in snapshot.proposals if p.id == data["proposal"]), None)
        if proposal is None or proposal.status != "pending":
            self.send(who.chat_id, say(lang, "gone"))
            return
        if data["verb"] == "answer":
            raw = {
                "type": "capture_corrected",
                "billId": proposal.question.bill_id,
                "field": proposal.question.field,
                "value": data["value"],
            }
        else:
            kind = "proposal_approved" if data["verb"] == "approve" else "proposal_skipped"
            raw = {"type": kind, "proposalId": proposal.id}
        now = datetime.now(IST).strftime("%H:%M")
        doer = Doer(
            self.session,
            who.client,
            who.user,
            day,
            now,
            self.packs,
            AgentSettings.from_env(),
            self.runtime,
        )
        send = None  # an approved message, for the person to send themselves
        if data["verb"] == "approve" and proposal.kind == "send_chase" and proposal.draft:
            send = self._send_card(who, lang, snapshot, proposal)
        try:
            recorded = perform(doer, ACTIONS.validate_python(raw))
            self.session.commit()
        except Refused as no:
            self.session.rollback()
            self.send(who.chat_id, say(lang, "refused", reason=no.reason))
            return
        except (IntegrityError, StaleDataError):
            self.session.rollback()
            self.send(who.chat_id, say(lang, "failed"))
            return
        self._confirm(who, lang, recorded)
        if send:
            self.adapter.send(who.chat_id, send)
        self.push(client_id, day, skip=who.chat_id)  # for whoever else has to act next
        self._waiting(who, lang, day)

    def _waiting(self, who: links.Identity, lang: str, day: date) -> None:
        """How much is still waiting for this person: a count, not the list again."""
        who = links.identity(self.session, self.channel, who.chat_id)
        mine = self._mine(who, build_snapshot(self.session, who.client, day, self.packs))
        if not mine:
            return
        for p in mine:  # counted here, so a later push does not send them again
            key = (self.channel, who.chat_id, p.id)
            if self.session.get(ChannelOutbox, key) is None:
                self.session.add(
                    ChannelOutbox(channel=self.channel, chat_id=who.chat_id, dedupe_key=p.id)
                )
        self.session.commit()
        self.send(who.chat_id, say(lang, "waiting_more", count=len(mine)))

    def _confirm(self, who: links.Identity, lang: str, recorded) -> None:
        text = say(lang, "recorded", name=who.user.name, date=nice(recorded.at), time=recorded.time)
        self.send(who.chat_id, text)

    def _send_card(
        self, who: links.Identity, lang: str, snapshot: m.StorySnapshot, p: m.Proposal
    ) -> OutboundMessage:
        """The approved message with a WhatsApp link, and a button to say it has gone. Kaaval
        sends nothing to a supplier itself."""
        case = next(c for c in snapshot.cases if c.id == p.case_id)
        supplier = next((s for s in snapshot.suppliers if s.id == case.supplier_id), None)
        number = (supplier.wa_number if supplier else None) or ""
        link = f"https://wa.me/{number}?text={quote(p.draft.text)}"
        button = self._button(
            who,
            say(lang, "i_sent_it"),
            verb="sent",
            case=p.case_id,
            round=str(p.params.round if p.params and p.params.round else 1),
            lang=p.draft.lang,
            day=snapshot.as_of,
        )
        parts = [say(lang, "send_it"), p.draft.text, _meaning(snapshot, p, lang), link]
        text = "\n\n".join(part for part in parts if part)
        return OutboundMessage(text, ((button,),))

    def _sent(self, who: links.Identity, lang: str, data: dict) -> None:
        """The person says they sent it: recorded as opened and sent, with who and when."""
        doer = Doer(
            self.session,
            who.client,
            who.user,
            date.fromisoformat(data["day"]),
            datetime.now(IST).strftime("%H:%M"),
            self.packs,
            AgentSettings.from_env(),
            self.runtime,
        )
        message = {"caseId": data["case"], "round": int(data["round"])}
        try:
            perform(
                doer,
                ACTIONS.validate_python(
                    {"type": "message_opened", "lang": data["lang"], **message}
                ),
            )
            recorded = perform(doer, ACTIONS.validate_python({"type": "message_sent", **message}))
            self.session.commit()
        except Refused as no:
            self.session.rollback()
            self.send(who.chat_id, say(lang, "refused", reason=no.reason))
            return
        except (IntegrityError, StaleDataError):
            self.session.rollback()
            self.send(who.chat_id, say(lang, "failed"))
            return
        self._confirm(who, lang, recorded)

    # ---------- a bill ----------

    def _file(self, who: links.Identity, lang: str, event: InboundEvent) -> None:
        file = event.file
        client_id, user_id = who.client.id, who.user.id
        if file.size and file.size > MAX_UPLOAD_BYTES:
            self.send(who.chat_id, say(lang, "too_big"))
            return
        person = f"person:{who.business_id}:{who.person_id}"
        try:
            limiter.acquire(None, UPLOADS, client_id, who=person)
        except HTTPException:
            self.send(who.chat_id, say(lang, "slow_down"))
            return
        try:
            data = self.adapter.download(file.ref, MAX_UPLOAD_BYTES)
        except FileTooLarge:
            self.send(who.chat_id, say(lang, "too_big"))
            return
        mime = sniff(data)
        if mime is None:
            self.send(who.chat_id, say(lang, "wrong_type"))
            return
        doc, again = store_upload(
            self.session,
            client_id=client_id,
            data=data,
            filename=file.name,
            mime=mime,
            received_on=datetime.now(IST).date(),
            channel=self.channel,
            uploaded_by=user_id,
            actor_type=ActorType.USER,
            actor_id=str(user_id),
        )
        document_id = doc.id
        self.session.commit()
        if again:  # say which bill it was
            ex = latest_extraction(self.session, document_id)
            earlier = result_text(self.session, ex, lang) if ex else None
            note = self._practice_note(document_id, lang)
            parts = (say(lang, "duplicate"), earlier, note)
            self.send(who.chat_id, "\n\n".join(t for t in parts if t))
            return
        self.send(who.chat_id, say(lang, "got_file"))
        reply = self._read(document_id, client_id, person, lang)
        parts = (reply, self._practice_note(document_id, lang))
        self.send(who.chat_id, "\n\n".join(t for t in parts if t))

    def _practice_note(self, document_id: int, lang: str) -> str | None:
        """Said once a bill has been read, if it stays out of the business's numbers."""
        doc = self.session.get(Document, document_id)
        if latest_extraction(self.session, document_id) is None:
            return None
        if not practice.is_practice(self.session, doc):
            return None
        client = self.session.get(Client, doc.client_id)
        return say(lang, "practice", business=practice.short_name(client))

    def _read(self, document_id: int, client_id: int, person: str, lang: str) -> str:
        """Run the web's pipeline on it, and say what came of it."""
        doc = self.session.get(Document, document_id)
        reason = paused_reason(self.session, self.packs)
        reader = None if reason else self.reader()
        if reader is None:
            processing.mark_waiting(self.session, doc, reason or "no model is set up")
            return say(lang, "read_later")
        try:
            limiter.acquire(None, PROCESSING, client_id, who=person)
        except HTTPException:
            processing.mark_waiting(self.session, doc, "the hourly limit was reached")
            return say(lang, "read_later")
        seq = processing.start_processing(self.session, doc)
        processing.run_processing(self.session.get_bind(), document_id, seq, reader, self.packs)
        self.session.expire_all()
        state = processing.processing_state(self.session, document_id)
        if state.status is ProcessingStatus.WAITING:
            return say(lang, "read_later")
        if state.status is not ProcessingStatus.DONE:
            return say(lang, "read_failed")
        latest = latest_extraction(self.session, document_id)
        if latest is None:  # read, but it is not a bill
            return say(lang, "read_failed")
        return result_text(self.session, latest, lang)

    # ---------- going out ----------

    def push(self, client_id: int, up_to: date, skip: str | None = None) -> None:
        """Send each linked person what now needs them, once each. `skip`: the chat that is
        about to be answered anyway."""
        client = self.session.get(Client, client_id)
        if client is None or not client.is_sample:
            return
        chats = [r.chat_id for r in links.live(self.session, self.channel, business_id(client))]
        for chat_id in chats:
            if chat_id == skip:
                continue
            who = links.identity(self.session, self.channel, chat_id)
            if who is None or who.client.id != client_id:  # an old demo copy
                continue
            try:
                self._push_to(who, build_snapshot(self.session, who.client, up_to, self.packs))
            except Unreachable:
                links.unlink(self.session, self.channel, chat_id)
            except SendFailed as exc:
                log.warning("push failed: %s", exc)
            except NoData:
                return

    def _push_to(self, who: links.Identity, snapshot: m.StorySnapshot) -> None:
        lang = chat_language(self.session, who.user)
        new = [
            p
            for p in self._mine(who, snapshot)
            if self.session.get(ChannelOutbox, (self.channel, who.chat_id, p.id)) is None
        ]
        if not new:
            return
        heading = say(lang, "header", business=who.client.name, date=nice(snapshot.as_of))
        shown = new[:MAX_PUSHED]
        # number on from the list this chat already has, so two cards never share a number
        # and "/why 3" still means the third one
        chat = self._chat(who.chat_id)
        pending = {p.decision_id for p in self._mine(who, snapshot)}
        kept = [d for d in (chat.listed or []) if d in pending]
        chat.listed = kept + [p.decision_id for p in shown]
        self.session.commit()
        self.send(who.chat_id, heading)
        for n, p in enumerate(shown, len(kept) + 1):
            card = self._card(who, lang, snapshot, p, n)
            sent = ChannelOutbox(channel=self.channel, chat_id=who.chat_id, dedupe_key=p.id)
            self.session.add(sent)  # claimed first, so two pushes can't both send it
            try:
                self.session.commit()
            except IntegrityError:
                self.session.rollback()
                continue
            self.pause(PUSH_GAP_SECONDS)
            try:
                self.adapter.send(who.chat_id, card)
            except SendFailed:
                self.session.delete(sent)  # try again after the next run
                self.session.commit()
                raise
        if len(new) > len(shown):
            self.send(who.chat_id, say(lang, "more", count=len(new) - len(shown)))


def chat_language(session: Session, user) -> str:
    """The bot speaks English unless the person picked a language themselves (/lang or the web)."""
    return chosen_language(session, user) or "en"


def _meaning(snapshot: m.StorySnapshot, p: m.Proposal, lang: str) -> str | None:
    """One line in the reader's language under a message written in another, so nobody approves
    words they cannot read. Written by code from the records, not translated by a model."""
    if p.draft is None or p.draft.lang == lang or p.params is None:
        return None
    bill = next((b for b in snapshot.bills if b.id == p.params.bill_id), None)
    if bill is None:
        return None
    supplier = next((s for s in snapshot.suppliers if s.id == bill.supplier_id), None)
    return say(
        lang,
        f"means_{p.draft.template_id.rsplit('.', 1)[0]}",
        supplier=supplier.name if supplier else bill.supplier_id,
        number=bill.invoice_number,
        total=amount(bill.total),
        date=nice(p.params.date) if p.params.date else "",
    )


def _decision_about(snapshot: m.StorySnapshot, bill_ids: set[str]) -> str | None:
    """The Decision Card to explain for a bill: what waits for a person first, else the latest
    step about it."""
    cases = {c.id for c in snapshot.cases if getattr(c, "bill_id", None) in bill_ids}

    def about(item) -> bool:
        return item.case_id in cases or bool(item.params and item.params.bill_id in bill_ids)

    for p in sorted(snapshot.proposals or [], key=lambda p: p.status != "pending"):
        if about(p):
            return p.decision_id
    steps = [f for f in snapshot.feed or [] if f.decision_id and about(f)]
    latest = max(steps, key=lambda f: (f.at, f.time or ""), default=None)
    return latest.decision_id if latest else None


def handle_update(bind: Engine, event: InboundEvent, **parts) -> None:
    """The background task behind the webhook. Never raises, and logs no content."""
    with Session(bind) as session:
        bot = Bot(session, **parts)
        try:
            bot.handle(event)
        except Exception as exc:
            session.rollback()
            log.error("%s update %s failed: %s", bot.channel, event.update_id, type(exc).__name__)
            try:
                bot.send(event.chat_id, say("en", "failed"))
            except SendFailed:
                pass


def push_after_run(bind: Engine, client_id: int, up_to: date, **parts) -> None:
    """After agent steps ran: tell the people who now have something to do. Never raises."""
    with Session(bind) as session:
        try:
            Bot(session, **parts).push(client_id, up_to)
        except Exception as exc:
            session.rollback()
            log.error("push for business %s failed: %s", client_id, type(exc).__name__)
