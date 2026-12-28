import time

import pytest

from neqstron.core.models import Status, worst_status
from neqstron.diagnostics import health


@pytest.mark.parametrize(
    "percent, expected",
    [
        (10, Status.OK),
        (79.9, Status.OK),
        (80, Status.WARNING),
        (89.9, Status.WARNING),
        (90, Status.CRITICAL),
        (100, Status.CRITICAL),
    ],
)
def test_level_for_usage(percent, expected):
    assert health.level_for_usage(percent, 80, 90) is expected


def test_worst_status():
    assert worst_status([Status.OK, Status.CRITICAL, Status.WARNING]) is Status.CRITICAL
    assert worst_status([]) is Status.OK


def _disk(device, used_percent):
    return {
        "device": device,
        "mountpoint": device,
        "filesystem": "NTFS",
        "total_gb": 100.0,
        "free_gb": 100.0 - used_percent,
        "used_percent": used_percent,
    }


def test_nearly_full_disk_is_critical_and_named(monkeypatch):
    monkeypatch.setattr(health.system_info, "collect_disks", lambda: [_disk("C:\\", 95), _disk("D:\\", 20)])
    result = health.check_disks()
    assert result.status is Status.CRITICAL
    assert "C:" in result.summary and "D:" not in result.summary
    assert result.suggestion


def test_healthy_disks_are_ok(monkeypatch):
    monkeypatch.setattr(health.system_info, "collect_disks", lambda: [_disk("C:\\", 40)])
    result = health.check_disks()
    assert result.status is Status.OK
    assert result.suggestion is None


def test_memory_pressure_is_critical(monkeypatch):
    class FakeMemory:
        total = 8 * 1024**3
        available = 512 * 1024**2
        percent = 93.0

    monkeypatch.setattr(health.psutil, "virtual_memory", lambda: FakeMemory())
    assert health.check_memory().status is Status.CRITICAL


def test_long_uptime_is_a_warning(monkeypatch):
    monkeypatch.setattr(health.psutil, "boot_time", lambda: time.time() - 45 * 86400)
    assert health.check_uptime().status is Status.WARNING


def test_processes_are_sorted_and_limited(monkeypatch):
    rows = [{"pid": i, "name": f"p{i}", "cpu_percent": float(i), "memory_mb": 100 - i} for i in range(1, 11)]
    monkeypatch.setattr(health, "_snapshot_processes", lambda: rows)
    data = health.check_processes().data
    assert len(data["top_memory"]) == health.TOP_N
    assert data["top_memory"][0]["pid"] == 1
    assert data["top_cpu"][0]["pid"] == 10