"""Writes docs/eval/conformance.md from a run. Every number in it comes from the run.

`just conformance-report`  fixtures only; keeps whatever live results are already there.
`just lyzr-live`           also runs the month against real Lyzr and writes that section.
"""

import argparse
import os
import subprocess
import sys
import uuid
from collections import Counter
from datetime import date
from decimal import Decimal

import httpx

import app.db.models  # noqa: F401  (register tables)
from app.agents.prompts import load_library
from app.agents.registry import load_registry
from app.rules.packs import REPO_ROOT
from app.runtime import lyzr
from app.runtime.lyzr import LyzrRuntime
from app.scripts import lyzr_sync
from tests.conformance.hostile import HostileRuntime
from tests.conformance.month import Month, differences, every_difference, run_month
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


COMPARED = (
    ("cards", "Decisions (agent, action, autonomy level, inputs, citations)"),
    ("approvals", "Approvals (what, status, who approved)"),
    ("passports", "Cases (type, state, who closed)"),
    ("audit events", "Audit events, in order (rejections apart)"),
    ("figures, cases and proposals", "Screens (figures, case stages, proposals)"),
)


def comparison(base: Month, other: Month, name: str) -> list[str]:
    same = {k: base.decided()[k] == other.decided()[k] for k in base.decided()}
    rows = [f"| What was compared | Count | Local = {name} |", "|---|---|---|"]
    for key, label in COMPARED:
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


# Lyzr's published price for a simple agent run (docs.lyzr.ai/enterprise/get-started/pricing,
# read 11 Dec 2026). Their credits page describes per-token billing instead, so an amount worked
# out from this is ASSUMED.
USD_PER_RUN = Decimal("0.06")


def test_call(key: str, agent_id: str) -> None:
    """One call before the month, so a refused credential shows Lyzr's own words."""
    response = httpx.post(
        lyzr.BASE_URL + lyzr.CHAT_PATH,
        headers={"x-api-key": key},
        json={
            "user_id": "ledgerguard",
            "agent_id": agent_id,
            "session_id": f"{agent_id}-{uuid.uuid4().hex}",
            "message": 'Answer with this JSON only: {"text": "ok"}',
        },
        timeout=60,
    )
    print(f"test call: HTTP {response.status_code}: {response.text[:600]}")
    if response.status_code != 200 or not response.json().get("response"):
        raise SystemExit("The test call failed, so the month was not run. Nothing was written.")


def live_section(local: Month, fixtures: Month) -> tuple[list[str], bool]:
    key = os.environ.get("LYZR_API_KEY")
    if not key:
        raise SystemExit("LYZR_API_KEY is not set (see .env.example)")
    with httpx.Client(base_url=lyzr.BASE_URL, headers={"x-api-key": key}, timeout=60) as client:
        agents = lyzr_sync.plan(client, os.environ)
    if any(a.action != "same" for a in agents):
        raise SystemExit("Lyzr's agents do not match the registry. Run `just lyzr-sync` first.")
    ids = {a.agent_id: a.lyzr_id for a in agents}
    test_call(key, ids["chaser"])
    sent: list[int] = []
    statuses: Counter = Counter()
    fields: set[str] = set()
    tokens: Counter = Counter()

    def answered(response: httpx.Response) -> None:
        statuses[response.status_code] += 1
        response.read()
        if response.status_code == 200:
            body = response.json()
            fields.update(body)
            tokens.update({k: v for k, v in body.items() if k.endswith("_tokens")})

    hooks = {"request": [lambda r: sent.append(1)], "response": [answered]}
    model = os.environ.get("LYZR_MODEL") or lyzr.MODEL
    runtime = LyzrRuntime(
        key,
        ids,
        elsewhere=local_runtime(),
        model=model,
        client=httpx.Client(timeout=lyzr.TIMEOUT_S, event_hooks=hooks),
    )
    month = run_month(runtime)
    found = every_difference(local, month)
    used, asked = accepted(month), accepted(local)
    ok = not found and used > 0
    calls = len(sent) + 1  # the month's calls and the test call
    answers = ", ".join(f"HTTP {s}: {n}" for s, n in sorted(statuses.items())) or "none"

    def same(m: Month, name: str) -> str:
        return "identical" if local.decided()[name] == m.decided()[name] else "**DIFFERENT**"

    lines = [
        "## Results from the live run (real calls to Lyzr, synthetic data)",
        "",
        f"Run on {date.today().isoformat()} at commit {commit()}. Model `{model}` through Lyzr's "
        f"managed credential. Verdict: **{'passed' if ok else 'FAILED'}**.",
        "",
        "### Fixtures and live, side by side (each against Local)",
        "| Compared with Local | Fixtures (no calls) | Live (real Lyzr) |",
        "|---|---|---|",
        *(
            f"| {label} | {same(fixtures, name)} | {same(month, name)} |"
            for name, label in COMPARED
        ),
        f"| Steps worded by the runtime, of {asked} that ask for wording | {accepted(fixtures)} "
        f"| {used} |",
        f"| Outputs worded differently from Local | {reworded(local, fixtures)} "
        f"| {reworded(local, month)} |",
        f"| Answers our checks rejected | {fixtures.rejected} | {month.rejected} |",
        "",
        "Local words its steps with our own standard text in both columns.",
        "",
        "### Calls and credits",
        f"- Calls to Lyzr: **{calls}** ({len(sent)} for the month, 1 test call before it). "
        f"Answers to the month's calls: {answers}.",
        "- Credits actually used: **not measured here.** Lyzr documents no API for reading "
        "credit use, and its answers carried only these fields: "
        f"{', '.join(sorted(fields)) or 'none'}. The figure is in Lyzr Studio.",
        f"- Tokens Lyzr counted in the month's answers: {tokens['total_tokens']}.",
        f"- At the published ${USD_PER_RUN} a run, {calls} calls would be about "
        f"${calls * USD_PER_RUN} (ASSUMED, not a bill).",
        "",
        "### Differences in decisions, approvals or audit events",
        *([f"- {d}" for d in found] or ["- None."]),
        "",
        "### Lyzr answers our checks rejected",
        *(
            [
                f"- `{decision}`: failed check `{check}`: {'; '.join(map(str, problems))}"
                for decision, check, problems in month.rejections
            ]
            or ["- None."]
        ),
    ]
    missed = [d for d, (_, f) in month.models.items() if f and not local.models.get(d, (0, 1))[1]]
    if missed:
        lines += [
            "",
            f"Steps that fell back to our fixed wording on live Lyzr: {len(missed)} "
            f"({', '.join(f'`{d}`' for d in sorted(missed))}).",
        ]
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
    live, live_ok = live_section(local, lz) if args.live else (kept_live_section(), True)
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
        "- For the spending limit, each Lyzr call counts as the larger of the tokens Lyzr",
        "  reports and an estimate from the size of the text, rounded up (ASSUMED). Lyzr's",
        "  documentation does not mention the reported counts.",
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
