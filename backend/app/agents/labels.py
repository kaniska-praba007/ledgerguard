"""What each fact is called, and what each piece of the month's work is called, in four
languages: for the facts shown under an AI-written text. ta, kn and hi await native review."""

from functools import cache
from pathlib import Path

import yaml

LANGS = ("en", "ta", "kn", "hi")


@cache
def _table() -> dict[str, dict[str, list[str]]]:
    return yaml.safe_load((Path(__file__).parent / "labels.yaml").read_text("utf-8"))


def label(name: str, lang: str) -> str:
    return _table()["facts"][name][LANGS.index(lang)]


def labelled(name: str) -> bool:
    return name in _table()["facts"]


def run_name(run_kind: str, lang: str) -> str:
    runs = _table()["runs"]
    return runs.get(run_kind.lower(), runs["other"])[LANGS.index(lang)]
