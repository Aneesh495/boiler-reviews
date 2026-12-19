from __future__ import annotations

import json
import os
import subprocess
import sys
from pathlib import Path

import pytest

from boiler_reviews.db.legacy import inspect_legacy

ROOT = Path(__file__).resolve().parents[1]


def run_cli(cwd: Path, *args: str, **env: str) -> subprocess.CompletedProcess[str]:
    environment = {**os.environ, "PYTHONPATH": str(ROOT / "src"), "DATABASE_URL": f"sqlite:///{cwd / 'app.sqlite3'}"}
    environment.pop("LEGACY_DB_PATH", None)
    environment.update(env)
    return subprocess.run(
        [sys.executable, "-m", "boiler_reviews.cli", *args],
        cwd=cwd, env=environment, capture_output=True, text=True, timeout=120,
    )


def assert_one_line_failure(result: subprocess.CompletedProcess[str], text: str) -> None:
    assert result.returncode == 1, result.stderr
    assert "Traceback" not in result.stderr
    assert result.stderr.startswith("boiler-reviews ")
    assert text in result.stderr


def test_inspect_legacy_missing_file_is_not_created(tmp_path):
    missing = tmp_path / "missing.sqlite"
    with pytest.raises(FileNotFoundError, match="legacy database not found"):
        inspect_legacy(missing)
    assert not missing.exists()


def test_migrate_legacy_without_backup_reports_missing_file(tmp_path):
    result = run_cli(tmp_path, "migrate-legacy", "--dry-run")
    assert_one_line_failure(result, "legacy database not found")
    assert not (tmp_path / ".runtime" / "backups").exists()


def test_import_catalog_input_errors_have_no_traceback(tmp_path):
    malformed = tmp_path / "malformed.json"
    malformed.write_text("x", encoding="utf-8")
    binary = tmp_path / "binary.json"
    binary.write_bytes(b"\xff")
    assert_one_line_failure(run_cli(tmp_path, "import-catalog", str(tmp_path / "absent.json")), "No such file or directory")
    assert_one_line_failure(run_cli(tmp_path, "import-catalog", str(tmp_path)), "Is a directory")
    assert_one_line_failure(run_cli(tmp_path, "import-catalog", str(malformed)), "catalog JSON is malformed")
    assert_one_line_failure(run_cli(tmp_path, "import-catalog", str(binary)), "not valid UTF-8")


def test_acceptance_uses_synthetic_legacy_fixture_when_backup_is_absent(tmp_path, monkeypatch):
    # The later acceptance steps run the full suites; only the legacy dry run matters here.
    from boiler_reviews import cli

    monkeypatch.chdir(tmp_path)
    monkeypatch.delenv("LEGACY_DB_PATH", raising=False)
    monkeypatch.setenv("DATABASE_URL", f"sqlite:///{tmp_path / 'app.sqlite3'}")
    monkeypatch.setattr(cli, "command_census", lambda: None)
    monkeypatch.setattr(cli, "command_benchmark", lambda: None)
    stop = RuntimeError("stop after the legacy dry run")

    def stop_after_legacy() -> dict:
        raise stop

    monkeypatch.setattr(cli, "_planner_campaign", stop_after_legacy)
    with pytest.raises(RuntimeError, match="stop after the legacy dry run"):
        cli.command_acceptance()
    report = ROOT / "evidence" / "migration-report.json"
    assert json.loads(report.read_text(encoding="utf-8"))["source"] == str(ROOT / ".runtime" / "legacy-acceptance" / "legacy.sqlite")
    assert "LEGACY_DB_PATH" not in os.environ


def test_acceptance_respects_explicit_missing_legacy_path(tmp_path, monkeypatch):
    from boiler_reviews import cli

    monkeypatch.chdir(tmp_path)
    monkeypatch.setenv("LEGACY_DB_PATH", str(tmp_path / "chosen.sqlite"))
    monkeypatch.setattr(cli, "command_demo", lambda: None)
    with pytest.raises(FileNotFoundError, match="legacy database not found"):
        cli.command_acceptance()
    assert not (tmp_path / "chosen.sqlite").exists()
