from __future__ import annotations

from collections import Counter

from neqstron import platforms
from neqstron.core.models import CheckResult, Status

WINDOW_HOURS = 24
EVENT_LIMIT = 200  # per log
ERROR_WARN_COUNT = 20
TOP_N = 5

# Harmless on almost every Windows machine; counting them would cause false alarms.
KNOWN_NOISE = {("Microsoft-Windows-DistributedCOM", 10016)}

# (provider, event id) -> (plain-language meaning, is it serious?)
KNOWN_EVENTS = {
    ("Microsoft-Windows-Kernel-Power", 41): ("Unexpected shutdown or power loss", False),
    ("EventLog", 6008): ("The previous shutdown was unexpected", False),
    ("disk", 7): ("Bad block on a disk; the drive may be failing", True),
    ("disk", 11): ("Disk controller error; check cables and drive health", True),
    ("Ntfs", 55): ("File system corruption detected; consider running chkdsk", True),
    ("Service Control Manager", 7000): ("A service failed to start", False),
    ("Service Control Manager", 7001): ("A service failed because one it depends on failed", False),
    ("Service Control Manager", 7023): ("A service terminated with an error", False),
    ("Service Control Manager", 7031): ("A service crashed unexpectedly", False),
    ("Service Control Manager", 7034): ("A service crashed unexpectedly", False),
    ("Application Error", 1000): ("An application crashed", False),
    ("Application Hang", 1002): ("An application stopped responding", False),
}


def _is_serious(item: dict) -> bool:
    return KNOWN_EVENTS.get((item["provider"], item["event_id"]), ("", False))[1]


def judge_events(events: list[dict]) -> Status:
    """Expects events with noise already removed."""
    if any(_is_serious(e) for e in events):
        return Status.CRITICAL
    if any(e["level"] == 1 for e in events) or len(events) >= ERROR_WARN_COUNT:
        return Status.WARNING
    return Status.OK


def summarise(events: list[dict]) -> list[dict]:
    groups: dict[tuple, dict] = {}
    for e in events:
        key = (e["provider"], e["event_id"], e["log"])
        group = groups.setdefault(
            key, {"provider": e["provider"], "event_id": e["event_id"], "log": e["log"], "count": 0, "last_seen": ""}
        )
        group["count"] += 1
        group["last_seen"] = max(group["last_seen"], e["time"])
    rows = sorted(groups.values(), key=lambda g: (not _is_serious(g), -g["count"], g["provider"]))
    for row in rows:
        known = KNOWN_EVENTS.get((row["provider"], row["event_id"]))
        row["hint"] = known[0] if known else None
    return rows


def check_events() -> CheckResult:
    name = "Event log (errors)"
    if not platforms.IS_WINDOWS:
        return CheckResult(name=name, status=Status.INFO, summary="Event log inspection is only available on Windows")

    events = platforms.recent_events(WINDOW_HOURS, EVENT_LIMIT)
    if events is None:
        return CheckResult(
            name=name,
            status=Status.ERROR,
            summary="Could not read the Windows event log",
            suggestion="Open Event Viewer (eventvwr.msc) and check the System and Application logs manually.",
        )

    relevant = [e for e in events if (e["provider"], e["event_id"]) not in KNOWN_NOISE]
    per_log = Counter(e["log"] for e in events)
    capped = any(count >= EVENT_LIMIT for count in per_log.values())
    status = judge_events(relevant)
    rows = summarise(relevant)
    data = {
        "window_hours": WINDOW_HOURS,
        "total": len(relevant),
        "capped": capped,
        "ignored_noise": len(events) - len(relevant),
        "top_events": rows[:TOP_N],
    }

    if not relevant:
        return CheckResult(
            name=name, status=status, summary=f"No errors or critical events in the last {WINDOW_HOURS}h", data=data
        )

    top = rows[0]
    summary = (
        f"{len(relevant)}{'+' if capped else ''} errors in the last {WINDOW_HOURS}h; "
        f"top item: {top['provider']} (ID {top['event_id']}) x{top['count']}"
    )
    suggestion = None
    if status is Status.CRITICAL:
        suggestion = (
            "Back up important data now, then check the drive's health (chkdsk and the manufacturer's tool). "
            "Repeated disk or file-system errors often come before a drive failure."
        )
    elif status is Status.WARNING:
        suggestion = (
            "Open Event Viewer (eventvwr.msc), go to Windows Logs, System/Application, and look at the events "
            "listed. Repeated service or application crashes usually point to a faulty driver, update or program."
        )
    return CheckResult(name=name, status=status, summary=summary, data=data, suggestion=suggestion)