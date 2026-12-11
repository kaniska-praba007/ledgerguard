"""`just smoke-live`, run against the app in process, so the script cannot rot."""

# ruff: noqa: F811  (`api` is a fixture imported from the actions tests)

from app.scripts import smoke_live
from tests.test_s2_actions import api  # noqa: F401


def test_pr11_smoke_runs_the_demo_story(api, session, monkeypatch, capsys):
    monkeypatch.delenv("GSTIN_PROVIDER", raising=False)
    monkeypatch.delenv("AGENT_KILL_SWITCH", raising=False)
    monkeypatch.delenv("TELEGRAM_BOT_TOKEN", raising=False)
    # the test database is not migrated by alembic, which the real health check looks at
    healthy = {
        "demoMode": True,
        "killSwitch": False,
        "migrations": {"database": "test"},
        "runtime": "local",
        "model": {"reachable": None},
        "gstinLookup": "off",
    }

    def health(smoke):
        smoke.deep = healthy
        return "stubbed"

    monkeypatch.setattr(smoke_live, "STEPS", (("deep health", health), *smoke_live.STEPS[1:]))
    code = smoke_live.run(api, {})
    out = capsys.readouterr().out
    assert code == 0, out
    assert "8 passed, 2 skipped, 0 failed" in out


def test_pr11_smoke_stops_at_the_first_failure(capsys):
    class Down:
        def request(self, *args, **kwargs):
            raise ConnectionError("no server")

    assert smoke_live.run(Down(), {}) == 1
    assert capsys.readouterr().out.count("FAIL") == 1
