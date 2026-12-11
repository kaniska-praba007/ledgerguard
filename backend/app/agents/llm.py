"""Model clients behind one small Protocol. Tests and CI use `RecordedClient` only (never a live
call); `GeminiClient` is used by the API when configured and by `just extract-live`.

A recorded fixture is one JSON file per bill:
    {"_synthetic": true, "_note": "...", "model": "gemini-3.8-flash",
     "steps": {"classify": {...}, "extract": {...}, "escalate": {...}}}
Each step holds the model's JSON answer. `RecordedClient` raises if the agent asks for a step the
fixture does not hold, so a test proves "no second pass" simply by leaving `escalate` out.
"""

import json
import os
from collections.abc import Mapping
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any, Protocol

TEXT_MIMES = {"text/plain", "text/csv"}


@dataclass(frozen=True)
class DocPart:
    mime: str
    data: bytes


@dataclass(frozen=True)
class ModelResponse:
    text: str  # the model's raw JSON text
    model: str
    tokens_in: int = 0
    tokens_out: int = 0


class ModelClient(Protocol):
    def generate(
        self, *, step: str, model: str, system: str, document: DocPart, schema: dict[str, Any],
        user: str | None = None,
    ) -> ModelResponse: ...  # fmt: skip


@dataclass
class RecordedClient:
    steps: Mapping[str, Any]
    calls: list[tuple[str, str]] = field(default_factory=list)  # (step, model) in call order

    @classmethod
    def from_file(cls, path: Path | str) -> "RecordedClient":
        data = json.loads(Path(path).read_text("utf-8"))
        return cls(steps=data["steps"])

    def generate(self, *, step, model, system, document, schema, user=None) -> ModelResponse:
        self.calls.append((step, model))
        if step not in self.steps:
            raise KeyError(f"recorded fixture has no {step!r} step")
        answer = self.steps[step]
        return ModelResponse(answer if isinstance(answer, str) else json.dumps(answer), model)


class GeminiClient:
    """Live Gemini call with structured output. Not exercised in CI. One retry (docs/14 §8)."""

    def __init__(self, api_key: str | None = None, timeout_s: int = 90) -> None:
        from google import genai
        from google.genai import types

        key = api_key or os.environ.get("GEMINI_API_KEY")
        if not key:
            raise RuntimeError("GEMINI_API_KEY is not set")
        self._types = types
        self._client = genai.Client(
            api_key=key, http_options=types.HttpOptions(timeout=timeout_s * 1000)
        )

    def generate(self, *, step, model, system, document, schema, user=None) -> ModelResponse:
        types = self._types
        if document.mime in TEXT_MIMES:
            part = types.Part.from_text(text=document.data.decode("utf-8", errors="replace"))
        else:
            part = types.Part.from_bytes(data=document.data, mime_type=document.mime)
        config = types.GenerateContentConfig(
            system_instruction=system,
            temperature=0,
            response_mime_type="application/json",
            response_json_schema=schema,
        )
        contents = [part, user or "Read the attached document as instructed."]
        last: Exception | None = None
        for _ in range(2):
            try:
                resp = self._client.models.generate_content(
                    model=model, contents=contents, config=config
                )
                if resp.text:
                    usage = getattr(resp, "usage_metadata", None)
                    return ModelResponse(
                        resp.text,
                        model,
                        getattr(usage, "prompt_token_count", 0) or 0,
                        # thinking tokens are billed as output
                        (getattr(usage, "candidates_token_count", 0) or 0)
                        + (getattr(usage, "thoughts_token_count", 0) or 0),
                    )
                last = RuntimeError("model returned no text")
            except Exception as exc:  # network, quota, safety block: retry once, then raise
                last = exc
        raise RuntimeError(f"model call failed after one retry: {last}") from last


class RecordingClient:
    """Wraps a real client and keeps each answer, so `just extract-live --record` can save the
    run as a fixture. The saved file is marked `_synthetic: false`: it came from a real call."""

    def __init__(self, inner: ModelClient) -> None:
        self.inner = inner
        self.steps: dict[str, Any] = {}
        self.model: str | None = None

    def generate(self, *, step, model, system, document, schema, user=None) -> ModelResponse:
        resp = self.inner.generate(
            step=step, model=model, system=system, document=document, schema=schema, user=user
        )
        try:
            self.steps[step] = json.loads(resp.text)
        except json.JSONDecodeError:
            self.steps[step] = resp.text
        self.model = self.model or model
        return resp

    def save(self, path: Path | str, note: str) -> None:
        body = {"_synthetic": False, "_note": note, "model": self.model, "steps": self.steps}
        Path(path).write_text(json.dumps(body, indent=2, ensure_ascii=False) + "\n", "utf-8")
