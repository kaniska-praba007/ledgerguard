"""One manual, real model call on one file: `just extract-live <file> [--record]`.

Reads GEMINI_API_KEY, GEMINI_MODEL_EXTRACT and GEMINI_MODEL_ESCALATE from the environment (the
justfile loads the root .env; this script never opens it and never prints a key). Writes nothing to
the database. Prints the classification, each field with its confidence, the six rule results and
the Decision Card's verifier flags. With --record the model's raw answers are saved as a fixture,
`backend/tests/fixtures/model/recorded/<name>.json`, marked `_synthetic: false`: only record bills
that are synthetic or yours to keep in the repo (non-negotiable 4).
"""

import argparse
import mimetypes
import sys
from datetime import UTC, datetime
from hashlib import sha256
from pathlib import Path

from app.agents.config import ModelConfig, ModelNotConfigured
from app.agents.document import DocumentAgent
from app.agents.llm import GeminiClient, ModelClient, RecordingClient
from app.agents.metering import MeteredClient, ModelPaused
from app.rules.base import RuleContext
from app.rules.packs import load_packs
from app.rules.service import run_rules
from app.runtime.port import DocumentRequest

RECORDED_DIR = Path(__file__).resolve().parents[2] / "tests" / "fixtures" / "model" / "recorded"
MIME_FALLBACK = {".pdf": "application/pdf", ".csv": "text/csv", ".webp": "image/webp"}


def main(argv: list[str], client: ModelClient | None = None) -> int:
    ap = argparse.ArgumentParser(prog="extract-live")
    ap.add_argument("file", type=Path)
    ap.add_argument("--record", action="store_true", help="save the raw answers as a fixture")
    ap.add_argument("--name", help="fixture name (default: the file name without extension)")
    args = ap.parse_args(argv)

    data = args.file.read_bytes()
    mime = mimetypes.guess_type(args.file.name)[0] or MIME_FALLBACK.get(args.file.suffix.lower())
    if mime is None:
        print(f"cannot tell the MIME type of {args.file.name}", file=sys.stderr)
        return 2
    try:
        config = ModelConfig.from_env()
        inner = client or GeminiClient()
    except (ModelNotConfigured, RuntimeError) as exc:  # names the missing setting, never a value
        print(f"not configured: {exc} (see .env.example)", file=sys.stderr)
        return 2
    live = RecordingClient(MeteredClient(inner))  # the kill switch stops this too
    packs, today = load_packs(), datetime.now(UTC).date()
    req = DocumentRequest(
        document_id=0, client_id=0, sha256=sha256(data).hexdigest(), mime=mime, content=data,
        packs=packs, evaluated_on=today,
    )  # fmt: skip
    try:
        run = DocumentAgent(live, config).run(req)
    except ModelPaused as exc:
        print(f"no model call was made: {exc}", file=sys.stderr)
        return 2

    print(f"models: extract={config.extract} escalate={config.escalate}")
    print(f"classification: {dict(run.classification)}")
    if run.extraction:
        print("\nfields (value, confidence, uncertain):")
        for name, e in run.extraction.fields.items():
            if name == "line_items":
                for i, line in enumerate(e["value"], start=1):
                    shown = ", ".join(
                        f"{k}={v['value']!r}@{v['confidence']}" for k, v in line.items()
                    )
                    print(f"  line {i}: {shown}")
            elif e["value"] is not None or e["uncertain"]:
                flag = " UNCERTAIN" if e["uncertain"] else ""
                print(f"  {name}: {e['value']!r} @{e['confidence']}{flag}")
        ctx = RuleContext(run.extraction.fields, run.extraction.doc_type, packs, today)
        print("\nrules:")
        for o in run_rules(ctx, []):
            print(f"  {o.rule_id}: {o.status.value}{' (hedged)' if o.hedged else ''} - {o.message}")
    card = run.card
    print(f"\ncard {card['decision_id']}: action={card['proposed_action']['type']}")
    print(f"  confidence={card['confidence']} verifier={card['verifier']}")
    if args.record:
        name = args.name or args.file.stem
        RECORDED_DIR.mkdir(parents=True, exist_ok=True)
        out = RECORDED_DIR / f"{name}.json"
        live.save(out, f"Recorded from a real call on {args.file.name} on {today.isoformat()}")
        print(f"\nsaved fixture: {out}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main(sys.argv[1:]))
