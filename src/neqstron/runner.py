from __future__ import annotations

from collections.abc import Callable

from neqstron.core.models import CheckResult
from neqstron.diagnostics import events, health, services, system_info
from neqstron.networking import checks as network_checks

GROUPS: dict[str, Callable[[], list[CheckResult]]] = {
    "system": lambda: [system_info.collect()],
    "network": network_checks.run_all,
    "health": health.run_all,
    "services": lambda: [services.check_services()],
    "events": lambda: [events.check_events()],
}


def collect(only: str | None = None) -> list[CheckResult]:
    results: list[CheckResult] = []
    for name in [only] if only else list(GROUPS):
        results.extend(GROUPS[name]())
    return results