"""The GSTINs we made up (sample business, synthetic bills, tests). They are never sent to the
live provider: a made-up GSTIN can belong to a real business.

synthetic_gstins.txt is checked in; a test fails if a GSTIN in the repo's synthetic data is
missing from it. Regenerate with `just gstin-synthetic-list`.
"""

import re
from functools import lru_cache
from pathlib import Path

LIST = Path(__file__).with_name("synthetic_gstins.txt")
# Wider than the real format on purpose: some synthetic ones break it deliberately.
LOOKS_LIKE = re.compile(r"(?<![0-9A-Z])\d{2}[A-Z]{5}\d{4}[A-Z][0-9A-Z]{3}(?![0-9A-Z])")
SCANNED = ("data/synthetic", "web/src", "backend/app", "backend/tests", "rulepacks")
SUFFIXES = {".json", ".csv", ".py", ".ts", ".tsx", ".yaml", ".yml", ".md", ".html", ".txt"}


@lru_cache
def synthetic_gstins() -> frozenset[str]:
    return frozenset(LIST.read_text("utf-8").split())


def gstins_in_repo(root: Path) -> set[str]:
    found: set[str] = set()
    for folder in SCANNED:
        for path in (root / folder).rglob("*"):
            if path.suffix.lower() in SUFFIXES and path.is_file() and path != LIST:
                found.update(LOOKS_LIKE.findall(path.read_text("utf-8", errors="ignore")))
    return found


if __name__ == "__main__":
    from app.rules.packs import REPO_ROOT

    values = sorted(gstins_in_repo(REPO_ROOT) | set(synthetic_gstins() if LIST.exists() else ()))
    LIST.write_text("\n".join(values) + "\n", "utf-8", newline="\n")
    print(f"{len(values)} synthetic GSTINs listed")
