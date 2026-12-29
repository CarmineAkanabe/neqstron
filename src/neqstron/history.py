from __future__ import annotations

import json
import os
import platform
import sqlite3
import sys
from collections.abc import Iterable
from datetime import datetime, timezone
from pathlib import Path

from neqstron.core.models import CheckResult, overall_status

SCHEMA_VERSION = 1
MAX_RUNS = 1000

# Schema and version bump in one transaction, so a crash can't leave a half-built database.
_SCHEMA_V1 = """
BEGIN;
CREATE TABLE runs (
    id          INTEGER PRIMARY KEY,
    started_at  TEXT NOT NULL,
    machine     TEXT NOT NULL,
    overall     TEXT NOT NULL
);
CREATE TABLE check_results (
    id          INTEGER PRIMARY KEY,
    run_id      INTEGER NOT NULL REFERENCES runs(id) ON DELETE CASCADE,
    name        TEXT NOT NULL,
    status      TEXT NOT NULL,
    summary     TEXT NOT NULL,
    suggestion  TEXT,
    data        TEXT NOT NULL
);
CREATE TABLE metrics (
    id          INTEGER PRIMARY KEY,
    run_id      INTEGER NOT NULL REFERENCES runs(id) ON DELETE CASCADE,
    key         TEXT NOT NULL,
    value       REAL NOT NULL
);
CREATE INDEX idx_results_run ON check_results(run_id);
CREATE INDEX idx_metrics_run ON metrics(run_id);
CREATE INDEX idx_metrics_key ON metrics(key, run_id);
PRAGMA user_version = 1;
COMMIT;
"""


class HistoryError(Exception):
    pass


def default_db_path() -> Path:
    override = os.environ.get("NEQSTRON_DB")
    if override:
        return Path(override)
    if sys.platform == "win32":
        base = Path(os.environ.get("LOCALAPPDATA") or Path.home() / "AppData" / "Local")
    else:
        base = Path(os.environ.get("XDG_DATA_HOME") or Path.home() / ".local" / "share")
    return base / "Neqstron" / "history.db"


def connect(path: Path | str | None = None) -> sqlite3.Connection:
    db_path = Path(path) if path else default_db_path()
    db_path.parent.mkdir(parents=True, exist_ok=True)
    conn = sqlite3.connect(db_path)
    try:
        conn.row_factory = sqlite3.Row
        conn.execute("PRAGMA foreign_keys = ON")  # needed for ON DELETE CASCADE
        version = conn.execute("PRAGMA user_version").fetchone()[0]
        if version > SCHEMA_VERSION:
            raise HistoryError(
                f"{db_path} was created by a newer version of Neqstron (schema {version}); "
                "update Neqstron to read it."
            )
        if version < 1:
            conn.executescript(_SCHEMA_V1)
    except Exception:
        conn.close()
        raise
    return conn


def _device_label(device: str) -> str:
    return device.rstrip("\\/") or device  # "C:\" -> "C:"


def extract_metrics(results: Iterable[CheckResult]) -> dict[str, float]:
    """Pull the numbers worth charting out of check results."""
    metrics: dict[str, float] = {}
    for r in results:
        d = r.data
        if r.name == "Memory" and "percent" in d:
            metrics["memory.used_percent"] = float(d["percent"])
        elif r.name == "CPU load" and "percent" in d:
            metrics["cpu.percent"] = float(d["percent"])
        elif r.name == "Uptime" and "days" in d:
            metrics["uptime.days"] = float(d["days"])
        elif r.name == "Disk space":
            for disk in d.get("disks", []):
                metrics[f"disk.{_device_label(disk['device'])}.used_percent"] = float(disk["used_percent"])
        elif r.name == "DNS resolution":
            times = [x["ms"] for x in d.get("lookups", []) if x.get("ms") is not None]
            if times:
                metrics["dns.slowest_ms"] = float(max(times))
        elif r.name == "Event log (errors)" and "total" in d:
            metrics["events.errors_24h"] = float(d["total"])
        elif r.name == "Internet connectivity (by IP)" and d.get("attempts"):
            metrics["internet.targets_reachable"] = float(sum(a["reachable"] for a in d["attempts"]))
    return metrics


def save_run(
    conn: sqlite3.Connection, results: list[CheckResult], started_at: datetime | None = None
) -> int:
    started = (started_at or datetime.now(timezone.utc)).astimezone(timezone.utc)
    with conn:  # one transaction: all rows or none
        cur = conn.execute(
            "INSERT INTO runs (started_at, machine, overall) VALUES (?, ?, ?)",
            (started.isoformat(timespec="seconds"), platform.node() or "unknown", overall_status(results).value),
        )
        run_id = cur.lastrowid
        conn.executemany(
            "INSERT INTO check_results (run_id, name, status, summary, suggestion, data) VALUES (?, ?, ?, ?, ?, ?)",
            [
                (run_id, r.name, r.status.value, r.summary, r.suggestion, json.dumps(r.data, default=str))
                for r in results
            ],
        )
        conn.executemany(
            "INSERT INTO metrics (run_id, key, value) VALUES (?, ?, ?)",
            [(run_id, key, value) for key, value in extract_metrics(results).items()],
        )
    prune(conn, MAX_RUNS)
    return run_id


def prune(conn: sqlite3.Connection, keep: int = MAX_RUNS) -> int:
    """Delete everything except the newest `keep` runs. Returns how many runs were removed."""
    with conn:
        cur = conn.execute(
            "DELETE FROM runs WHERE id NOT IN (SELECT id FROM runs ORDER BY id DESC LIMIT ?)", (keep,)
        )
    return cur.rowcount


def list_runs(conn: sqlite3.Connection, limit: int = 20) -> list[dict]:
    rows = conn.execute(
        "SELECT id, started_at, machine, overall FROM runs ORDER BY id DESC LIMIT ?", (limit,)
    ).fetchall()
    return [dict(r) for r in rows]


def get_run(conn: sqlite3.Connection, run_id: int) -> dict | None:
    run = conn.execute("SELECT id, started_at, machine, overall FROM runs WHERE id = ?", (run_id,)).fetchone()
    if run is None:
        return None
    checks = conn.execute(
        "SELECT name, status, summary, suggestion, data FROM check_results WHERE run_id = ? ORDER BY id",
        (run_id,),
    ).fetchall()
    results = [{**dict(c), "data": json.loads(c["data"])} for c in checks]
    return {**dict(run), "results": results}


def metric_keys(conn: sqlite3.Connection) -> list[str]:
    return [r["key"] for r in conn.execute("SELECT DISTINCT key FROM metrics ORDER BY key")]


def metric_series(conn: sqlite3.Connection, key: str, limit: int = 200) -> list[dict]:
    """The newest `limit` values of one metric, oldest first, ready to chart."""
    rows = conn.execute(
        "SELECT r.started_at AS t, m.value AS value FROM metrics m "
        "JOIN runs r ON r.id = m.run_id WHERE m.key = ? ORDER BY r.id DESC LIMIT ?",
        (key, limit),
    ).fetchall()
    return [dict(r) for r in reversed(rows)]