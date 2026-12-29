from __future__ import annotations

from dataclasses import dataclass, field
from enum import Enum
from typing import Any

from collections.abc import Iterable


class Status(str, Enum):
    INFO = "info"          # purely informational (e.g. system specs)
    OK = "ok"              # check ran, nothing wrong
    WARNING = "warning"    # worth attention
    CRITICAL = "critical"  # needs action
    ERROR = "error"        # the check itself failed to run


@dataclass
class CheckResult:
    name: str
    status: Status
    summary: str
    data: dict[str, Any] = field(default_factory=dict)
    suggestion: str | None = None

_SEVERITY = {
    Status.INFO: 0,
    Status.OK: 1,
    Status.WARNING: 2,
    Status.ERROR: 3,
    Status.CRITICAL: 4,
}


def worst_status(statuses: Iterable[Status]) -> Status:
    return max(statuses, key=_SEVERITY.__getitem__, default=Status.OK)

def overall_status(results: Iterable[CheckResult]) -> Status:
    """Worst status among real verdicts. INFO results are context, not verdicts."""
    return worst_status(r.status for r in results if r.status is not Status.INFO)