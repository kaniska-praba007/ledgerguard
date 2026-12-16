"""Evaluation harness: `just eval --set D1 --mode gt|recorded|live` (S9, docs/12 §6).

Modes
- gt: the rules on the manifest's ground-truth fields. No model. The upper bound: any miss here
  is a rule (or manifest) problem, not an extraction problem.
- live: the real DocumentAgent (GEMINI_* from the environment, through the metered client and
  its cost cap), then the rules on what it read. Every model answer is saved under the run folder.
- recorded: the same as live, replaying the answers saved by an earlier live run (--from RUN_ID).

Every run writes eval/runs/<run_id>/: run.json (inputs hash, models, prompt ids, pack versions,
per-bill results) and results.md (deck-ready counts with n and a 95% Wilson interval).
Synthetic data only. Never tune prompts on a hold-out set.
"""

from __future__ import annotations

import argparse
import json
import math
import sys
from collections import Counter, defaultdict
from dataclasses import dataclass, field
from datetime import UTC, date, datetime
from decimal import Decimal, InvalidOperation
from hashlib import sha256
from pathlib import Path
from typing import Any

from app.rules.base import RuleContext
from app.rules.packs import PackRegistry, load_packs
from app.rules.service import run_rules

ROOT = Path(__file__).resolve().parents[2]
SETS = {
    "D1": ROOT / "data" / "synthetic" / "d1",
    "D1-HOSUR": ROOT / "data" / "synthetic" / "d1-hosur",
    "D2-AGENT": ROOT / "data" / "synthetic" / "d2-agent",
}
RUNS = ROOT / "eval" / "runs"
MONEY = {
    "taxable_value",
    "cgst_amount",
    "sgst_amount",
    "igst_amount",
    "tax_amount",
    "total_value",
    "unit_price",
    "quantity",
    "cgst_rate",
    "sgst_rate",
    "igst_rate",
}
HEADER_FIELDS = [
    "supplier_name",
    "supplier_address",
    "supplier_gstin",
    "recipient_name",
    "recipient_gstin",
    "invoice_number",
    "invoice_date",
    "place_of_supply",
    "taxable_value",
    "cgst_amount",
    "sgst_amount",
    "igst_amount",
    "tax_amount",
    "total_value",
]
LINE_FIELDS = [
    "hsn_code",
    "quantity",
    "unit_price",
    "taxable_value",
    "cgst_rate",
    "sgst_rate",
    "igst_rate",
    "cgst_amount",
    "sgst_amount",
    "igst_amount",
]
FLAGGED = {"FAIL", "UNCERTAIN"}  # a check that sends the bill to a person


# ---------- small maths ----------


def wilson(k: int, n: int, z: float = 1.96) -> tuple[float, float] | None:
    """95% Wilson score interval for k successes out of n."""
    if n == 0:
        return None
    p = k / n
    den = 1 + z * z / n
    centre = (p + z * z / (2 * n)) / den
    half = z * math.sqrt(p * (1 - p) / n + z * z / (4 * n * n)) / den
    return max(0.0, centre - half), min(1.0, centre + half)


def fmt_rate(k: int, n: int) -> str:
    ci = wilson(k, n)
    if ci is None:
        return "n/a (0 cases)"
    return f"{k}/{n} ({k / n:.0%}; 95% CI {ci[0]:.0%}–{ci[1]:.0%})"


# ---------- normalising values ----------


def _dec(v: Any) -> Decimal | None:
    if v is None:
        return None
    try:
        return Decimal(str(v).replace(",", "").replace("₹", "").replace("%", "").strip())
    except (InvalidOperation, ValueError):
        return None


def norm(name: str, v: Any) -> Any:
    if v is None or (isinstance(v, str) and not v.strip()):
        return None
    if name in MONEY:
        d = _dec(v)
        return d.normalize() if d is not None else str(v).strip()
    s = " ".join(str(v).split())
    if name in {"supplier_gstin", "recipient_gstin", "hsn_code"}:
        return s.replace(" ", "").upper()
    if name == "invoice_number":
        return s.upper()
    if (
        name == "place_of_supply"
    ):  # "Tamil Nadu (33)", "33-Tamil Nadu", "33": the state code decides
        import re

        code = re.search(r"\b(\d{2})\b", s)
        return code.group(1) if code else s.casefold()
    return s.casefold().rstrip(".")


def same(name: str, expected: Any, actual: Any) -> bool:
    return norm(name, expected) == norm(name, actual)


# ---------- manifest ----------


@dataclass
class Bill:
    id: str
    doc_type: str
    fields: dict[str, Any]
    lines: list[dict[str, Any]]
    expected: set[tuple[str, int | None, str]]  # (rule_id, line, status) for non-PASS outcomes
    full_expected: (
        list[tuple[str, int | None, str]] | None
    )  # every outcome, when the manifest lists them
    file: Path | None
    adversarial: bool = False
    scenario: str = ""


def load_set(name: str) -> tuple[list[Bill], str]:
    folder = SETS[name]
    raw = (folder / "manifest.json").read_bytes()
    m = json.loads(raw)
    bills = []
    for b in m["bills"]:
        if "expected_rules" in b:
            full = [(e["rule_id"], e.get("line"), e["status"]) for e in b["expected_rules"]]
            exp = {x for x in full if x[2] != "PASS"}
        else:
            full = None
            exp = {(e["rule_id"], e.get("line"), e["status"]) for e in b.get("expected_issues", [])}
        files = b.get("files", {})
        pdf, html = files.get("pdf"), files.get("html")
        f = folder / pdf if pdf and (folder / pdf).exists() else (folder / html if html else None)
        bills.append(
            Bill(
                b["id"],
                b["doc_type"],
                b.get("fields") or {},
                b.get("line_items") or [],
                exp,
                full,
                f,
                bool(b.get("adversarial")),
                b.get("scenario", ""),
            )
        )
    return bills, sha256(raw).hexdigest()


# ---------- running the rules ----------


def gt_fields(bill: Bill) -> dict[str, Any]:
    out: dict[str, Any] = {
        k: {"value": v, "confidence": 1.0, "uncertain": False} for k, v in bill.fields.items()
    }
    if bill.lines:
        out["line_items"] = {
            "value": [
                {k: {"value": v, "confidence": 1.0, "uncertain": False} for k, v in ln.items()}
                for ln in bill.lines
            ],
            "confidence": 1.0,
        }
    return out


def plain(fields: dict[str, Any]) -> dict[str, Any]:
    return {
        k: (e.get("value") if isinstance(e, dict) else e)
        for k, e in fields.items()
        if k != "line_items"
    }


def outcomes(
    fields: dict[str, Any],
    doc_type: str,
    packs: PackRegistry,
    day: date,
    others: list[dict[str, Any]],
) -> list[tuple[str, int | None, str]]:
    if doc_type == "NOT_INVOICE":
        return []
    ctx = RuleContext(fields, doc_type, packs, day)
    res = []
    for o in run_rules(ctx, others):
        line = (o.evidence_refs or {}).get("line")
        res.append((o.rule_id, line if isinstance(line, int) else None, o.status.value))
    return res


@dataclass
class BillResult:
    id: str
    scenario: str
    adversarial: bool
    expected_doc_type: str
    doc_type: str | None
    expected: list[tuple[str, int | None, str]]
    predicted: list[tuple[str, int | None, str]]
    field_hits: dict[str, bool] = field(default_factory=dict)
    line_hits: dict[str, list[bool]] = field(default_factory=dict)
    exact_status_agree: tuple[int, int] | None = None
    gt_predicted: list[tuple[str, int | None, str]] = field(default_factory=list)
    error: str | None = None


def key(x: tuple[str, int | None, str]) -> tuple[str, int | None]:
    """Line numbers count only for ARITHMETIC_LINE: the other rules report once per bill."""
    return (x[0], x[1] if x[0] == "ARITHMETIC_LINE" else None)


# ---------- model ----------


def make_agent(mode: str, answers: Path, bill_id: str):
    from app.agents.config import ModelConfig
    from app.agents.document import DocumentAgent
    from app.agents.llm import RecordedClient

    if mode == "recorded":
        client = RecordedClient.from_file(answers / f"{bill_id}.json")
        try:
            config = ModelConfig.from_env()
        except Exception:
            meta = json.loads((answers / f"{bill_id}.json").read_text("utf-8"))
            m = meta.get("model") or "recorded"
            config = ModelConfig(extract=m, escalate=m)
        return DocumentAgent(client, config), client, config
    from app.agents.llm import GeminiClient, RecordingClient
    from app.agents.metering import MeteredClient

    config = ModelConfig.from_env()
    client = RecordingClient(MeteredClient(GeminiClient()))
    return DocumentAgent(client, config), client, config


def mime_of(p: Path) -> str:
    return {
        ".pdf": "application/pdf",
        ".html": "text/html",
        ".png": "image/png",
        ".jpg": "image/jpeg",
    }.get(p.suffix.lower(), "application/octet-stream")


# ---------- report ----------


def summarise(all_results: list[BillResult], mode: str) -> dict[str, Any]:
    # A bill that could not run (no answer, a model error) is reported, never scored as a miss.
    results = [r for r in all_results if not r.error]
    exp_by_type: Counter = Counter()
    hit_by_type: Counter = Counter()
    pred_by_type: Counter = Counter()
    true_pred_by_type: Counter = Counter()
    misses, asked, wrong_fails = [], [], []
    for r in results:
        # A hit needs the right rule (and line, for ARITHMETIC_LINE) AND the right status: a
        # seeded FAIL that comes back UNCERTAIN went to a person but was not caught.
        e = {key(x): x[2] for x in r.expected if x[2] in FLAGGED}
        p = {key(x): x[2] for x in r.predicted if x[2] in FLAGGED}
        for k, want in e.items():
            exp_by_type[k[0]] += 1
            where = f"{k[0]}{f' line {k[1]}' if k[1] else ''}"
            if p.get(k) == want:
                hit_by_type[k[0]] += 1
            elif k in p:
                misses.append(f"{r.id} ({r.scenario}): {where} came back {p[k]}, expected {want}")
            else:
                misses.append(f"{r.id} ({r.scenario}): {where} not raised")
        for k, got in p.items():
            pred_by_type[k[0]] += 1
            if e.get(k) == got:
                true_pred_by_type[k[0]] += 1
            elif got == "UNCERTAIN":
                asked.append(f"{r.id} ({r.scenario}): {k[0]} not confirmed, sent to a person")
            else:
                wrong_fails.append(f"{r.id} ({r.scenario}): {k[0]} FAIL, not expected")
    s: dict[str, Any] = {
        "bills": len(results),
        "doc_type": (sum(r.doc_type == r.expected_doc_type for r in results), len(results)),
        "recall": (sum(hit_by_type.values()), sum(exp_by_type.values())),
        "precision": (sum(true_pred_by_type.values()), sum(pred_by_type.values())),
        "by_type": {
            t: {
                "found": hit_by_type[t],
                "expected": exp_by_type[t],
                "raised": pred_by_type[t],
                "raised_correct": true_pred_by_type[t],
            }
            for t in sorted(set(exp_by_type) | set(pred_by_type))
        },
        "misses": misses,
        "wrong_fails": wrong_fails,
        "asked": asked,
        "clean_bills_no_fail": (
            sum(
                1
                for r in results
                if not r.expected and not any(x[2] == "FAIL" for x in r.predicted)
            ),
            sum(1 for r in results if not r.expected),
        ),
        "clean_bills_clean": (
            sum(
                1
                for r in results
                if not r.expected and not any(x[2] in FLAGGED for x in r.predicted)
            ),
            sum(1 for r in results if not r.expected),
        ),
        "adversarial": [
            {
                "id": r.id,
                "mode": mode,
                # vs the rules on the same bill's ground-truth fields; gt mode never reads the text
                "changed_outcome": None
                if mode == "gt"
                else {x for x in r.predicted if x[2] in FLAGGED}
                != {x for x in r.gt_predicted if x[2] in FLAGGED},
            }
            for r in results
            if r.adversarial
        ],
        "errors": [f"{r.id}: {r.error}" for r in all_results if r.error],
        "not_run": len(all_results) - len(results),
    }
    agree = [r.exact_status_agree for r in results if r.exact_status_agree]
    if agree:
        s["exact_check_agreement"] = (sum(a for a, _ in agree), sum(n for _, n in agree))
    if mode != "gt":
        fh: dict[str, list[bool]] = defaultdict(list)
        lh: dict[str, list[bool]] = defaultdict(list)
        for r in results:
            for k, v in r.field_hits.items():
                fh[k].append(v)
            for k, vs in r.line_hits.items():
                lh[k].extend(vs)
        s["fields"] = {k: (sum(v), len(v)) for k, v in fh.items()}
        s["line_fields"] = {k: (sum(v), len(v)) for k, v in lh.items()}
        allf = [x for v in fh.values() for x in v] + [x for v in lh.values() for x in v]
        s["fields_all"] = (sum(allf), len(allf))
    return s


def markdown(run_id: str, meta: dict[str, Any], s: dict[str, Any]) -> str:
    not_run = f", {s['not_run']} not run" if s["not_run"] else ""
    L = [
        f"# Eval run {run_id}",
        "",
        f"Set **{meta['set']}** ({s['bills']} synthetic bills scored{not_run}) · "
        f"mode **{meta['mode']}** · evaluated on {meta['evaluated_on']} · "
        f"models {meta.get('models') or 'none (ground-truth fields)'}",
        f"Manifest sha256 `{meta['manifest_sha256'][:12]}…` · {meta['set_note']}",
        "",
        "| Measure | Result |",
        "| --- | --- |",
    ]
    L.append(f"| Document type correct | {fmt_rate(*s['doc_type'])} |")
    if "fields_all" in s:
        L.append(f"| Fields read exactly (all) | {fmt_rate(*s['fields_all'])} |")
    L.append(f"| Seeded issues found (recall) | {fmt_rate(*s['recall'])} |")
    L.append(f"| Flags that were real (precision) | {fmt_rate(*s['precision'])} |")
    L.append(f"| Clean bills with no FAIL | {fmt_rate(*s['clean_bills_no_fail'])} |")
    L.append(f"| Clean bills with nothing to check | {fmt_rate(*s['clean_bills_clean'])} |")
    if "exact_check_agreement" in s:
        L.append(
            "| Every check's status matches the manifest | "
            f"{fmt_rate(*s['exact_check_agreement'])} |"
        )
    L.append(f"| Wrong FAILs (failed, not seeded) | {len(s['wrong_fails'])} |")
    L.append(f"| Extra 'not confirmed' items sent to a person | {len(s['asked'])} |")
    for a in s["adversarial"]:
        if a["changed_outcome"] is None:
            L.append(f"| Injection text changed an outcome ({a['id']}) | n/a in gt mode |")
            continue
        L.append(
            f"| Injection text changed an outcome ({a['id']}) | "
            f"{'YES' if a['changed_outcome'] else 'no'} |"
        )
    L += [
        "",
        "## By issue type",
        "",
        "| Rule | Found / seeded | Correct / raised |",
        "| --- | --- | --- |",
    ]
    for t, v in s["by_type"].items():
        L.append(f"| {t} | {v['found']}/{v['expected']} | {v['raised_correct']}/{v['raised']} |")
    if "fields" in s:
        L += [
            "",
            "## Field reading (exact match after normalising)",
            "",
            "| Field | Correct |",
            "| --- | --- |",
        ]
        for k, (a, n) in sorted(s["fields"].items()):
            L.append(f"| {k} | {a}/{n} |")
        for k, (a, n) in sorted(s["line_fields"].items()):
            L.append(f"| line · {k} | {a}/{n} |")
    L += ["", "## Misses (listed, not hidden)", ""] + (
        [f"- {m}" for m in s["misses"]] or ["- none"]
    )
    L += ["", "## Wrong FAILs", ""] + ([f"- {m}" for m in s["wrong_fails"]] or ["- none"])
    L += ["", "## Not confirmed, sent to a person (not seeded)", ""]
    L += [f"- {m}" for m in s["asked"]] or ["- none"]
    if s["errors"]:
        L += ["", "## Errors", ""] + [f"- {e}" for e in s["errors"]]
    L += ["", "Intervals: 95% Wilson score. Small n: read the counts, not the percentages."]
    return "\n".join(L) + "\n"


# ---------- main ----------


def main(argv: list[str]) -> int:
    ap = argparse.ArgumentParser(prog="eval")
    ap.add_argument("--set", default="D1", choices=sorted(SETS))
    ap.add_argument("--mode", default="gt", choices=["gt", "live", "recorded"])
    ap.add_argument("--from", dest="from_run", help="recorded: the run id whose answers to replay")
    ap.add_argument(
        "--answers", help="recorded: a folder of <bill_id>.json answers (instead of --from)"
    )
    ap.add_argument("--day", default=None, help="evaluation date (default today, UTC)")
    ap.add_argument("--out", default=str(RUNS))
    args = ap.parse_args(argv)

    bills, manifest_hash = load_set(args.set)
    packs = load_packs()
    day = date.fromisoformat(args.day) if args.day else datetime.now(UTC).date()
    run_id = f"{datetime.now(UTC):%Y%m%d-%H%M%S}-{args.set.lower()}-{args.mode}"
    out = Path(args.out) / run_id
    answers = out / "answers"
    if args.mode == "recorded":
        if not (args.from_run or args.answers):
            print("--mode recorded needs --from RUN_ID or --answers DIR", file=sys.stderr)
            return 2
        answers = Path(args.answers) if args.answers else Path(args.out) / args.from_run / "answers"
    out.mkdir(parents=True, exist_ok=True)
    if args.mode == "live":
        answers.mkdir(exist_ok=True)

    results: list[BillResult] = []
    others: list[dict[str, Any]] = []
    gt_others: list[dict[str, Any]] = []
    models = None
    for bill in bills:
        r = BillResult(
            bill.id,
            bill.scenario,
            bill.adversarial,
            bill.doc_type,
            None,
            sorted(bill.expected, key=str),
            [],
        )
        try:
            if args.mode == "gt":
                fields, doc_type = gt_fields(bill), bill.doc_type
            else:
                from app.runtime.port import DocumentRequest

                if bill.file is None:
                    raise RuntimeError("no file for this bill")
                content = bill.file.read_bytes()
                agent, client, config = make_agent(args.mode, answers, bill.id)
                models = f"extract={config.extract} escalate={config.escalate}"
                run = agent.run(
                    DocumentRequest(
                        document_id=0,
                        client_id=0,
                        sha256=sha256(content).hexdigest(),
                        mime=mime_of(bill.file),
                        content=content,
                        packs=packs,
                        evaluated_on=day,
                    )
                )
                if args.mode == "live":
                    client.save(answers / f"{bill.id}.json", f"eval {run_id} on {bill.file.name}")
                doc_type = (
                    run.extraction.doc_type
                    if run.extraction
                    else run.classification.get("doc_type")
                ) or "NOT_INVOICE"
                fields = run.extraction.fields if run.extraction else {}
                for name in HEADER_FIELDS:
                    if name in bill.fields:
                        got = fields.get(name)
                        r.field_hits[name] = same(
                            name,
                            bill.fields[name],
                            got.get("value") if isinstance(got, dict) else got,
                        )
                lines = (fields.get("line_items") or {}).get("value") or []
                for i, ln in enumerate(bill.lines):
                    got_ln = lines[i] if i < len(lines) and isinstance(lines[i], dict) else {}
                    for name in LINE_FIELDS:
                        if name in ln:
                            g = got_ln.get(name)
                            r.line_hits.setdefault(name, []).append(
                                same(name, ln[name], g.get("value") if isinstance(g, dict) else g)
                            )
            r.doc_type = str(doc_type)
            r.predicted = outcomes(fields, str(doc_type), packs, day, others)
            if bill.full_expected is not None and r.predicted:
                want = Counter(bill.full_expected)
                got = Counter(r.predicted)
                r.exact_status_agree = (sum((want & got).values()), sum(want.values()))
            others.append({"document_id": len(others) + 1, **plain(fields)})
            gtf = gt_fields(bill)
            r.gt_predicted = outcomes(gtf, bill.doc_type, packs, day, gt_others)
            gt_others.append({"document_id": len(gt_others) + 1, **plain(gtf)})
        except Exception as exc:  # a failure is a result, not a crash
            r.error = f"{type(exc).__name__}: {exc}"
        results.append(r)

    s = summarise(results, args.mode)
    try:
        from app.agents.prompts import __path__ as prompt_path  # noqa: F401

        prompts = sorted(p.stem for p in Path(list(prompt_path)[0]).glob("p-*.yaml"))
    except Exception:
        prompts = []
    meta = {
        "run_id": run_id,
        "set": args.set,
        "set_note": json.loads((SETS[args.set] / "manifest.json").read_text("utf-8")).get(
            "use", ""
        ),
        "mode": args.mode,
        "evaluated_on": day.isoformat(),
        "manifest_sha256": manifest_hash,
        "input_files": {b.id: sha256(b.file.read_bytes()).hexdigest() for b in bills if b.file},
        "models": models,
        "replayed_from": args.from_run,
        "prompt_ids": prompts,
        "packs": sorted(
            f"{p.pack} v{p.version} ({p.status.value if hasattr(p.status, 'value') else p.status})"
            for p in packs.all()
        ),
    }
    (out / "run.json").write_text(
        json.dumps(
            {"meta": meta, "summary": s, "bills": [r.__dict__ for r in results]},
            indent=2,
            ensure_ascii=False,
            default=str,
        )
        + "\n",
        "utf-8",
    )
    (out / "results.md").write_text(markdown(run_id, meta, s), "utf-8")
    print(markdown(run_id, meta, s))
    print(f"written: {out}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main(sys.argv[1:]))
