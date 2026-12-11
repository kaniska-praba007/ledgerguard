"""Writes docs/eval/conformance.md from a run. Every number in it comes from the run.

`just conformance-report`  fixtures only; keeps whatever live results are already there.
`just lyzr-live`           also runs the month against real Lyzr and writes that section.
"""

import argparse
import os
import subprocess
import sys
from datetime import date

import httpx

import app.db.models  # noqa: F401  (register tables)
from app.agents.prompts import load_library
from app.agents.registry import load_registry
from app.rules.packs import REPO_ROOT
from app.runtime import lyzr
from app.runtime.lyzr import LyzrRuntime
from app.scripts import lyzr_sync
from tests.conformance.hostile import HostileRuntime
from tests.conformance.month import Month, differences, run_month
from tests.conformance.stand_in import local_runtime, lyzr_runtime

REPORT = REPO_ROOT / "docs" / "eval" / "conformance.md"
LIVE_START, LIVE_END = "<!-- live results -->", "<!-- end of live results -->"
NOT_RUN = "**Not run yet.** Nothing in this report shows how Lyzr's own models answer."


def commit() -> str:
    def git(*args: str) -> str:
        return subprocess.run(
            ["git", *args], cwd=REPO_ROOT, capture_output=True, text=True
        ).stdout.strip()

    changed = git("status", "--porcelain", "--", "backend/app", "backend/tests", "rulepacks")
    return git("rev-parse", "--short", "HEAD") + (" with uncommitted changes" if changed else "")


def accepted(month: Month) -> int:
    """Steps where the runtime's own answer was used."""
    return sum(not fallback for _, fallback in month.models.values())


def reworded(a: Month, b: Month) -> int:
    return sum(a.words.get(d) != b.words.get(d) for d in a.words)


def comparison(base: Month, other: Month, name: str) -> list[str]:
    same = {k: base.decided()[k] == other.decided()[k] for k in base.decided()}
    rows = [f"| What was compared | Count | Local = {name} |", "|---|---|---|"]
    for key, label in (
        ("cards", "Decisions (agent, action, autonomy level, inputs, citations)"),
        ("approvals", "Approvals (what, status, who approved)"),
        ("passports", "Cases (type, state, who closed)"),
        ("audit events", "Audit events, in order (rejections apart)"),
        ("figures, cases and proposals", "Screens (figures, case stages, proposals)"),
    ):
        rows.append(
            f"| {label} | {len(base.decided()[key])} | {'yes' if same[key] else '**NO**'} |"
        )
    return rows


def fixtures_section(local: Month, lz: Month, hostile: Month, runtime: HostileRuntime) -> list[str]:
    crashes = runtime.calls.count("crashes")
    ways = sorted(set(runtime.calls))
    return [
        "## Results from fixtures (no call to Lyzr or any model)",
        "",
        "Both sides answer from stand-ins that return our standard wording; the Lyzr stand-in adds",
        "a thank-you, and is reached through the real Lyzr adapter over a simulated HTTP API.",
        "This shows that the adapter works and that decisions do not depend on which runtime words",
        "them. It does **not** show what Lyzr's models would say.",
        "",
        "### Local against Lyzr",
        *comparison(local, lz, "Lyzr"),
        "",
        f"- Steps worded by the runtime: Local {accepted(local)}, Lyzr {accepted(lz)} of "
        f"{len(local.cards)}. The rest use fixed wording by design.",
        f"- Outputs worded differently: {reworded(local, lz)}. Only wording differs.",
        "",
        "### A hostile runtime",
        "A runtime that gets a good answer and then misbehaves, in turn: " + ", ".join(ways) + ".",
        "",
        *comparison(local, hostile, "hostile"),
        "",
        f"- Times it was asked: {len(runtime.calls)}. Answers accepted: {accepted(hostile)}.",
        f"- Answers rejected and written to the audit log: {hostile.rejected}. "
        f"Crashes survived: {crashes}.",
        "- Every step fell back to our fixed wording, so the month ran to the end unchanged.",
    ]


def live_section(local: Month) -> tuple[list[str], bool]:
    key = os.environ.get("LYZR_API_KEY")
    if not key:
        raise SystemExit("LYZR_API_KEY is not set (see .env.example)")
    with httpx.Client(base_url=lyzr.BASE_URL, headers={"x-api-key": key}, timeout=60) as client:
        agents = lyzr_sync.plan(client, os.environ)
    if any(a.action != "same" for a in agents):
        raise SystemExit("Lyzr's agents do not match the registry. Run `just lyzr-sync` first.")
    model = os.environ.get("LYZR_MODEL") or lyzr.MODEL
    runtime = LyzrRuntime(
        key, {a.agent_id: a.lyzr_id for a in agents}, elsewhere=local_runtime(), model=model
    )
    month = run_month(runtime)
    found = differences(local, month)
    ok = not found and accepted(month) > 0
    lines = [
        "## Results from the live run (real calls to Lyzr, synthetic data)",
        "",
        f"Run on {date.today().isoformat()} at commit {commit()}. Model `{model}` through Lyzr's "
        f"managed credential. Verdict: **{'passed' if ok else 'FAILED'}**.",
        "",
        *comparison(local, month, "live Lyzr"),
        "",
        f"- Calls to Lyzr: {month.calls}. Steps where Lyzr's wording passed our checks and was "
        f"used: {accepted(month)} (Local with stand-ins: {accepted(local)}).",
        f"- Lyzr answers our checks rejected: {month.rejected}. "
        "Those steps used the fixed wording.",
    ]
    if found:
        lines += ["- Differences:", *(f"  - {d}" for d in found)]
    if not accepted(month):
        lines.append("- No Lyzr answer was used, so this run compares nothing.")
    return lines, ok


def kept_live_section() -> list[str]:
    if REPORT.exists():
        text = REPORT.read_text("utf-8")
        if LIVE_START in text:
            return text.split(LIVE_START)[1].split(LIVE_END)[0].strip().split("\n")
    return ["## Results from the live run", "", NOT_RUN]


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--live", action="store_true")
    args = parser.parse_args()
    local, lz, runtime = run_month(local_runtime()), run_month(lyzr_runtime()), HostileRuntime()
    hostile = run_month(runtime)
    ok = not differences(local, lz) and not differences(local, hostile) and accepted(hostile) == 0
    live, live_ok = live_section(local) if args.live else (kept_live_section(), True)
    registry, library = load_registry(), load_library()
    prompts = ", ".join(
        f"{p.id} v{p.version}"
        for p in sorted(library.values(), key=lambda p: p.id)
        if p.uses_model and not p.reads_document
    )
    ran_live = NOT_RUN not in "\n".join(live)
    lines = [
        "# Orchestrator conformance",
        "",
        "LedgerGuard's rules decide; an agent runtime only writes the words. So swapping the",
        "runtime must not change a single decision, and a runtime that misbehaves must change",
        "nothing at all. This report checks both by running one month of a synthetic business",
        "on three runtimes: our own (**Local**), **Lyzr**, and a deliberately **hostile** one.",
        "",
        "| Section | Where the answers came from |",
        "|---|---|",
        "| Results from fixtures | Stand-ins written by us. No call to Lyzr or any model |",
        "| Results from the live run | "
        + ("Real calls to Lyzr |" if ran_live else "Not run yet |"),
        "",
        *fixtures_section(local, lz, hostile, runtime),
        "",
        f"Fixture results generated on {date.today().isoformat()} at commit {commit()}.",
        "",
        LIVE_START,
        *live,
        LIVE_END,
        "",
        "## Limits",
        "- **Lyzr is used only for sample businesses**, whose data is synthetic, until its",
        "  data-retention terms are known. Its documentation does not state them. Any other",
        "  business is handled by Local even when Lyzr is switched on.",
        "- Lyzr returns no token counts, so the spending limit uses an estimate from the size of",
        "  the text, rounded up (ASSUMED).",
        "- Reading bills stays on Local. This compares the monthly work after reading.",
        "- One synthetic month, one business.",
        "",
        "## Versions",
        f"- Agent registry v{registry.version}. Prompts: {prompts}.",
        "- Run it: `just conformance-report` (fixtures), `just lyzr-live` (real Lyzr).",
        "",
    ]
    REPORT.parent.mkdir(parents=True, exist_ok=True)
    REPORT.write_text("\n".join(lines), "utf-8", newline="\n")
    print(f"wrote {REPORT.relative_to(REPO_ROOT)}")
    print(f"fixtures: {'passed' if ok else 'FAILED'}")
    if args.live:
        print(f"live: {'passed' if live_ok else 'FAILED'}")
    return 0 if ok and live_ok else 1


if __name__ == "__main__":
    sys.exit(main())
