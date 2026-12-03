"""CLI failure behavior and the offline fixture path."""

import json
import subprocess
import sys
from pathlib import Path

import pandas as pd

from scanner.prices import FILE_NAMES

ROOT = Path(__file__).resolve().parents[1]


def _run(*args: str) -> subprocess.CompletedProcess[str]:
    return subprocess.run(
        [sys.executable, "-m", "scanner", *args],
        cwd=ROOT,
        text=True,
        capture_output=True,
        check=False,
    )


def test_cli_requires_a_source_and_rejects_bad_prices(tmp_path: Path):
    missing = _run("--out", str(tmp_path / "out"))
    assert missing.returncode == 2
    assert "prices-dir" in missing.stderr

    empty = tmp_path / "prices"
    empty.mkdir()
    failed = _run("--prices-dir", str(empty), "--out", str(tmp_path / "out"))
    assert failed.returncode == 2
    assert "missing price file" in failed.stderr

    broken = tmp_path / "broken"
    broken.mkdir()
    for name in FILE_NAMES.values():
        (broken / name).write_text("date,close\n2016-01-04,0\n2016-01-05,1\n", encoding="utf-8")
    zero = _run("--prices-dir", str(broken), "--out", str(tmp_path / "out"))
    assert zero.returncode == 2
    assert "non-positive" in zero.stderr


def test_cli_fixture_run_writes_schema_valid_json(tmp_path: Path):
    completed = _run(
        "--prices-dir",
        str(ROOT / "tests" / "fixtures" / "prices"),
        "--as-of",
        "2016-03-15T22:00:00Z",
        "--out",
        str(tmp_path / "out"),
    )
    assert completed.returncode == 0, completed.stderr
    report = json.loads((tmp_path / "out" / "rhythm_report.json").read_text(encoding="utf-8"))
    upcoming = json.loads((tmp_path / "out" / "upcoming_14d.json").read_text(encoding="utf-8"))
    assert report["generated_at"] == "2016-03-15T22:00:00Z"
    assert upcoming["horizon_start"] == "2016-03-16"
    assert upcoming["as_of_session"] == "2016-03-15"
    check = _run("--check", "--out", str(tmp_path / "out"))
    assert check.returncode == 0, check.stderr


def test_push_requests_adjusted_closes_without_using_the_real_client(monkeypatch, tmp_path: Path):
    calls = []

    class FakeYFinance:
        @staticmethod
        def download(**kwargs):
            calls.append(kwargs)
            index = pd.bdate_range("2015-12-01", periods=30)
            return pd.DataFrame({"Close": [100.0 + offset for offset in range(len(index))]}, index=index)

    monkeypatch.setitem(sys.modules, "yfinance", FakeYFinance)
    from scanner.cli import main

    code = main(
        [
            "--push",
            "--as-of",
            "2016-01-15T22:00:00Z",
            "--out",
            str(tmp_path / "live-stub"),
        ]
    )
    assert code == 0
    assert len(calls) == 6
    assert {call["tickers"] for call in calls} == set(FILE_NAMES)
    assert all(call["auto_adjust"] is True for call in calls)
    assert all(call["actions"] is False for call in calls)
    report = json.loads((tmp_path / "live-stub" / "rhythm_report.json").read_text(encoding="utf-8"))
    assert report["price_basis"].startswith("split- and dividend-adjusted")


def test_ci_workflow_does_not_call_the_live_scanner():
    ci = (ROOT / ".github" / "workflows" / "ci.yml").read_text(encoding="utf-8")
    scanner = (ROOT / ".github" / "workflows" / "scanner.yml").read_text(encoding="utf-8")
    assert "--push" not in ci
    assert "yfinance" not in ci
    assert "pytest" in ci
    assert "npm run lint" in ci and "npm test" in ci and "npm run build" in ci
    assert "cron: \"0 22 * * 1-5\"" in scanner
    assert "workflow_dispatch" in scanner
    assert "--push" in scanner
