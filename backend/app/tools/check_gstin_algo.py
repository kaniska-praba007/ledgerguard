"""`just check-gstin-algo`: test the pack's GSTIN check algorithm against GSTINs the team supplies.

Reads `data/private/gstins.txt` (gitignored, one GSTIN per line, from the team's own purchase
bills). Prints ONLY counts, never a GSTIN, and writes nothing. Exit code 0 when every line passes.
If the file is absent or empty it says so and exits 2: nothing is verified, and the pack stays
UNVERIFIED either way until a CA confirms (plan risk 7)."""

import sys
from pathlib import Path

from app.rules.gstin import ALGORITHMS
from app.rules.packs import load_packs

DEFAULT_FILE = Path(__file__).resolve().parents[3] / "data" / "private" / "gstins.txt"


def main(path: Path = DEFAULT_FILE) -> int:
    pack = load_packs().versions("gst.gstin_format")[-1]
    algo = pack.value["checksum_algorithm"]
    if not path.exists():
        print(f"{path} not found: nothing checked, {pack.pack} stays UNVERIFIED.")
        return 2
    lines = [x.strip().upper() for x in path.read_text("utf-8").splitlines() if x.strip()]
    if not lines:
        print(f"{path} is empty: nothing checked.")
        return 2
    compute = ALGORITHMS[algo["algorithm"]]
    cut = algo["payload_length"]
    good = [
        x
        for x in lines
        if len(x) == pack.value["total_length"] and compute(x[:cut], algo) == x[cut:]
    ]
    print(
        f"{algo['algorithm']}: {len(good)} of {len(lines)} GSTINs match the pack's check character."
    )
    if len(good) == len(lines):
        print("All match. Record the count and date in the pack's `verification` block by hand;")
        print("the pack stays UNVERIFIED until a CA confirms.")
        return 0
    print("Some do not match: do not mark the algorithm verified.")
    return 1


if __name__ == "__main__":
    sys.exit(main())
