from __future__ import annotations

import platform
from datetime import datetime

import psutil

from neqstron.core.models import CheckResult, Status

BYTES_PER_GB = 1024**3


def _gb(n_bytes: int) -> float:
    return round(n_bytes / BYTES_PER_GB, 2)


def _collect_disks() -> list[dict]:
    disks = []
    for part in psutil.disk_partitions(all=False):
        try:
            usage = psutil.disk_usage(part.mountpoint)
        except (PermissionError, OSError):
            # e.g. an empty DVD drive on Windows: skip it, don't crash
            continue
        disks.append(
            {
                "device": part.device,
                "mountpoint": part.mountpoint,
                "filesystem": part.fstype,
                "total_gb": _gb(usage.total),
                "free_gb": _gb(usage.free),
                "used_percent": usage.percent,
            }
        )
    return disks


def collect() -> CheckResult:
    memory = psutil.virtual_memory()
    boot = datetime.fromtimestamp(psutil.boot_time())
    uptime_seconds = int((datetime.now() - boot).total_seconds())

    data = {
        "hostname": platform.node(),
        "os": platform.system(),
        "os_release": platform.release(),
        "os_version": platform.version(),
        "architecture": platform.machine(),
        "processor": platform.processor(),
        "cpu_physical_cores": psutil.cpu_count(logical=False),
        "cpu_logical_cores": psutil.cpu_count(logical=True),
        "ram_total_gb": _gb(memory.total),
        "ram_used_percent": memory.percent,
        "boot_time": boot.isoformat(timespec="seconds"),
        "uptime_seconds": uptime_seconds,
        "disks": _collect_disks(),
    }

    summary = (
        f"{data['os']} {data['os_release']}, "
        f"{data['cpu_logical_cores']} logical cores, "
        f"{data['ram_total_gb']} GB RAM"
    )
    return CheckResult(name="System information", status=Status.INFO, summary=summary, data=data)