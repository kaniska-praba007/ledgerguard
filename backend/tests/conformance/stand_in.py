"""Stand-in models for CI: SYNTHETIC, no call to anyone. They answer with our own standard
wording, read back from the question; the Lyzr one adds a thank-you, so that its wording differs
from Local's while every fact stays the same.

`lyzr_transport` plays Lyzr's API over HTTP, in the documented request and answer shapes, so the
real adapter runs end to end.
"""

import json
import re
from pathlib import Path

import httpx

from app.agents import slots
from app.agents.prompts import load_library
from app.agents.registry import load_registry
from app.agents.textmodel import TextReply
from app.runtime.local import LocalRuntime
from app.runtime.lyzr import LyzrRuntime

FACTS = re.compile(r"<<<DATA facts (\w+)\n(.*?)\nEND facts \1>>>", re.DOTALL)
THANKS = {"en": " Thank you.", "ta": " நன்றி.", "kn": " ಧನ್ಯವಾದಗಳು.", "hi": " धन्यवाद।"}
FIXTURES = Path(__file__).resolve().parents[1] / "fixtures" / "lyzr"


def answer(prompt_id: str, message: str, extra: dict[str, str]) -> str:
    prompt = load_library()[prompt_id]
    values = json.loads(FACTS.search(message).group(2))
    found = re.search(r'language "(\w\w)"', message)
    lang = found.group(1) if found else "en"
    if prompt.reads_claims:
        return json.dumps({"claims": []})
    text = prompt.fallback[lang]["text"]
    if slots.RULE not in message:  # else: our wording with the names left in, as asked
        text = text.format_map(values)
    return json.dumps({"text": text + extra.get(lang, "")}, ensure_ascii=False)


class StandInText:
    """For LocalRuntime."""

    def complete(self, *, prompt_id, system, user, schema, max_output_tokens) -> TextReply:
        text = answer(prompt_id, f"{system}\n{user}", {})
        return TextReply(text, "stand-in", "stand-in", 100, 50)


def local_runtime() -> LocalRuntime:
    return LocalRuntime(model=StandInText())


def _prompt_asked(message: str) -> str:
    """Which prompt a message came from: it opens with that prompt's system text and holds its
    answer schema and every field it needs. Of several, the one that asks for most fields."""
    values = json.loads(FACTS.search(message).group(2))
    fits = [
        p for p in load_library().values()
        if p.uses_model and not p.reads_document
        and message.startswith(p.system)
        and json.dumps(p.output_schema) in message
        and set(p.input_schema.get("required", ())) <= set(values)
    ]  # fmt: skip
    if not fits:
        raise AssertionError("a message that matches no prompt")
    return max(fits, key=lambda p: len(p.input_schema.get("required", ()))).id


def lyzr_transport(asked: list[dict]) -> httpx.MockTransport:
    envelope = json.loads((FIXTURES / "chat_response.json").read_text("utf-8"))

    def handle(request: httpx.Request) -> httpx.Response:
        body = json.loads(request.content)
        asked.append(body)
        text = answer(_prompt_asked(body["message"]), body["message"], THANKS)
        return httpx.Response(200, json={**envelope, "response": text})

    return httpx.MockTransport(handle)


def lyzr_runtime(asked: list[dict] | None = None) -> LyzrRuntime:
    ids = {agent_id: f"fixture-{agent_id}" for agent_id in load_registry().agents}
    client = httpx.Client(transport=lyzr_transport([] if asked is None else asked))
    return LyzrRuntime("fixture-key", ids, elsewhere=local_runtime(), client=client)
