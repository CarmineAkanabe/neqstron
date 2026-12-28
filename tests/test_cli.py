from neqstron.cli import _print_result, main
from neqstron.core.models import CheckResult, Status


def test_print_result_handles_disk_space_data(capsys):
    # regression: Disk space data contains a "disks" key but is not system info
    result = CheckResult(
        name="Disk space", status=Status.OK, summary="all healthy", data={"disks": [{"device": "C:\\"}]}
    )
    _print_result(result)
    assert "Disk space" in capsys.readouterr().out


def test_only_health_runs(capsys):
    exit_code = main(["--only", "health"])  # takes ~2s: real CPU/process sampling
    assert exit_code in (0, 1)
    assert "Disk space" in capsys.readouterr().out