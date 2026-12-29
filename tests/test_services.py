from neqstron import platforms
from neqstron.core.models import Status
from neqstron.diagnostics import services

RUNNING = {"status": "running", "start_type": "automatic", "display_name": "x"}
STOPPED_AUTO = {"status": "stopped", "start_type": "automatic", "display_name": "x"}
STOPPED_MANUAL = {"status": "stopped", "start_type": "manual", "display_name": "x"}
DISABLED = {"status": "stopped", "start_type": "disabled", "display_name": "x"}


def test_running_service_is_ok():
    assert services.judge_service(RUNNING, False) is Status.OK


def test_stopped_automatic_service_is_a_warning():
    assert services.judge_service(STOPPED_AUTO, False) is Status.WARNING


def test_disabled_essential_service_is_critical():
    assert services.judge_service(DISABLED, False) is Status.CRITICAL


def test_stopped_on_demand_service_is_normal():
    assert services.judge_service(STOPPED_MANUAL, True) is Status.OK


def test_disabled_on_demand_service_is_only_a_warning():
    assert services.judge_service(DISABLED, True) is Status.WARNING


def test_missing_service_is_not_a_verdict():
    assert services.judge_service(None, False) is Status.INFO


def test_check_names_the_stopped_service(monkeypatch):
    states = {s.name: RUNNING for s in services.SERVICES}
    states["Dnscache"] = STOPPED_AUTO
    monkeypatch.setattr(platforms, "IS_WINDOWS", True)
    monkeypatch.setattr(platforms, "service_states", lambda names: states)
    result = services.check_services()
    assert result.status is Status.WARNING
    assert "DNS Client" in result.summary
    assert result.suggestion


def test_non_windows_is_informational(monkeypatch):
    monkeypatch.setattr(platforms, "IS_WINDOWS", False)
    assert services.check_services().status is Status.INFO