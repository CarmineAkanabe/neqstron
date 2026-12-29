from neqstron import platforms
from neqstron.core.models import Status
from neqstron.diagnostics import events


def _event(provider="SomeProvider", event_id=100, level=2, log="System", time="2026-12-29T10:00:00Z"):
    return {"provider": provider, "event_id": event_id, "level": level, "log": log, "time": time}


def _use(monkeypatch, found):
    monkeypatch.setattr(platforms, "IS_WINDOWS", True)
    monkeypatch.setattr(platforms, "recent_events", lambda hours, limit: found)


def test_known_noise_is_ignored(monkeypatch):
    _use(monkeypatch, [_event("Microsoft-Windows-DistributedCOM", 10016) for _ in range(50)])
    result = events.check_events()
    assert result.status is Status.OK
    assert result.data["total"] == 0


def test_disk_error_is_critical_and_listed_first(monkeypatch):
    _use(monkeypatch, [_event("Other", 5) for _ in range(3)] + [_event("disk", 7)])
    result = events.check_events()
    assert result.status is Status.CRITICAL
    assert result.data["top_events"][0]["provider"] == "disk"
    assert result.data["top_events"][0]["hint"]
    assert result.suggestion


def test_critical_level_event_is_a_warning(monkeypatch):
    _use(monkeypatch, [_event("Microsoft-Windows-Kernel-Power", 41, level=1)])
    assert events.check_events().status is Status.WARNING


def test_error_count_threshold(monkeypatch):
    _use(monkeypatch, [_event(event_id=i) for i in range(events.ERROR_WARN_COUNT - 1)])
    assert events.check_events().status is Status.OK
    _use(monkeypatch, [_event(event_id=i) for i in range(events.ERROR_WARN_COUNT)])
    assert events.check_events().status is Status.WARNING


def test_events_are_grouped_and_counted(monkeypatch):
    _use(monkeypatch, [_event("A", 1)] * 3 + [_event("B", 2)])
    top = events.check_events().data["top_events"]
    assert (top[0]["provider"], top[0]["count"]) == ("A", 3)
    assert top[1]["count"] == 1


def test_unreadable_log_is_an_error(monkeypatch):
    _use(monkeypatch, None)
    assert events.check_events().status is Status.ERROR


def test_non_windows_is_informational(monkeypatch):
    monkeypatch.setattr(platforms, "IS_WINDOWS", False)
    assert events.check_events().status is Status.INFO