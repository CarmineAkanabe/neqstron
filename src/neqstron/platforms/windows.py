from __future__ import annotations

import ipaddress
import xml.etree.ElementTree as ET

import psutil

from neqstron.core.process import run


def _is_ipv4(value: str) -> bool:
    try:
        ipaddress.IPv4Address(value)
    except ValueError:
        return False
    return True


def parse_route_print(text: str) -> str | None:
    """Return the gateway of the lowest-metric default route, or None."""
    best_metric: int | None = None
    best_gateway: str | None = None
    for line in text.splitlines():
        parts = line.split()
        if len(parts) < 5 or parts[0] != "0.0.0.0" or parts[1] != "0.0.0.0":
            continue
        gateway = parts[2]
        if not _is_ipv4(gateway):  # e.g. "On-link"
            continue
        try:
            metric = int(parts[4])
        except ValueError:
            continue
        if best_metric is None or metric < best_metric:
            best_metric, best_gateway = metric, gateway
    return best_gateway


def default_gateway() -> str | None:
    proc = run(["route", "print", "-4"])
    return parse_route_print(proc.stdout) if proc else None


def ping_command(host: str) -> list[str]:
    return ["ping", "-n", "1", "-w", "1500", host]

_EVENT_NS = {"e": "http://schemas.microsoft.com/win/2004/08/events/event"}


def service_states(names: list[str]) -> dict[str, dict | None]:
    """Map each service name to its state, or None if it isn't installed or can't be read."""
    states: dict[str, dict | None] = {}
    for name in names:
        try:
            svc = psutil.win_service_get(name)
            states[name] = {
                "status": svc.status(),
                "start_type": svc.start_type(),
                "display_name": svc.display_name(),
            }
        except (psutil.Error, OSError):
            states[name] = None
    return states


def parse_events_xml(text: str) -> list[dict]:
    """Parse 'wevtutil qe ... /f:xml' output: a series of <Event> elements with no root."""
    if not text.strip():
        return []
    root = ET.fromstring(f"<Events>{text}</Events>")
    events = []
    for event in root.findall("e:Event", _EVENT_NS):
        system = event.find("e:System", _EVENT_NS)
        if system is None:
            continue
        provider = system.find("e:Provider", _EVENT_NS)
        event_id = system.find("e:EventID", _EVENT_NS)
        level = system.find("e:Level", _EVENT_NS)
        created = system.find("e:TimeCreated", _EVENT_NS)
        if provider is None or event_id is None or level is None or created is None:
            continue
        try:
            events.append(
                {
                    "provider": provider.get("Name", "?"),
                    "event_id": int(event_id.text),
                    "level": int(level.text),
                    "time": created.get("SystemTime", ""),
                }
            )
        except (TypeError, ValueError):
            continue
    return events


def recent_events(hours: int, limit: int) -> list[dict] | None:
    """Critical (level 1) and error (level 2) events from the System and Application logs."""
    events: list[dict] = []
    window_ms = hours * 3600 * 1000
    query = f"*[System[(Level=1 or Level=2) and TimeCreated[timediff(@SystemTime) <= {window_ms}]]]"
    for log in ("System", "Application"):
        proc = run(["wevtutil", "qe", log, f"/q:{query}", f"/c:{limit}", "/rd:true", "/f:xml"], timeout=20)
        if proc is None or proc.returncode != 0:
            return None
        try:
            events += [{**e, "log": log} for e in parse_events_xml(proc.stdout)]
        except ET.ParseError:
            return None
    return events