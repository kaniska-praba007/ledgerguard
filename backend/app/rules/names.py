"""A rule as a person reads it: its name, where it comes from, and its version, in place of the
internal pack id. The words are in rule_names.yaml."""

from functools import cache
from pathlib import Path

import yaml


@cache
def _names() -> dict:
    return yaml.safe_load((Path(__file__).parent / "rule_names.yaml").read_text("utf-8"))


def rule_name(pack_id: str, version: int | str) -> str:
    """ "GST rate list (CGST notification 9/2025), v3". A rule learned from a person's answers
    has no pack; a pack nobody has named yet keeps its id."""
    if pack_id.startswith("learned:"):
        return f"A rule learned from your answer, v{version}"
    entry = _names().get(pack_id)
    if entry is None:
        return f"{pack_id}, v{version}"
    source = entry.get("versions", {}).get(int(version), entry["source"])
    return f"{entry['name']} ({source}), v{version}"
