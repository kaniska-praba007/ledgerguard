"""rulepacks/manifest.sha256: the fingerprint of every released pack file (#25).

A released version is never edited: a change is a new version. `python -m app.rules.manifest`
adds the lines for new files and leaves every existing line as it is.
"""

from hashlib import sha256
from pathlib import Path

from app.rules.packs import DEFAULT_PACK_DIR

NAME = "manifest.sha256"


def fingerprint(path: Path) -> str:
    return sha256(path.read_bytes().replace(b"\r\n", b"\n")).hexdigest()  # same on Windows


def files(folder: Path = DEFAULT_PACK_DIR) -> dict[str, str]:
    return {p.relative_to(folder).as_posix(): fingerprint(p) for p in folder.rglob("*.yaml")}


def listed(folder: Path = DEFAULT_PACK_DIR) -> dict[str, str]:
    path = folder / NAME
    lines = path.read_text("utf-8").splitlines() if path.exists() else []
    return {name: digest for digest, name in (line.split("  ", 1) for line in lines if line)}


def add_new(folder: Path = DEFAULT_PACK_DIR) -> list[str]:
    known = listed(folder)
    new = {name: digest for name, digest in files(folder).items() if name not in known}
    every = known | new
    text = "".join(f"{every[name]}  {name}\n" for name in sorted(every))
    (folder / NAME).write_text(text, "utf-8", newline="\n")
    return sorted(new)


if __name__ == "__main__":
    added = add_new()
    print(f"{len(added)} added: {', '.join(added)}" if added else "nothing to add")
