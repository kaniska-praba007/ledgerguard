"""Upload three SYNTHETIC D1 bills to a deployed API, for the demo client.

Usage: python -m app.scripts.demo_upload https://<host> [--client-id 1] [--process]

Safe to repeat: identical bytes come back as the existing document. --process also starts a run
for each one (live model calls). Uploads and runs count towards the hourly rate limits.
"""

import argparse
import sys
from pathlib import Path

import httpx

BILLS_DIR = Path(__file__).resolve().parents[3] / "data" / "synthetic" / "d1"
BILLS = ("d1-001.pdf", "d1-004.pdf", "d1-012.pdf")
TIMEOUT_SECONDS = 120  # a spun-down free service takes about a minute to wake


def upload(http: httpx.Client, client_id: int, process: bool) -> None:
    http.get("/health").raise_for_status()
    params = {"client_id": client_id}
    files = [("files", (n, (BILLS_DIR / n).read_bytes(), "application/pdf")) for n in BILLS]
    response = http.post("/documents", params=params, files=files)
    response.raise_for_status()
    for name, item in zip(BILLS, response.json()["items"], strict=True):
        doc_id = item["document"]["id"]
        note = " (already there)" if item["duplicate_of"] else ""
        print(f"{name}: document {doc_id}{note}")
        if process:
            run = http.post(f"/documents/{doc_id}/process", params=params)
            if run.status_code != 409:  # 409: a run is already going
                run.raise_for_status()
            print(f"  processing; see /documents/{doc_id}/results?client_id={client_id}")


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("url", help="base URL of the deployed API")
    parser.add_argument("--client-id", type=int, default=1, help="printed by `just seed`")
    parser.add_argument("--process", action="store_true")
    args = parser.parse_args(sys.argv[1:] if argv is None else argv)
    try:
        with httpx.Client(base_url=args.url.rstrip("/"), timeout=TIMEOUT_SECONDS) as http:
            upload(http, args.client_id, args.process)
    except httpx.HTTPStatusError as exc:
        print(f"FAILED: {exc.response.status_code} {exc.response.text[:300]}")
        return 1
    except httpx.HTTPError as exc:
        print(f"FAILED: {type(exc).__name__}: {exc}")
        return 1
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
