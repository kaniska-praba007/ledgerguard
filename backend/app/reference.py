"""Official reference data: data/reference/<name>/v<N>/ holds `data.csv.gz`, a trimmed copy of a
downloaded file, and `manifest.yaml` saying where it came from, when, and the SHA-256 of both.
The originals are not in git. A data file that does not match its manifest is refused.

Lookups only: the API shows them to a person; no rule uses them, so nothing passes or fails on
them.
"""

import csv
import gzip
import io
from functools import lru_cache
from hashlib import sha256
from pathlib import Path
from typing import Any

import yaml

from app.rules.gstin import STATES_PACK
from app.rules.packs import REPO_ROOT, PackRegistry

ROOT = REPO_ROOT / "data" / "reference"
HSN = "hsn_sac"
PINCODES = "pincodes"


class DatasetError(Exception):
    pass


def latest(name: str, root: Path = ROOT) -> tuple[dict[str, Any], list[dict[str, str]]]:
    """The newest version of a dataset: its manifest and rows."""
    versions = sorted((root / name).glob("v*"), key=lambda p: int(p.name[1:]))
    if not versions:
        raise DatasetError(f"no version of dataset {name}")
    manifest = yaml.safe_load((versions[-1] / "manifest.yaml").read_text("utf-8"))
    data = (versions[-1] / manifest["file"]).read_bytes()
    if sha256(data).hexdigest() != manifest["file_sha256"]:
        raise DatasetError(f"{name} {versions[-1].name}: the data file does not match its hash")
    rows = list(csv.DictReader(io.StringIO(gzip.decompress(data).decode("utf-8"))))
    return manifest, rows


@lru_cache
def _hsn() -> dict[str, str]:
    return {r["code"]: r["description"] for r in latest(HSN)[1]}


@lru_cache
def _pincodes() -> tuple[dict[str, set[str]], dict[str, list[str]]]:
    manifest, rows = latest(PINCODES)
    states: dict[str, set[str]] = {}
    for r in rows:
        states.setdefault(r["pincode"], set()).add(r["state"])
    return states, manifest["state_aliases"]


def hsn_description(code: str) -> str | None:
    """The official description of exactly this HSN or SAC code, e.g. "6907". None if the
    directory has no such code: a shorter heading is not substituted."""
    return _hsn().get(code.strip())


def pincode_state_codes(pincode: str, packs: PackRegistry) -> set[str]:
    """The GST State codes (from `gst.state_codes`) of the post offices with this pincode.
    Empty: the pincode is not in the directory. Some pincodes cross a State border."""
    by_pincode, aliases = _pincodes()
    pack = packs.versions(STATES_PACK)[-1]
    code_of = {name.upper(): str(code) for code, name in pack.value["states"].items()}
    codes: set[str] = set()
    for state in by_pincode.get(pincode.strip(), ()):
        codes.update(aliases.get(state) or ([code_of[state]] if state in code_of else []))
    return codes


def address_matches_gstin(pincode: str, gstin_state_code: str, packs: PackRegistry) -> bool | None:
    """Is the State of this address the GSTIN's State? None: the pincode is not known."""
    codes = pincode_state_codes(pincode, packs)
    return gstin_state_code in codes if codes else None
