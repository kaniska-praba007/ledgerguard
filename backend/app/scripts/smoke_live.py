"""Run the demo story against a deployed API and say what works. SAMPLE DATA ONLY.

Usage: python -m app.scripts.smoke_live https://<host>

It first resets the demo (a fresh copy of the sample business) and works on that copy, so it
changes the demo: a Telegram chat linked to an earlier copy has to be linked again. It never
names any other business, and the API refuses the demo header for a business that is not a sample.

TELEGRAM_WEBHOOK_SECRET (from .env) is needed for the Telegram step; without it that step is
SKIPPED. A skipped step is not a passed one.
"""

import os
import sys
import time
from collections.abc import Mapping

import httpx

SAMPLE = "sri-murugan"
OWNER = {"X-Person-Id": "ramesh"}
TIMEOUT_SECONDS = 150  # a spun-down free service takes about a minute to wake
SECRET_HEADER = "X-Telegram-Bot-Api-Secret-Token"
NO_SUCH_CHAT = 1  # a made-up chat, linked to nobody: nothing reaches a person


class Failed(Exception):
    pass


class Skipped(Exception):
    pass


def check(ok: object, why: str) -> None:
    if not ok:
        raise Failed(why)


class Smoke:
    def __init__(self, http: httpx.Client, env: Mapping[str, str]) -> None:
        self.http, self.env = http, env
        self.business = self.rule_line = self.decision_id = ""
        self.deep: dict = {}

    def call(self, method: str, url: str, **kwargs) -> dict:
        response = self.http.request(method, url, **kwargs)
        check(
            response.status_code == 200,
            f"{method} {url}: HTTP {response.status_code} {response.text[:200]}",
        )
        return response.json()

    def snapshot(self, day: str) -> dict:
        url = f"/api/businesses/{self.business}/snapshot"
        return self.call("GET", url, params={"as_of": day}, headers=OWNER)

    def act(self, day: str, action: dict) -> dict:
        url = f"/api/businesses/{self.business}/actions"
        return self.call("POST", url, params={"as_of": day}, json=action, headers=OWNER)["snapshot"]

    # ---------- the steps, in story order ----------

    def health(self) -> str:
        self.deep = self.call("GET", "/health/deep")
        check(self.deep["demoMode"], "DEMO_MODE is off on the server")
        check(not self.deep["killSwitch"], "the kill switch is on")
        return (
            f"schema {self.deep['migrations']['database']}, runtime {self.deep['runtime']}, "
            f"model reachable: {self.deep['model']['reachable']}"
        )

    def reset(self) -> str:
        url = f"/api/businesses/{SAMPLE}/demo/reset"
        self.business = self.call("POST", url, headers=OWNER)["businessId"]
        shown = self.snapshot("2026-12-08")["business"]
        check(shown["sample"], "the fresh copy is not marked as a sample; stopping")
        return self.business

    def the_ninth(self) -> str:
        pending = [
            p
            for p in self.snapshot("2026-12-09")["proposals"]
            if p.get("caseId") == "case-0457" and p["status"] == "pending"
        ]
        check(pending, "no message waiting for approval on case-0457")
        self.proposal, self.decision_id = pending[0]["id"], pending[0]["decisionId"]
        return "the supplier message waits for the owner"

    def approval(self) -> str:
        after = self.act("2026-12-09", {"type": "proposal_approved", "proposalId": self.proposal})
        done = next(p for p in after["proposals"] if p["id"] == self.proposal)
        check(done["status"] == "approved", f"the proposal is {done['status']}")
        return f"approved by {done['decided']['by']}"

    def the_fourteenth(self) -> str:
        self.on_14th = self.snapshot("2026-12-14")
        return f"{len(self.on_14th['cases'])} cases"

    def learning(self) -> str:
        asked = next(
            (
                p
                for p in self.on_14th["proposals"]
                if p["kind"] == "confirm_match" and p["question"]["billId"] == "sms-008"
            ),
            None,
        )
        check(asked, "nobody is asked whether T-212 is S-212")
        after = self.act(
            "2026-12-14",
            {
                "type": "capture_corrected",
                "billId": "sms-008",
                "field": asked["question"]["field"],
                "value": "same",
            },
        )
        offered = [p for p in after["proposals"] if p["kind"] == "remember_rule"]
        check(offered, "no rule was offered after the answer")
        self.act("2026-12-14", {"type": "proposal_approved", "proposalId": offered[-1]["id"]})
        january = self.snapshot("2027-01-14")
        lines = [i for i in january["feed"] if i["kind"] == "rule_applied"]
        check(lines and "S-231" in lines[0]["summary"], "S-231 was not matched by the rule")
        self.rule_line = lines[0]["decisionId"]
        return "S-212 confirmed once, S-231 matched by itself"

    def why(self) -> str:
        view = self.call("GET", f"/api/decisions/{self.rule_line}", headers=OWNER)
        check(view["verifier"] == "passed", "the step's card did not pass the verifier")
        return f"rule {view['ruleRef']}"

    def audit(self) -> str:
        client_id = self.decision_id.split("-")[1]  # dc-<client>-<period>-...
        chain = f"period:{client_id}:2026-11"
        found = self.call("GET", "/api/audit/verify", params={"chain": chain})
        check(found["ok"], f"the audit chain is broken: {found.get('firstBreak')}")
        return f"{found['events']} events, every hash recomputes"

    def gstin(self) -> str:
        if self.deep["gstinLookup"] == "off":
            raise Skipped("GSTIN lookup is off on the server (GSTIN_PROVIDER)")
        shown = self.snapshot("2026-12-14")["business"]
        out = self.call(
            "POST",
            "/api/gstin/check",
            json={"businessId": self.business, "gstin": shown["gstin"], "subject": "own_business"},
            headers=OWNER,
        )
        check(out["source"] != "live", "sample data went to a LIVE provider")
        if out["source"] == "test" or out.get("reason") == "not_in_test_data":
            # the test service knows only its own examples, so "not in test data" is an answer
            return f"the test service answered ({out.get('reason') or out['outcome']})"
        raise Skipped(f"no test service answered: {out.get('reason')}")

    def telegram(self) -> str:
        secret = self.env.get("TELEGRAM_WEBHOOK_SECRET", "").strip()
        update = {
            "update_id": int(time.time()),
            "message": {"chat": {"id": NO_SUCH_CHAT, "type": "private"}, "text": "/help"},
        }
        url = "/api/channels/telegram/webhook"
        bare = self.http.post(url, json=update)
        if bare.status_code == 503:
            raise Skipped("Telegram is not set up on the server")
        check(bare.status_code == 401, f"an update with no secret got HTTP {bare.status_code}")
        if not secret:
            raise Skipped("TELEGRAM_WEBHOOK_SECRET is not set here (refusal without it: checked)")
        self.call("POST", url, json=update, headers={SECRET_HEADER: secret})
        return "accepted with the secret, refused without it"


STEPS = (
    ("deep health", Smoke.health),
    ("demo reset", Smoke.reset),
    ("a run on 9 Dec", Smoke.the_ninth),
    ("approval", Smoke.approval),
    ("14 Dec", Smoke.the_fourteenth),
    ("learning S-212 to S-231", Smoke.learning),
    ("Why?", Smoke.why),
    ("audit verify", Smoke.audit),
    ("GSTIN check, test mode", Smoke.gstin),
    ("Telegram webhook", Smoke.telegram),
)


def run(http: httpx.Client, env: Mapping[str, str]) -> int:
    """0 if nothing failed. Stops at the first failure: later steps build on earlier ones."""
    smoke, passed, skipped = Smoke(http, env), 0, 0
    for name, step in STEPS:
        try:
            print(f"PASS     {name}: {step(smoke)}", flush=True)
            passed += 1
        except Skipped as why:
            print(f"SKIPPED  {name}: {why}", flush=True)
            skipped += 1
        except Exception as exc:
            why = str(exc) if isinstance(exc, Failed) else f"{type(exc).__name__}: {exc}"
            print(f"FAIL     {name}: {why}", flush=True)
            return 1
    print(f"{passed} passed, {skipped} skipped, 0 failed")
    return 0


def main(argv: list[str] | None = None) -> int:
    args = sys.argv[1:] if argv is None else argv
    if len(args) != 1 or not args[0].startswith(("http://", "https://")):
        print("usage: python -m app.scripts.smoke_live https://<host>")
        return 2
    with httpx.Client(base_url=args[0].rstrip("/"), timeout=TIMEOUT_SECONDS) as http:
        return run(http, os.environ)


if __name__ == "__main__":
    raise SystemExit(main())
