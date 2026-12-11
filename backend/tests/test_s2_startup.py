"""The container migrates the database before it serves (app/scripts/migrate.py)."""

from pathlib import Path

from sqlalchemy import create_engine, text

from alembic import command
from app.passports.sample import read_manifest
from app.rules.packs import REPO_ROOT
from app.scripts import migrate
from tests.test_s2_migration import _at_0001, _config


def _revision(url: str) -> str:
    with create_engine(url).connect() as c:
        return c.execute(text("SELECT version_num FROM alembic_version")).scalar_one()


def _head() -> str:
    return migrate.ScriptDirectory.from_config(migrate.alembic_config()).get_current_head()


def test_s2_startup_migrates_an_old_database_and_says_what_ran(tmp_path, monkeypatch, capsys):
    url = f"sqlite:///{tmp_path / 'old.db'}"
    _at_0001(url, monkeypatch)
    assert migrate.main() == 0
    assert _revision(url) == _head()
    log = capsys.readouterr().out
    assert "running 0002" in log and "running 0004" in log and "running 0001" not in log
    assert f"done, 0001 -> {_head()}" in log

    assert migrate.main() == 0  # every later start
    assert "nothing to run" in capsys.readouterr().out


def test_s2_startup_prefers_the_migration_url(tmp_path, monkeypatch):
    direct = f"sqlite:///{tmp_path / 'direct.db'}"
    monkeypatch.setenv("DATABASE_URL", f"sqlite:///{tmp_path / 'app.db'}")
    monkeypatch.setenv("MIGRATION_DATABASE_URL", direct)
    assert migrate.main() == 0
    assert _revision(direct) == _head()
    assert not (tmp_path / "app.db").exists()


def test_s2_startup_without_a_database_still_starts(monkeypatch, capsys):
    monkeypatch.delenv("DATABASE_URL", raising=False)
    monkeypatch.delenv("MIGRATION_DATABASE_URL", raising=False)
    assert migrate.main() == 0
    assert "skipped" in capsys.readouterr().out


def test_s2_startup_rolled_back_code_leaves_a_newer_database_alone(tmp_path, monkeypatch, capsys):
    url = f"sqlite:///{tmp_path / 'new.db'}"
    monkeypatch.setenv("DATABASE_URL", url)
    command.upgrade(_config(url), "head")
    with create_engine(url).begin() as c:
        c.execute(text("UPDATE alembic_version SET version_num = '9999'"))
    assert migrate.main() == 0
    assert "newer than this code" in capsys.readouterr().out
    assert _revision(url) == "9999"


def test_s2_startup_failure_stops_the_start_and_hides_the_password(monkeypatch, capsys):
    monkeypatch.setenv(
        "DATABASE_URL", "postgresql+psycopg://u:hunter2@127.0.0.1:1/none?connect_timeout=1"
    )
    monkeypatch.delenv("MIGRATION_DATABASE_URL", raising=False)
    assert migrate.main() == 1
    log = capsys.readouterr().out
    assert "FAILED, nothing was changed" in log and "hunter2" not in log


def test_s2_startup_the_image_migrates_before_it_serves():
    docker = (REPO_ROOT / "Dockerfile").read_text("utf-8")
    command_line = docker[docker.index("CMD") :]
    assert command_line.index("app.scripts.migrate &&") < command_line.index("uvicorn")
    assert "COPY backend/alembic ./alembic" in docker
    ignored = (REPO_ROOT / ".dockerignore").read_text("utf-8")
    assert "!backend/alembic\n" in ignored and "!backend/alembic.ini\n" in ignored


def test_s2_the_image_gets_every_file_the_sample_needs():
    """The loader reads the sample folder, plus the bills it reuses from another set."""
    root = Path(__file__).resolve().parents[2]
    dockerfile = (root / "Dockerfile").read_text("utf-8")
    allowed = (root / ".dockerignore").read_text("utf-8")
    manifest = read_manifest()
    assert "data/synthetic/sms-2026-11 " in dockerfile
    for entry in manifest["bills"]:
        if "from" not in entry:
            continue
        for name in ("manifest.json", f"{entry['id']}.html"):
            path = f"data/synthetic/{entry['from']}/{name}"
            assert path in dockerfile and f"!{path}" in allowed, path
