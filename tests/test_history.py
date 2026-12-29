import sqlite3
from contextlib import closing
from datetime import datetime, timezone

import pytest

from neqstron import history, runner
from neqstron.core.models import CheckResult, Status


def _results():
    return [
        CheckResult(name="Memory", status=Status.OK, summary="40% in use", data={"percent": 40.0}),
        CheckResult(
            name="CPU load",
            status=Status.WARNING,
            summary="90%",
            data={"percent": 90.0},
            suggestion="Check the top processes",
        ),
        CheckResult(
            name="Disk space",
            status=Status.OK,
            summary="ok",
            data={"disks": [{"device": "C:\\", "used_percent": 42.1}, {"device": "D:\\", "used_percent": 16.2}]},
        ),
        CheckResult(name="System information", status=Status.INFO, summary="Windows 11"),
    ]


@pytest.fixture
def conn(tmp_path):
    with closing(history.connect(tmp_path / "h.db")) as c:
        yield c


def _at(minute):
    return datetime(2026, 12, 29, 10, minute, tzinfo=timezone.utc)


def test_metrics_are_extracted():
    metrics = history.extract_metrics(_results())
    assert metrics["memory.used_percent"] == 40.0
    assert metrics["cpu.percent"] == 90.0
    assert metrics["disk.C:.used_percent"] == 42.1
    assert metrics["disk.D:.used_percent"] == 16.2


def test_real_health_checks_produce_metrics():
    # guards against a check being renamed and silently dropping out of the history
    metrics = history.extract_metrics(runner.collect("health"))
    assert "memory.used_percent" in metrics
    assert "cpu.percent" in metrics
    assert any(key.startswith("disk.") for key in metrics)


def test_save_and_load_roundtrip(conn):
    run_id = history.save_run(conn, _results(), _at(0))
    run = history.get_run(conn, run_id)
    assert run["overall"] == "warning"
    assert run["started_at"] == "2026-12-29T10:00:00+00:00"
    assert [r["name"] for r in run["results"]] == ["Memory", "CPU load", "Disk space", "System information"]
    assert run["results"][1]["suggestion"] == "Check the top processes"
    assert run["results"][2]["data"]["disks"][0]["device"] == "C:\\"


def test_missing_run_returns_none(conn):
    assert history.get_run(conn, 999) is None


def test_metric_series_is_oldest_first(conn):
    for minute, percent in enumerate((10.0, 20.0, 30.0)):
        result = [CheckResult(name="Memory", status=Status.OK, summary="x", data={"percent": percent})]
        history.save_run(conn, result, _at(minute))
    series = history.metric_series(conn, "memory.used_percent")
    assert [p["value"] for p in series] == [10.0, 20.0, 30.0]
    assert history.metric_keys(conn) == ["memory.used_percent"]


def test_list_runs_is_newest_first(conn):
    ids = [history.save_run(conn, _results(), _at(m)) for m in range(3)]
    assert [r["id"] for r in history.list_runs(conn, 10)] == ids[::-1]


def test_prune_keeps_newest_runs_and_cascades(conn):
    for minute in range(5):
        history.save_run(conn, _results(), _at(minute))
    assert history.prune(conn, keep=2) == 3
    assert len(history.list_runs(conn, 10)) == 2
    assert conn.execute("SELECT COUNT(*) FROM check_results").fetchone()[0] == 2 * len(_results())
    assert conn.execute("SELECT COUNT(*) FROM metrics").fetchone()[0] == 2 * len(history.extract_metrics(_results()))


def test_database_from_a_newer_version_is_refused(tmp_path):
    path = tmp_path / "future.db"
    raw = sqlite3.connect(path)
    raw.execute("PRAGMA user_version = 99")
    raw.commit()
    raw.close()
    with pytest.raises(history.HistoryError):
        history.connect(path)