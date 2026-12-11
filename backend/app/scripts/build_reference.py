"""Trim the downloaded official files into data/reference/ (app/reference.py).

`just build-reference <folder>` with HSN-directory.xlsx and Pincode-directory.csv in it. Each run
writes the version given; a released version is never edited, a newer download is the next one.
"""

import argparse
import csv
import gzip
import io
from datetime import date
from hashlib import sha256
from pathlib import Path

import yaml
from openpyxl import load_workbook

from app.reference import HSN, PINCODES, ROOT

# The directory's State names that are spelled differently from `gst.state_codes`.
STATE_ALIASES = {
    "ANDAMAN AND NICOBAR ISLANDS": ["35"],
    "THE DADRA AND NAGAR HAVELI AND DAMAN AND DIU": ["25", "26"],
}


def hsn_rows(path: Path) -> list[tuple[str, str]]:
    book = load_workbook(path, read_only=True, data_only=True)
    rows: dict[str, str] = {}
    for sheet in ("HSN_MSTR", "SAC_MSTR"):
        cells = book[sheet].iter_rows(values_only=True)
        next(cells)  # header
        for code, description, *_ in cells:
            if code is not None and description:
                rows[str(code).strip()] = " ".join(str(description).split())
    return sorted(rows.items())


def pincode_rows(path: Path) -> list[tuple[str, str, str]]:
    with path.open(encoding="utf-8-sig", newline="") as f:
        return sorted(
            {
                (r["pincode"].strip(), r["district"].strip(), r["statename"].strip())
                for r in csv.DictReader(f)
                if r["statename"].strip() != "NA"
            }
        )


def write(name: str, version: int, header: tuple, rows: list, original: Path, extra: dict) -> None:
    out = ROOT / name / f"v{version}"
    out.mkdir(parents=True, exist_ok=False)
    text = io.StringIO()
    writer = csv.writer(text, lineterminator="\n")
    writer.writerow(header)
    writer.writerows(rows)
    data = gzip.compress(text.getvalue().encode("utf-8"), mtime=0)
    (out / "data.csv.gz").write_bytes(data)
    manifest = {
        "dataset": f"reference.{name}",
        "version": version,
        "status": "UNVERIFIED",
        "source": {
            "url": extra.pop("url"),
            "citation": extra.pop("citation"),
            "original_file": original.name,
            "fetched_at": extra.pop("fetched_at"),
            "sha256": sha256(original.read_bytes()).hexdigest(),
        },
        "file": "data.csv.gz",
        "file_sha256": sha256(data).hexdigest(),
        "rows": len(rows),
        **extra,
    }
    (out / "manifest.yaml").write_text(
        yaml.safe_dump(manifest, sort_keys=False, width=96), "utf-8", newline="\n"
    )
    print(f"{name} v{version}: {len(rows)} rows, {len(data) // 1024} KB")


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("folder", type=Path)
    parser.add_argument("--downloaded", type=date.fromisoformat, required=True)
    parser.add_argument("--version", type=int, default=1)
    args = parser.parse_args()
    day = args.downloaded.isoformat()

    hsn = args.folder / "HSN-directory.xlsx"
    write(HSN, args.version, ("code", "description"), hsn_rows(hsn), hsn, {
        "url": "https://services.gst.gov.in/services/searchhsnsac",
        "citation": "GST portal, Search HSN Code, 'Download HSN Directory in Excel Format' "
        "(sheets HSN_MSTR and SAC_MSTR). Downloaded by hand. No licence text seen.",
        "fetched_at": day,
    })  # fmt: skip

    pins = args.folder / "Pincode-directory.csv"
    write(PINCODES, args.version, ("pincode", "district", "state"), pincode_rows(pins), pins, {
        "url": "https://data.gov.in/resource/all-india-pincode-directory-till-last-month",
        "citation": "Department of Posts, All India Pincode Directory, data.gov.in. Downloaded "
        "by hand. Rows with State 'NA' are left out.",
        "fetched_at": day,
        "licence": "Government Open Data License - India (as reported; the licence page was "
        "not read). Attribution: Department of Posts, data.gov.in.",
        "state_aliases": STATE_ALIASES,
    })  # fmt: skip


if __name__ == "__main__":
    main()
