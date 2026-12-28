from neqstron import platforms
from neqstron.core.models import Status
from neqstron.networking import checks


def test_missing_gateway_is_critical(monkeypatch):
    monkeypatch.setattr(platforms, "default_gateway", lambda: None)
    assert checks.check_gateway().status is Status.CRITICAL


def test_gateway_ping_failure_is_only_a_warning(monkeypatch):
    monkeypatch.setattr(platforms, "default_gateway", lambda: "192.168.1.1")
    monkeypatch.setattr(checks, "_ping", lambda host: False)
    assert checks.check_gateway().status is Status.WARNING


def test_reachable_gateway_is_ok(monkeypatch):
    monkeypatch.setattr(platforms, "default_gateway", lambda: "192.168.1.1")
    monkeypatch.setattr(checks, "_ping", lambda host: True)
    assert checks.check_gateway().status is Status.OK


def test_internet_unreachable_is_critical(monkeypatch):
    def refuse(*args, **kwargs):
        raise OSError("blocked")

    monkeypatch.setattr(checks.socket, "create_connection", refuse)
    assert checks.check_internet().status is Status.CRITICAL


def test_dns_failure_is_critical(monkeypatch):
    monkeypatch.setattr(checks, "_resolve", lambda host: (None, None))
    assert checks.check_dns().status is Status.CRITICAL