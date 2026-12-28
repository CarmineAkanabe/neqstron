from __future__ import annotations

from dataclasses import dataclass, field
from enum import Enum
from typing import Any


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