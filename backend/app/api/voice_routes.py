"""Web voice bot + live SSE reasoning/retrieval stream routes."""

import json
import queue
import threading
import time
from collections.abc import Iterator
from typing import Annotated

from fastapi import APIRouter, File, Form, HTTPException, Request, Response, UploadFile
from fastapi.responses import StreamingResponse

from app.agents.budget import AgentSettings
from app.api.access import PersonHeader, require_signed_in
from app.api.models.story import AskIn, Lang, VoiceSynthesizeIn, VoiceTranscribeOut
from app.api.routes import PacksDep, SessionDep
from app.api.story_routes import AsOf, LoopRuntimeDep, demo_person, snapshot_as_of
from app.channels.deps import WebSpeechDep
from app.channels.voice import ALLOWED_AUDIO_MIMES, MAX_VOICE_BYTES, SpeechFailed
from app.passports.ask import answer
from app.passports.people import language_of
from app.ratelimit import ASKS, SPEECH, limiter

router = APIRouter(prefix="/api")

_SENTINEL = object()
VALID_LANGS = {"en", "ta", "kn", "hi"}


def _sse(event: str, payload: dict) -> str:
    return f"event: {event}\ndata: {json.dumps(payload, ensure_ascii=False)}\n\n"


@router.post("/businesses/{business_id}/ask/stream", tags=["ask"])
def post_ask_stream(
    request: Request,
    business_id: str,
    body: AskIn,
    session: SessionDep,
    packs: PacksDep,
    runtime: LoopRuntimeDep,
    as_of: AsOf = None,
    x_person_id: PersonHeader = None,
) -> StreamingResponse:
    """Stream deterministic scope-check, retrieval, drafting, and verifier events via SSE."""
    client, user = demo_person(session, business_id, x_person_id)
    limiter.acquire(request, ASKS, client.id, who=f"user:{user.id}")
    lang = body.lang or language_of(session, user)
    snapshot = snapshot_as_of(session, client, as_of, packs)
    settings = AgentSettings.from_env()

    events: queue.SimpleQueue[object] = queue.SimpleQueue()

    def _run() -> None:
        try:
            ans = answer(
                session,
                client,
                snapshot,
                body.question,
                lang,
                packs=packs,
                settings=settings,
                runtime=runtime,
                on_event=events.put,
            )
            events.put(
                {
                    "event": "answer",
                    "data": ans.model_dump(mode="json", by_alias=True, exclude_none=True),
                }
            )
        except Exception as exc:
            events.put({"event": "error", "data": {"detail": type(exc).__name__}})
        finally:
            events.put(_SENTINEL)

    worker = threading.Thread(target=_run, daemon=True)
    worker.start()

    def _stream() -> Iterator[str]:
        while True:
            item = events.get()
            if item is _SENTINEL:
                break
            assert isinstance(item, dict)
            yield _sse(str(item["event"]), dict(item["data"]))

    return StreamingResponse(
        _stream(),
        media_type="text/event-stream",
        headers={"Cache-Control": "no-cache", "X-Accel-Buffering": "no"},
    )


@router.post("/voice/transcribe", response_model=VoiceTranscribeOut, tags=["voice"])
async def post_voice_transcribe(
    request: Request,
    session: SessionDep,
    speech: WebSpeechDep,
    file: Annotated[UploadFile, File(...)],
    lang: Annotated[str | None, Form()] = None,
    x_person_id: PersonHeader = None,
) -> VoiceTranscribeOut:
    """Transcribe short audio via the active SpeechProvider (Gemini STT by default)."""
    client, user = require_signed_in(session, x_person_id)
    if AgentSettings.from_env().kill_switch:
        raise HTTPException(status_code=503, detail="voice assistant is paused")
    if speech is None:
        raise HTTPException(status_code=503, detail="speech provider not configured")
    limiter.acquire(request, SPEECH, client.id, who=f"user:{user.id}")

    raw_mime = (file.content_type or "audio/ogg").split(";", 1)[0].strip().lower()
    if raw_mime and raw_mime not in ALLOWED_AUDIO_MIMES:
        raise HTTPException(status_code=415, detail="unsupported audio format")

    audio = await file.read(MAX_VOICE_BYTES + 1)
    if not audio:
        raise HTTPException(status_code=422, detail="audio file is empty")
    if len(audio) > MAX_VOICE_BYTES:
        raise HTTPException(status_code=413, detail="audio file exceeds 2 MB limit")

    chosen_lang: Lang = (
        lang if lang in VALID_LANGS else language_of(session, user)
    )  # type: ignore[assignment]
    started = time.monotonic()
    try:
        transcript = speech.transcribe(
            audio,
            filename=file.filename or "voice.webm",
            mime=raw_mime or "audio/webm",
            lang=chosen_lang,
        )
    except SpeechFailed as exc:
        raise HTTPException(status_code=502, detail=str(exc)) from None

    cfg = getattr(speech, "config", None)
    model_name = str(getattr(cfg, "stt_model", speech.name))
    return VoiceTranscribeOut(
        transcript=transcript,
        lang=chosen_lang,
        provider=speech.name,
        model=model_name,
        latency_ms=int((time.monotonic() - started) * 1000),
    )


@router.post("/voice/synthesize", tags=["voice"])
def post_voice_synthesize(
    request: Request,
    body: VoiceSynthesizeIn,
    session: SessionDep,
    speech: WebSpeechDep,
    x_person_id: PersonHeader = None,
) -> Response:
    """Synthesize spoken audio (audio/wav) via the active SpeechProvider (Gemini TTS by default)."""
    client, user = require_signed_in(session, x_person_id)
    if AgentSettings.from_env().kill_switch:
        raise HTTPException(status_code=503, detail="voice assistant is paused")
    if speech is None:
        raise HTTPException(status_code=503, detail="speech provider not configured")
    limiter.acquire(request, SPEECH, client.id, who=f"user:{user.id}")

    chosen_lang = body.lang or language_of(session, user)
    try:
        audio, mime = speech.synthesize(body.text, lang=chosen_lang, codec="wav")
    except SpeechFailed as exc:
        raise HTTPException(status_code=502, detail=str(exc)) from None
    return Response(
        content=audio,
        media_type=mime,
        headers={"Cache-Control": "no-store", "X-Speech-Provider": speech.name},
    )
