"""How the routes reach the channel: the adapter from the environment, and "tell people"."""

from dataclasses import dataclass
from datetime import date
from typing import Annotated

from fastapi import BackgroundTasks, Depends, HTTPException, Request
from sqlalchemy import Engine

from app.channels.bot import push_after_run
from app.channels.telegram import TelegramAdapter, TelegramConfig
from app.channels.voice import SpeechProvider, speech_from_env
from app.rules.packs import PackRegistry
from app.runtime.port import AgentRuntime


def get_telegram(request: Request) -> TelegramAdapter | None:
    """None while Telegram is not set up. Tests override this with a fake."""
    adapter = getattr(request.app.state, "telegram", None)
    if adapter is None:
        config = TelegramConfig.from_env()
        if config is None:
            return None
        adapter = request.app.state.telegram = TelegramAdapter(config)
    return adapter


TelegramDep = Annotated[TelegramAdapter | None, Depends(get_telegram)]


def get_speech(request: Request) -> SpeechProvider | None:
    """None when no speech provider is set up or SPEECH_PROVIDER=off."""
    provider = getattr(request.app.state, "speech", None)
    if provider is None:
        provider = speech_from_env()
        if provider is None:
            return None
        request.app.state.speech = provider
    return provider


def get_web_speech(request: Request) -> SpeechProvider | None:
    """Speech provider for web routes; prefers Gemini under SPEECH_PROVIDER=auto."""
    provider = getattr(request.app.state, "speech", None)
    if provider is None:
        provider = getattr(request.app.state, "web_speech", None)
    if provider is None:
        provider = speech_from_env(prefer_gemini=True)
        if provider is None:
            return None
        request.app.state.web_speech = provider
    return provider


WebSpeechDep = Annotated[SpeechProvider | None, Depends(get_web_speech)]


SpeechDep = Annotated[SpeechProvider | None, Depends(get_speech)]


def get_reader(request: Request) -> AgentRuntime | None:
    """The runtime that reads bills, or None while no model is set up."""
    from app.api.routes import get_runtime

    try:
        return get_runtime(request)
    except HTTPException:
        return None


@dataclass
class Notify:
    """Push what now needs people, after the response is sent. Does nothing without a channel."""

    background: BackgroundTasks
    telegram: TelegramAdapter | None

    def __call__(
        self,
        bind: Engine,
        client_id: int,
        day: date,
        packs: PackRegistry,
        runtime: AgentRuntime,
    ) -> None:
        if self.telegram is None:
            return
        self.background.add_task(
            push_after_run,
            bind,
            client_id,
            day,
            adapter=self.telegram,
            packs=packs,
            runtime=runtime,
            reader=lambda: None,
        )


def get_notify(background: BackgroundTasks, telegram: TelegramDep) -> Notify:
    return Notify(background, telegram)


NotifyDep = Annotated[Notify, Depends(get_notify)]
