"""The model port for the monthly loop: text in, JSON out. LocalRuntime calls it; Gemini first,
then Groq, then any other OpenAI-compatible endpoint. Tests use `RecordedText`, so CI never makes
a live call.

(The document agent reads images through `app.agents.llm.ModelClient`, which is separate.)
"""

import json
import os
from collections.abc import Callable, Mapping
from dataclasses import dataclass, field, replace
from typing import Any, Protocol

GROQ_URL = "https://api.groq.com/openai/v1/chat/completions"
TIMEOUT_S = 30
# The reply reader pulls claims out of a message; it keeps the model's default thinking.
FULL_THINKING = {"p-reply-reader-01"}


@dataclass(frozen=True)
class FailedCall:
    provider: str
    model: str
    error: str


@dataclass(frozen=True)
class TextReply:
    text: str
    provider: str
    model: str
    tokens_in: int = 0
    tokens_out: int = 0
    failed: tuple[FailedCall, ...] = ()  # providers tried before this one


class ModelUnavailable(Exception):
    def __init__(self, failures: tuple[FailedCall, ...] = ()) -> None:
        super().__init__("; ".join(f"{f.provider}: {f.error}" for f in failures) or "no model")
        self.failures = failures


class TextModel(Protocol):
    def complete(
        self,
        *,
        prompt_id: str,
        system: str,
        user: str,
        schema: Mapping[str, Any],
        max_output_tokens: int,
    ) -> TextReply:
        """Raises ModelUnavailable."""
        ...  # fmt: skip


class GeminiText:
    provider = "gemini"

    thinking_level = "low"  # GEMINI_TEXT_THINKING_LEVEL; empty: the model's default

    def __init__(self, api_key: str, model: str, thinking_level: str = "low") -> None:
        from google import genai
        from google.genai import types

        self.model = model
        self.thinking_level = thinking_level
        self._types = types
        self._client = genai.Client(
            api_key=api_key, http_options=types.HttpOptions(timeout=TIMEOUT_S * 1000)
        )

    def complete(self, *, prompt_id, system, user, schema, max_output_tokens) -> TextReply:
        try:
            resp = self._client.models.generate_content(
                model=self.model,
                contents=[user],
                config=self._types.GenerateContentConfig(
                    system_instruction=system,
                    temperature=0,
                    max_output_tokens=max_output_tokens,
                    response_mime_type="application/json",
                    response_json_schema=dict(schema),
                    thinking_config=self._thinking(prompt_id),
                ),
            )
            if not resp.text:
                raise RuntimeError("model returned no text")
        except Exception as exc:  # network, quota, safety block: the next provider gets it
            raise ModelUnavailable((self._failed(exc),)) from exc
        usage = resp.usage_metadata
        return TextReply(
            resp.text,
            self.provider,
            self.model,
            tokens_in=(usage.prompt_token_count or 0) if usage else 0,
            # thinking tokens are billed as output
            tokens_out=(
                (usage.candidates_token_count or 0)
                + (getattr(usage, "thoughts_token_count", 0) or 0)
            )
            if usage
            else 0,
        )

    def _thinking(self, prompt_id: str):
        """Writing two sentences needs little thought. `thinking_level` is Gemini 3's setting;
        earlier models reject it, so they keep their default."""
        level = self.thinking_level
        if not level or prompt_id in FULL_THINKING or not self.model.startswith("gemini-3"):
            return None
        return self._types.ThinkingConfig(thinking_level=level.upper())

    def _failed(self, exc: Exception) -> FailedCall:
        return FailedCall(self.provider, self.model, type(exc).__name__)


class OpenAICompatText:
    """Any endpoint with OpenAI's `POST <base>/chat/completions`, in JSON-object mode. The schema
    is given in the system text and checked by the verifier."""

    provider = "openai-compat"
    max_tokens_field = "max_tokens"  # what most compatible servers accept

    def __init__(
        self, base_url: str, api_key: str, model: str, post: Callable[..., Any] | None = None
    ) -> None:
        self.url = base_url.rstrip("/") + "/chat/completions"
        self.model = model
        self._key = api_key
        self._post = post

    def complete(self, *, prompt_id, system, user, schema, max_output_tokens) -> TextReply:
        import httpx

        try:
            resp = (self._post or httpx.post)(
                self.url,
                headers={"Authorization": f"Bearer {self._key}"},
                json={
                    "model": self.model,
                    "temperature": 0,
                    self.max_tokens_field: max_output_tokens,
                    "response_format": {"type": "json_object"},
                    "messages": [
                        {"role": "system", "content": system},
                        {"role": "user", "content": user},
                    ],
                },
                timeout=TIMEOUT_S,
            )
            resp.raise_for_status()
            body = resp.json()
            text = body["choices"][0]["message"]["content"]
            if not text:
                raise RuntimeError("model returned no text")
            usage = body.get("usage") or {}
        except Exception as exc:
            failed = FailedCall(self.provider, self.model, type(exc).__name__)
            raise ModelUnavailable((failed,)) from exc
        return TextReply(
            text,
            self.provider,
            self.model,
            tokens_in=usage.get("prompt_tokens", 0),
            tokens_out=usage.get("completion_tokens", 0),
        )


class GroqText(OpenAICompatText):
    """Groq's OpenAI-compatible endpoint (console.groq.com/docs, read 11 Dec 2026)."""

    provider = "groq"
    max_tokens_field = "max_completion_tokens"

    def __init__(self, api_key: str, model: str, post: Callable[..., Any] | None = None) -> None:
        super().__init__(GROQ_URL.removesuffix("/chat/completions"), api_key, model, post)


class FallbackChain:
    """One try on each model, in order."""

    def __init__(self, models: list[TextModel]) -> None:
        self.models = models

    def complete(self, **call: Any) -> TextReply:
        failures: list[FailedCall] = []
        for model in self.models:
            try:
                reply = model.complete(**call)
            except ModelUnavailable as exc:
                failures += exc.failures
                continue
            return replace(reply, failed=(*failures, *reply.failed))
        raise ModelUnavailable(tuple(failures))


@dataclass
class RecordedText:
    """Recorded answers by prompt id, used in order (the last one repeats). SYNTHETIC."""

    answers: Mapping[str, list[Any]]
    tokens: tuple[int, int] = (100, 50)
    calls: list[dict[str, Any]] = field(default_factory=list)

    def complete(self, *, prompt_id, system, user, schema, max_output_tokens) -> TextReply:
        self.calls.append({"prompt_id": prompt_id, "system": system, "user": user})
        queue = self.answers.get(prompt_id)
        if not queue:
            raise ModelUnavailable((FailedCall("recorded", "recorded", "no recording"),))
        done = sum(c["prompt_id"] == prompt_id for c in self.calls)
        answer = queue[min(done, len(queue)) - 1]
        text = answer if isinstance(answer, str) else json.dumps(answer, ensure_ascii=False)
        return TextReply(text, "recorded", "recorded", *self.tokens)


def text_model_from_env(env: Mapping[str, str] | None = None) -> TextModel | None:
    """Gemini (GEMINI_API_KEY + GEMINI_MODEL_TEXT), then Groq (GROQ_API_KEY + GROQ_MODEL), then
    OPENAI_COMPAT_BASE_URL + _API_KEY + _MODEL. None when none is set up: the agents then use
    their templates."""
    env = os.environ if env is None else env
    models: list[TextModel] = []
    if env.get("GEMINI_API_KEY") and env.get("GEMINI_MODEL_TEXT"):
        level = env.get("GEMINI_TEXT_THINKING_LEVEL", "low").strip()
        models.append(GeminiText(env["GEMINI_API_KEY"], env["GEMINI_MODEL_TEXT"], level))
    if env.get("GROQ_API_KEY") and env.get("GROQ_MODEL"):
        models.append(GroqText(env["GROQ_API_KEY"], env["GROQ_MODEL"]))
    compat = [env.get(f"OPENAI_COMPAT_{x}") for x in ("BASE_URL", "API_KEY", "MODEL")]
    if all(compat):
        models.append(OpenAICompatText(*compat))
    return FallbackChain(models) if models else None
