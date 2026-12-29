from neqstron.cli import _print_result, main
from neqstron.core.models import CheckResult, Status
import sys
from neqstron import cli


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

def test_guided_launch_only_for_bare_frozen_exe(monkeypatch):
    monkeypatch.setattr(sys, "frozen", True, raising=False)
    assert cli._is_guided_launch([]) is True
    assert cli._is_guided_launch(["--only", "system"]) is False


def test_normal_python_run_is_never_guided(monkeypatch):
    monkeypatch.delattr(sys, "frozen", raising=False)
    assert cli._is_guided_launch([]) is False


def test_guided_run_saves_a_report_and_waits(monkeypatch, tmp_path, capsys):
    monkeypatch.setattr(
        cli.runner, "collect", lambda: [CheckResult(name="Memory", status=Status.OK, summary="40% in use")]
    )
    monkeypatch.setattr(cli.Path, "home", lambda: tmp_path)
    monkeypatch.setattr(cli, "_open_file", lambda path: None)
    monkeypatch.setattr("builtins.input", lambda prompt="": "")

    assert cli._guided_run() == 0

    reports = list((tmp_path / "Neqstron reports").glob("neqstron-*.html"))
    assert len(reports) == 1
    assert "Report saved to" in capsys.readouterr().out


def test_frozen_guided_launch_opens_desktop_app(monkeypatch):
    from neqstron import desktop

    monkeypatch.setattr(sys, "frozen", True, raising=False)
    monkeypatch.setattr(desktop, "launch", lambda: 0)

    assert main([]) == 0

def test_cli_save_then_history(capsys):
    assert main(["--only", "system", "--save"]) == 0
    capsys.readouterr()
    assert main(["--history"]) == 0
    assert "#1" in capsys.readouterr().out


def test_cli_trend_with_no_data_fails_politely(capsys):
    assert main(["--trend", "memory.used_percent"]) == 1
    assert "No data" in capsys.readouterr().err