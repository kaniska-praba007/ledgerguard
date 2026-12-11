"""S3: live drafts fell back because replies were cut off at the output token limit, and Gemini's
structured output. No real call is made."""

from types import SimpleNamespace

import pytest
from google.genai import types

from app.agents.budget import RunBudget
from app.agents.textmodel import GeminiText, RecordedText
from app.runtime.local import LocalRuntime
from app.scripts import draft_live
from tests.agent_helpers import LIBRARY, run, task_for
from tests.rule_helpers import PACKS


def test_s3_a_reply_has_room_for_the_models_thinking():
    budget = RunBudget.from_packs(PACKS, PACKS.settings_date())
    assert budget.max_output_tokens == 4096


def test_s3_a_cut_off_reply_is_named_as_such_and_never_used():
    cut_off = '{"text": "Hello, this is'
    runtime = LocalRuntime(model=RecordedText({"p-chase-r1-01": [cut_off]}))
    outcome = run(runtime, task_for())
    assert outcome.card["model"]["fallback"] is True
    assert "not complete JSON" in outcome.rejections[0].problems[0]


@pytest.mark.parametrize("prompt_id", sorted(draft_live.ACTIONS))
def test_s3_gemini_is_given_the_strict_output_schema(prompt_id):
    sent = []

    def generate_content(**call):
        sent.append(call["config"])
        return SimpleNamespace(text='{"text": "x"}', usage_metadata=None)

    gemini = GeminiText.__new__(GeminiText)  # no key, no client
    gemini.model, gemini._types = "stand-in", types
    gemini._client = SimpleNamespace(models=SimpleNamespace(generate_content=generate_content))
    run(LocalRuntime(model=gemini), draft_live.task_for(prompt_id, 0))
    assert sent[0].response_mime_type == "application/json"
    assert sent[0].response_json_schema == dict(LIBRARY[prompt_id].output_schema)
    assert sent[0].response_json_schema["additionalProperties"] is False
