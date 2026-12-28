from __future__ import annotations

import ipaddress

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