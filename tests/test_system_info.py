from neqstron.core.models import Status
from neqstron.diagnostics import system_info


def test_collect_returns_expected_shape():
    result = system_info.collect()
    assert result.name == "System information"
    assert result.status is Status.INFO
    for key in ("hostname", "os", "cpu_logical_cores", "ram_total_gb", "uptime_seconds", "disks"):
        assert key in result.data


def test_values_are_sane():
    data = system_info.collect().data
    assert data["cpu_logical_cores"] >= 1
    assert data["ram_total_gb"] > 0
    assert data["uptime_seconds"] >= 0
    assert 0 <= data["ram_used_percent"] <= 100