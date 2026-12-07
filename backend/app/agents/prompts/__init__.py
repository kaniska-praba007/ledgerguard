"""Prompts are versioned files in this folder: `<id>.md`, ids like `p-extract-01`. A changed
prompt gets a new id; the id is stored on every extraction and Decision Card."""

from functools import cache
from pathlib import Path

HERE = Path(__file__).parent


@cache
def load_prompt(prompt_id: str) -> str:
    return (HERE / f"{prompt_id}.md").read_text("utf-8")
