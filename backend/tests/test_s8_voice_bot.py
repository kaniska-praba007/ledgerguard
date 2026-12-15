"""S8 voice bot tests: Sarvam STT/TTS, Telegram voice notes, read-back + tap confirm guardrail."""

import base64
import itertools
import json

import httpx
import pytest
from fastapi.testclient import TestClient
from sqlmodel import select

from app.api.story_routes import get_loop_runtime
from app.channels import bot
from app.channels.deps import get_reader, get_speech, get_telegram, get_web_speech
from app.channels.telegram import SECRET_HEADER, TelegramAdapter, TelegramConfig
from app.channels.texts import say
from app.channels.voice import (
    MAX_VOICE_BYTES,
    GeminiSpeech,
    GeminiSpeechConfig,
    SarvamSpeech,
    SpeechConfig,
    SpeechFailed,
    speech_from_env,
)
from app.db.models import AuditEvent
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
SARVAM_KEY = "sk-sarvam-test-never-logged"
OGG_OPUS = b"OggS\x00\x02synthetic-voice-note"
_ids = itertools.count(9000)


class FakeTelegramVoice:
    """Fake Telegram Bot API supporting text messages, getFile downloads, and sendVoice."""

    def __init__(self):
        self.sent: list[dict] = []
        self.voices: list[dict] = []
        self.files: dict[str, bytes] = {}
        self.calls: list[str] = []

    def __call__(self, request: httpx.Request) -> httpx.Response:
        path = request.url.path
        if path.startswith("/file/"):
            return httpx.Response(200, content=self.files[path.rsplit("/", 1)[1]])
        method = path.rsplit("/", 1)[1]
        self.calls.append(method)
        if method == "sendVoice":
            raw = request.content.decode("latin1")
            chat_id = raw.split('name="chat_id"\r\n\r\n', 1)[1].split("\r\n", 1)[0]
            self.voices.append({"chat_id": chat_id, "bytes": len(request.content)})
            return httpx.Response(200, json={"ok": True, "result": {}})
        body = json.loads(request.content)
        if method == "sendMessage":
            self.sent.append(body)
            return httpx.Response(200, json={"ok": True, "result": {}})
        if method == "getFile":
            ref = body["file_id"]
            return httpx.Response(
                200,
                json={"ok": True, "result": {"file_path": ref, "file_size": len(self.files[ref])}},
            )
        if method == "answerCallbackQuery":
            return httpx.Response(200, json={"ok": True, "result": True})
        return httpx.Response(404, json={"ok": False})


class FakeSpeech:
    """Fake SpeechProvider recording calls without hitting Sarvam."""

    name = "fake-sarvam"

    def __init__(self, transcript: str = "How much tax do I pay?"):
        self.transcript = transcript
        self.transcribe_calls: list[dict] = []
        self.synthesize_calls: list[dict] = []
        self.fail_stt = False
        self.fail_tts = False

    def transcribe(
        self,
        audio: bytes,
        *,
        filename: str = "voice.ogg",
        mime: str = "audio/ogg",
        lang: str = "en",
    ) -> str:
        self.transcribe_calls.append(
            {"size": len(audio), "filename": filename, "mime": mime, "lang": lang}
        )
        if self.fail_stt:
            raise SpeechFailed("stt failed")
        return self.transcript

    def synthesize(self, text: str, *, lang: str = "en", codec: str = "opus") -> tuple[bytes, str]:
        self.synthesize_calls.append({"text": text, "lang": lang, "codec": codec})
        if self.fail_tts:
            raise SpeechFailed("tts failed")
        return OGG_OPUS, "audio/ogg" if codec == "opus" else "audio/mpeg"


def _voice_update(
    chat_id: int, file_id: str, *, duration: int = 4, size: int = 1024, kind: str = "voice"
):
    media = (
        {
            "voice": {
                "file_id": file_id,
                "duration": duration,
                "mime_type": "audio/ogg",
                "file_size": size,
            }
        }
        if kind == "voice"
        else {
            "audio": {
                "file_id": file_id,
                "duration": duration,
                "mime_type": "audio/mpeg",
                "file_name": "note.mp3",
                "file_size": size,
            }
        }
    )
    return {
        "update_id": next(_ids),
        "message": {"chat": {"id": chat_id, "type": "private"}, **media},
    }


@pytest.fixture
def env_vars(monkeypatch):
    monkeypatch.setenv(DEMO_MODE_ENV, "1")
    monkeypatch.delenv("AGENT_KILL_SWITCH", raising=False)
    monkeypatch.delenv("SARVAM_API_KEY", raising=False)


@pytest.fixture
def tg():
    return FakeTelegramVoice()


@pytest.fixture
def speech():
    return FakeSpeech()


@pytest.fixture
def api(session, monkeypatch, env_vars, tg, speech):
    monkeypatch.setattr(bot, "PUSH_GAP_SECONDS", 0)
    limiter.reset()
    load_sample(session, PACKS)
    session.commit()
    adapter = TelegramAdapter(
        TelegramConfig(TOKEN, SECRET, "KaavalVoiceTestBot"),
        httpx.Client(transport=httpx.MockTransport(tg)),
    )
    state = {"speech": speech}
    app.dependency_overrides[get_session] = lambda: session
    app.dependency_overrides[get_loop_runtime] = lambda: LocalRuntime()
    app.dependency_overrides[get_telegram] = lambda: adapter
    app.dependency_overrides[get_reader] = lambda: None
    app.dependency_overrides[get_speech] = lambda: state["speech"]
    yield TestClient(app), state
    app.dependency_overrides.clear()
    limiter.reset()


def _link_owner(client: TestClient, tg: FakeTelegramVoice, chat_id: int = 333, lang: str = "en"):
    headers = {"X-Person-Id": "ramesh"}
    assert client.put("/api/me/prefs", json={"lang": lang}, headers=headers).status_code == 200
    code = client.post("/api/me/channels/telegram/link", headers=headers).json()["code"]
    r = client.post(
        "/api/channels/telegram/webhook",
        json={
            "update_id": next(_ids),
            "message": {"chat": {"id": chat_id, "type": "private"}, "text": f"/start {code}"},
        },
        headers={SECRET_HEADER: SECRET},
    )
    assert r.status_code == 200


# ---------- Sarvam HTTP client unit checks ----------


def test_s8_sarvam_stt_and_tts_http_contracts_and_redaction():
    seen: list[dict] = []
    audio_b64 = base64.b64encode(OGG_OPUS).decode("ascii")

    def handler(request: httpx.Request) -> httpx.Response:
        seen.append(
            {
                "path": request.url.path,
                "key": request.headers.get("api-subscription-key"),
                "content": request.content,
            }
        )
        if request.url.path == "/speech-to-text":
            return httpx.Response(200, json={"transcript": "  Bill   0457  status  "})
        if request.url.path == "/text-to-speech":
            body = json.loads(request.content)
            assert body["target_language_code"] == "ta-IN"
            assert body["model"] == "bulbul:v3"
            assert body["output_audio_codec"] == "opus"
            assert body["speech_sample_rate"] == 24000
            return httpx.Response(200, json={"audios": [audio_b64]})
        return httpx.Response(404)

    cfg = SpeechConfig(api_key=SARVAM_KEY, base_url="https://mock.sarvam.local")
    assert SARVAM_KEY not in repr(cfg)
    client = SarvamSpeech(cfg, httpx.Client(transport=httpx.MockTransport(handler)))

    transcript = client.transcribe(OGG_OPUS, filename="voice.ogg", mime="audio/ogg", lang="kn")
    assert transcript == "Bill 0457 status"
    assert seen[0]["key"] == SARVAM_KEY
    assert b"kn-IN" in seen[0]["content"]
    assert b"saaras:v4" in seen[0]["content"]

    out_bytes, mime = client.synthesize("கட்ட வேண்டிய வரி ₹31,600.", lang="ta", codec="opus")
    assert out_bytes == OGG_OPUS and mime == "audio/ogg"
    assert seen[1]["key"] == SARVAM_KEY


def test_s8_sarvam_failure_never_exposes_api_key():
    def fail_handler(request: httpx.Request) -> httpx.Response:
        return httpx.Response(401, json={"error": "bad key"})

    client = SarvamSpeech(
        SpeechConfig(api_key=SARVAM_KEY, base_url="https://mock.sarvam.local"),
        httpx.Client(transport=httpx.MockTransport(fail_handler)),
    )
    with pytest.raises(SpeechFailed) as exc:
        client.transcribe(OGG_OPUS, lang="en")
    assert SARVAM_KEY not in str(exc.value) and "HTTP 401" in str(exc.value)


def test_s8_telegram_adapter_parses_voice_and_audio_and_sends_voice():
    tg = FakeTelegramVoice()
    adapter = TelegramAdapter(
        TelegramConfig(TOKEN, SECRET, "KaavalVoiceTestBot"),
        httpx.Client(transport=httpx.MockTransport(tg)),
    )
    ev = adapter.parse(
        json.dumps(_voice_update(55, "v-1", duration=7, size=500, kind="voice")).encode()
    )
    assert ev is not None and ev.kind == "voice" and ev.file is not None
    assert ev.file.ref == "v-1" and ev.file.duration == 7 and ev.file.mime == "audio/ogg"

    ev_audio = adapter.parse(
        json.dumps(_voice_update(55, "a-1", duration=9, size=800, kind="audio")).encode()
    )
    assert ev_audio is not None and ev_audio.kind == "voice" and ev_audio.file.mime == "audio/mpeg"

    adapter.send_voice("55", OGG_OPUS, caption="Read back")
    assert "sendVoice" in tg.calls and tg.voices[0]["chat_id"] == "55"


# ---------- End-to-end Telegram webhook voice flows ----------


def test_s8_voice_requires_linked_chat_and_respects_kill_switch_and_limits(
    api, tg, speech, monkeypatch
):
    client, state = api
    tg.files["v-unlinked"] = OGG_OPUS
    r = client.post(
        "/api/channels/telegram/webhook",
        json=_voice_update(999, "v-unlinked"),
        headers={SECRET_HEADER: SECRET},
    )
    assert r.status_code == 200
    assert say("en", "link_first") in tg.sent[-1]["text"]
    assert speech.transcribe_calls == []

    _link_owner(client, tg, chat_id=333)
    # 1. Voice disabled cleanly when speech is None
    state["speech"] = None
    tg.files["v-off"] = OGG_OPUS
    client.post(
        "/api/channels/telegram/webhook",
        json=_voice_update(333, "v-off"),
        headers={SECRET_HEADER: SECRET},
    )
    assert say("en", "voice_off") in tg.sent[-1]["text"]

    # 2. Kill switch stops STT/TTS immediately
    state["speech"] = speech
    monkeypatch.setenv("AGENT_KILL_SWITCH", "1")
    client.post(
        "/api/channels/telegram/webhook",
        json=_voice_update(333, "v-off"),
        headers={SECRET_HEADER: SECRET},
    )
    assert say("en", "voice_paused") in tg.sent[-1]["text"]
    assert speech.transcribe_calls == []

    # 3. Voice note > 30s or > MAX_VOICE_BYTES refused before download
    monkeypatch.delenv("AGENT_KILL_SWITCH", raising=False)
    client.post(
        "/api/channels/telegram/webhook",
        json=_voice_update(333, "v-off", duration=45, size=1024),
        headers={SECRET_HEADER: SECRET},
    )
    assert say("en", "voice_too_long") in tg.sent[-1]["text"]
    client.post(
        "/api/channels/telegram/webhook",
        json=_voice_update(333, "v-off", duration=10, size=MAX_VOICE_BYTES + 1),
        headers={SECRET_HEADER: SECRET},
    )
    assert say("en", "voice_too_long") in tg.sent[-1]["text"]


def test_s8_voice_question_ns27_echoes_digits_and_replies_with_voice_note(api, tg, speech):
    client, _ = api
    _link_owner(client, tg, chat_id=444, lang="en")
    tg.files["v-ask"] = OGG_OPUS
    speech.transcript = "How much tax do I have to pay?"

    before_msgs = len(tg.sent)
    r = client.post(
        "/api/channels/telegram/webhook",
        json=_voice_update(444, "v-ask", duration=5),
        headers={SECRET_HEADER: SECRET},
    )
    assert r.status_code == 200
    recent = "\n".join(m["text"] for m in tg.sent[before_msgs:])
    assert "Heard: “How much tax do I have to pay?”" in recent
    assert "₹31,600" in recent or "₹" in recent
    assert len(speech.synthesize_calls) == 1
    assert len(tg.voices) == 1 and tg.voices[0]["chat_id"] == "444"


def test_s8_voice_action_phrase_never_auto_acts_and_shows_tap_buttons(session, api, tg, speech):
    client, _ = api
    _link_owner(client, tg, chat_id=555, lang="en")
    # Advance web to 2026-12-09 so owner has pending proposals to approve.
    assert (
        client.get(
            "/api/businesses/sri-murugan/snapshot?as_of=2026-12-09",
            headers={"X-Person-Id": "ramesh"},
        ).status_code
        == 200
    )

    tg.files["v-approve"] = OGG_OPUS
    speech.transcript = "Yes, approve and send it now"
    before_msgs = len(tg.sent)
    r = client.post(
        "/api/channels/telegram/webhook",
        json=_voice_update(555, "v-approve"),
        headers={SECRET_HEADER: SECRET},
    )
    assert r.status_code == 200

    # Zero actions recorded without a human button tap!
    events = list(
        session.exec(select(AuditEvent).where(AuditEvent.event_type == "ACTION_RECORDED"))
    )
    assert events == []

    sent_msgs = tg.sent[before_msgs:]
    assert any(
        "Voice never changes books or sends messages on its own" in m["text"] for m in sent_msgs
    )
    assert any(m.get("reply_markup", {}).get("inline_keyboard") for m in sent_msgs)
    assert tg.voices == []


def test_s8_voice_rate_limit_blocks_excess_voice_notes(api, tg, speech, monkeypatch):
    client, _ = api
    _link_owner(client, tg, chat_id=666, lang="en")
    monkeypatch.setenv("RATE_LIMIT_ASK_PER_HOUR", "1")
    limiter.reset()

    tg.files["v-rl-1"] = OGG_OPUS
    tg.files["v-rl-2"] = OGG_OPUS
    client.post(
        "/api/channels/telegram/webhook",
        json=_voice_update(666, "v-rl-1"),
        headers={SECRET_HEADER: SECRET},
    )
    before = len(tg.sent)
    client.post(
        "/api/channels/telegram/webhook",
        json=_voice_update(666, "v-rl-2"),
        headers={SECRET_HEADER: SECRET},
    )
    assert texts()["en"]["too_many"] in tg.sent[before]["text"]
    assert len(speech.transcribe_calls) == 1


@pytest.mark.parametrize("lang", ["en", "ta", "kn", "hi"])
def test_s8_voice_texts_render_in_four_languages(lang):
    for key in ("voice_off", "voice_paused", "voice_too_long", "voice_unclear"):
        assert say(lang, key)
    assert "x" in say(lang, "voice_heard", what="x")
    assert "x" in say(lang, "voice_confirm_tap", what="x")


# ---------- Gemini SpeechProvider + Web SSE / Voice endpoints ----------


def test_s8_gemini_speech_stt_tts_and_kill_switch(monkeypatch):
    from types import SimpleNamespace

    monkeypatch.delenv("AGENT_KILL_SWITCH", raising=False)
    gemini_key = "test-gemini-key-never-logged"
    cfg = GeminiSpeechConfig(
        api_key=gemini_key,
        stt_model="gemini-3.8-flash",
        tts_model="gemini-3.8-flash-lite-tts",
        voice_name="Aoede",
    )
    assert gemini_key not in repr(cfg)

    calls = []

    class FakeModels:
        def generate_content(self, *, model, contents, config):
            calls.append({"model": model, "contents": contents, "config": config})
            if model == "gemini-3.8-flash":
                return SimpleNamespace(text="  Why is   9000 stuck on bill 0457?  ")
            pcm = b"\x00\x01" * 160
            return SimpleNamespace(
                candidates=[
                    SimpleNamespace(
                        content=SimpleNamespace(
                            parts=[
                                SimpleNamespace(
                                    inline_data=SimpleNamespace(
                                        data=pcm,
                                        mime_type="audio/L16;codec=pcm;rate=24000",
                                    )
                                )
                            ]
                        )
                    )
                ]
            )

    speech = GeminiSpeech(cfg, client=SimpleNamespace(models=FakeModels()))
    transcript = speech.transcribe(
        b"webm-audio", filename="q.webm", mime="audio/webm;codecs=opus", lang="ta"
    )
    assert transcript == "Why is 9000 stuck on bill 0457?"
    assert calls[0]["model"] == "gemini-3.8-flash"

    wav_bytes, mime = speech.synthesize("Tax to pay is ₹31,600.", lang="ta", codec="wav")
    assert mime == "audio/wav"
    assert wav_bytes[:4] == b"RIFF" and wav_bytes[8:12] == b"WAVE"
    assert calls[1]["model"] == "gemini-3.8-flash-lite-tts"
    assert calls[1]["config"].speech_config.language_code == "ta-IN"

    monkeypatch.setenv("AGENT_KILL_SWITCH", "1")
    with pytest.raises(SpeechFailed, match="paused"):
        speech.transcribe(b"webm-audio", mime="audio/webm", lang="en")
    with pytest.raises(SpeechFailed, match="paused"):
        speech.synthesize("Hello", lang="en")


def test_s8_speech_provider_env_selection(monkeypatch):
    monkeypatch.delenv("SARVAM_API_KEY", raising=False)
    monkeypatch.delenv("GEMINI_API_KEY", raising=False)
    monkeypatch.delenv("SPEECH_PROVIDER", raising=False)
    assert speech_from_env() is None

    monkeypatch.setenv("GEMINI_API_KEY", "k-gem")
    assert isinstance(speech_from_env(), GeminiSpeech)
    assert isinstance(speech_from_env(prefer_gemini=True), GeminiSpeech)

    monkeypatch.setenv("SARVAM_API_KEY", "k-sar")
    assert isinstance(speech_from_env(), SarvamSpeech)
    assert isinstance(speech_from_env(prefer_gemini=True), GeminiSpeech)

    monkeypatch.setenv("SPEECH_PROVIDER", "off")
    assert speech_from_env(prefer_gemini=True) is None


def test_s8_web_voice_transcribe_synthesize_and_ask_stream(api, monkeypatch):
    client, state = api
    state["speech"].transcript = "Why is 9000 stuck?"
    app.dependency_overrides[get_web_speech] = lambda: state["speech"]
    headers = {"X-Person-Id": "ramesh"}

    # 1. Transcribe uploaded browser audio
    tr = client.post(
        "/api/voice/transcribe",
        headers=headers,
        data={"lang": "en"},
        files={"file": ("query.webm", b"webm-bytes", "audio/webm")},
    )
    assert tr.status_code == 200
    body = tr.json()
    assert body["transcript"] == "Why is 9000 stuck?"
    assert body["provider"] == "fake-sarvam"

    # 2. Stream Ask Kaaval reasoning + retrieval SSE events
    stream_resp = client.post(
        "/api/businesses/sri-murugan/ask/stream?as_of=2026-12-14",
        headers=headers,
        json={"question": "Why is 9000 stuck?", "lang": "en"},
    )
    assert stream_resp.status_code == 200
    assert stream_resp.headers["content-type"].startswith("text/event-stream")
    parsed_events = []
    for block in stream_resp.text.strip().split("\n\n"):
        lines = block.splitlines()
        ev = lines[0].removeprefix("event: ").strip()
        data = json.loads(lines[1].removeprefix("data: "))
        parsed_events.append((ev, data))

    step_ids = [(d["id"], d["status"]) for ev, d in parsed_events if ev == "step"]
    assert ("scope_guard", "done") in step_ids
    assert ("retrieve_snapshot", "done") in step_ids
    assert ("facts_retrieved", "done") in step_ids
    assert ("draft_model", "running") in step_ids
    assert ("draft_model", "done") in step_ids
    assert ("verifier", "done") in step_ids
    facts_step = next(
        d for ev, d in parsed_events if ev == "step" and d.get("id") == "facts_retrieved"
    )
    assert facts_step["totalFacts"] > 0 and len(facts_step["facts"]) > 0
    ans_ev = next(d for ev, d in parsed_events if ev == "answer")
    assert ans_ev["text"]
    assert ans_ev["aiWritten"]["promptId"] == "p-ask-02"

    # 3. Scope guardrail refusal short-circuits before draft_model
    refuse_resp = client.post(
        "/api/businesses/sri-murugan/ask/stream?as_of=2026-12-14",
        headers=headers,
        json={"question": "Am I eligible for ITC?", "lang": "en"},
    )
    assert refuse_resp.status_code == 200
    assert '"reason": "itc_eligibility"' in refuse_resp.text
    assert '"draft_model"' not in refuse_resp.text

    # 4. Synthesize audio response
    syn = client.post(
        "/api/voice/synthesize",
        headers=headers,
        json={"text": ans_ev["text"], "lang": "en"},
    )
    assert syn.status_code == 200
    assert syn.headers["x-speech-provider"] == "fake-sarvam"

    # 5. Kill switch blocks /api/voice endpoints with 503
    monkeypatch.setenv("AGENT_KILL_SWITCH", "1")
    assert (
        client.post(
            "/api/voice/synthesize",
            headers=headers,
            json={"text": "Hello", "lang": "en"},
        ).status_code
        == 503
    )
