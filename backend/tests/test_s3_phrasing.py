"""S3: Ask Kaaval's clauses read as sentences, one date style, and a small thinking budget."""

from types import SimpleNamespace

import pytest
from google.genai import types

from app.agents import slots
from app.agents.draft_checks import DraftFacts, fact_problems
from app.agents.textmodel import GeminiText, text_model_from_env
from app.dates import day_text
from app.passports.ask import texts

PHRASES = {k: v.format(value="X") for k, v in texts()["en"]["phrases"].items() if "{value}" in v}


def test_s3_ask_reads_as_a_sentence():
    filled = slots.fill(
        "This month, {to_pay} and {pay_by}.",
        {
            "to_pay": "the tax to pay is ₹31,600",
            "pay_by": "the last day to pay it is 20 Dec 2026",
        },
    )
    assert filled == (
        "This month, the tax to pay is ₹31,600 and the last day to pay it is 20 Dec 2026."
    )
    assert slots.fill("{a}. {a}.", {"a": "the tax is ₹1"}) == "The tax is ₹1. The tax is ₹1."
    assert slots.fill("{a} is here.", {"a": "0457"}) == "0457 is here."


@pytest.mark.parametrize("lang", ["en", "ta", "kn", "hi"])
def test_s3_ask_has_a_clause_for_every_fact_in_every_language(lang):
    assert set(texts()[lang]["phrases"]) == set(texts()["en"]["phrases"])
    assert not any(
        ":" in p.split("{")[0] for k, p in texts()[lang]["phrases"].items() if k in PHRASES
    )


def test_s3_one_date_style():
    assert day_text("2026-12-20") == "20 Dec 2026"
    assert day_text("2027-01-09") == "9 Jan 2027"


def test_s3_a_written_date_is_still_checked_against_the_facts():
    facts = DraftFacts(dates=("2026-12-11",))
    assert fact_problems("Please add it by 11 Dec 2026.", facts, (), "en") == []
    assert fact_problems("Please add it by 12 Dec 2026.", facts, (), "en")
    assert fact_problems("Please add it in December.", facts, (), "en")


def sent_config(model: str, prompt_id: str, level: str = "low"):
    sent = []

    def generate_content(**call):
        sent.append(call["config"])
        return SimpleNamespace(text='{"text": "x"}', usage_metadata=None)

    gemini = GeminiText.__new__(GeminiText)  # no key, no client
    gemini.model, gemini._types, gemini.thinking_level = model, types, level
    gemini._client = SimpleNamespace(models=SimpleNamespace(generate_content=generate_content))
    gemini.complete(prompt_id=prompt_id, system="s", user="u", schema={}, max_output_tokens=4096)
    return sent[0]


@pytest.mark.parametrize("prompt_id", ["p-chase-r1-01", "p-why-01", "p-ask-02"])
def test_s3_writing_prompts_think_little_and_keep_the_output_ceiling(prompt_id):
    config = sent_config("gemini-3.8-flash", prompt_id)
    assert config.thinking_config.thinking_level == types.ThinkingLevel.LOW
    assert config.max_output_tokens == 4096


@pytest.mark.parametrize(
    ("model", "prompt_id", "level"),
    [
        ("gemini-3.8-flash", "p-reply-reader-01", "low"),
        ("gemini-2.5-flash", "p-why-01", "low"),  # earlier models reject the setting
        ("gemini-3.8-flash", "p-why-01", ""),
    ],
)
def test_s3_thinking_is_left_alone_otherwise(model, prompt_id, level):
    assert sent_config(model, prompt_id, level).thinking_config is None


def test_s3_thinking_level_comes_from_the_environment():
    env = {"GEMINI_API_KEY": "k", "GEMINI_MODEL_TEXT": "gemini-3.8-flash"}
    assert text_model_from_env(env).models[0].thinking_level == "low"
    env["GEMINI_TEXT_THINKING_LEVEL"] = "minimal"
    assert text_model_from_env(env).models[0].thinking_level == "minimal"
