from __future__ import annotations

import time
import os
import psutil

from neqstron.core.models import CheckResult, Status, worst_status
from neqstron.diagnostics import system_info

DISK_WARN_USED = 80
DISK_CRIT_USED = 90
MEMORY_WARN_USED = 80
MEMORY_CRIT_USED = 90
CPU_WARN = 85
CPU_CRIT = 95
UPTIME_WARN_DAYS = 30
SAMPLE_SECONDS = 1
TOP_N = 5


def level_for_usage(percent: float, warn: float, crit: float) -> Status:
    if percent >= crit:
        return Status.CRITICAL
    if percent >= warn:
        return Status.WARNING
    return Status.OK


def check_disks() -> CheckResult:
    name = "Disk space"
    disks = system_info.collect_disks()
    if not disks:
        return CheckResult(name=name, status=Status.ERROR, summary="No disks could be read")

    statuses = [level_for_usage(d["used_percent"], DISK_WARN_USED, DISK_CRIT_USED) for d in disks]
    overall = worst_status(statuses)
    data = {"disks": [{**d, "status": s.value} for d, s in zip(disks, statuses)]}

    if overall is Status.OK:
        fullest = max(disks, key=lambda d: d["used_percent"])
        summary = f"{len(disks)} disk(s) healthy; fullest is {fullest['device']} at {fullest['used_percent']}% used"
        return CheckResult(name=name, status=overall, summary=summary, data=data)

    flagged = [f"{d['device']} {d['used_percent']}% used" for d, s in zip(disks, statuses) if s is not Status.OK]
    return CheckResult(
        name=name,
        status=overall,
        summary="Low free space: " + ", ".join(flagged),
        data=data,
        suggestion="Free up space: empty the Recycle Bin, run Disk Cleanup (cleanmgr), uninstall "
        "unused programs, or move large files to another drive.",
    )


def check_memory() -> CheckResult:
    name = "Memory"
    mem = psutil.virtual_memory()
    status = level_for_usage(mem.percent, MEMORY_WARN_USED, MEMORY_CRIT_USED)
    total_gb = round(mem.total / 1024**3, 1)
    available_gb = round(mem.available / 1024**3, 1)
    data = {"percent": mem.percent, "total_gb": total_gb, "available_gb": available_gb}
    summary = f"{mem.percent}% of {total_gb} GB in use ({available_gb} GB available)"
    suggestion = None
    if status is not Status.OK:
        suggestion = (
            "Close unused applications and browser tabs; see the top memory consumers below. "
            "If this is constant, the machine may need more RAM."
        )
    return CheckResult(name=name, status=status, summary=summary, data=data, suggestion=suggestion)


def check_cpu() -> CheckResult:
    name = "CPU load"
    percent = psutil.cpu_percent(interval=SAMPLE_SECONDS)
    status = level_for_usage(percent, CPU_WARN, CPU_CRIT)
    summary = f"{percent}% average over {SAMPLE_SECONDS}s"
    suggestion = None
    if status is not Status.OK:
        suggestion = (
            "Check the top CPU consumers below. A single sample can be a spike, "
            "so run it again before concluding anything."
        )
    return CheckResult(
        name=name,
        status=status,
        summary=summary,
        data={"percent": percent, "sample_seconds": SAMPLE_SECONDS},
        suggestion=suggestion,
    )


def check_uptime() -> CheckResult:
    name = "Uptime"
    days = round((time.time() - psutil.boot_time()) / 86400, 1)
    data = {"days": days}
    if days > UPTIME_WARN_DAYS:
        return CheckResult(
            name=name,
            status=Status.WARNING,
            summary=f"Up for {days} days without a restart",
            data=data,
            suggestion="Restart to apply pending updates and clear memory leaks. With Windows Fast "
            "Startup enabled, 'Shut down' does not reset uptime; use 'Restart'.",
        )
    return CheckResult(name=name, status=Status.OK, summary=f"Up for {days} days", data=data)


def _snapshot_processes() -> list[dict]:
    cores = psutil.cpu_count(logical=True) or 1
    procs = []
    for proc in psutil.process_iter(["pid", "name"]):
        if proc.info["pid"] in (0, os.getpid()):  # idle process, and ourselves
            continue
        try:
            proc.cpu_percent(None)  # first call only starts the measurement
        except (psutil.NoSuchProcess, psutil.AccessDenied):
            continue
        procs.append(proc)

    time.sleep(SAMPLE_SECONDS)

    rows = []
    for proc in procs:
        try:
            rows.append(
                {
                    "pid": proc.pid,
                    "name": proc.info["name"] or "?",
                    "cpu_percent": round(proc.cpu_percent(None) / cores, 1),  # Task Manager style
                    "memory_mb": round(proc.memory_info().rss / 1024**2),
                }
            )
        except (psutil.NoSuchProcess, psutil.AccessDenied):
            continue  # protected or already exited
    return rows


def check_processes() -> CheckResult:
    name = "Top processes"
    rows = _snapshot_processes()
    if not rows:
        return CheckResult(name=name, status=Status.ERROR, summary="Could not read any processes")

    top_memory = sorted(rows, key=lambda r: r["memory_mb"], reverse=True)[:TOP_N]
    top_cpu = sorted(rows, key=lambda r: r["cpu_percent"], reverse=True)[:TOP_N]
    summary = (
        f"Most memory: {top_memory[0]['name']} ({top_memory[0]['memory_mb']} MB); "
        f"most CPU: {top_cpu[0]['name']} ({top_cpu[0]['cpu_percent']}%)"
    )
    return CheckResult(
        name=name,
        status=Status.INFO,
        summary=summary,
        data={"top_memory": top_memory, "top_cpu": top_cpu},
    )


def run_all() -> list[CheckResult]:
    return [check_disks(), check_memory(), check_cpu(), check_uptime(), check_processes()]