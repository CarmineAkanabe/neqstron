from __future__ import annotations

from dataclasses import dataclass

from neqstron import platforms
from neqstron.core.models import CheckResult, Status, worst_status


@dataclass(frozen=True)
class ServiceSpec:
    name: str
    label: str
    stopped_is_normal: bool = False  # on-demand services idle in "stopped" on healthy machines


SERVICES = [
    ServiceSpec("Dhcp", "DHCP Client"),
    ServiceSpec("Dnscache", "DNS Client"),
    ServiceSpec("EventLog", "Windows Event Log"),
    ServiceSpec("mpssvc", "Windows Defender Firewall"),
    ServiceSpec("LanmanWorkstation", "Workstation (network shares)"),
    ServiceSpec("RpcSs", "Remote Procedure Call (RPC)"),
    ServiceSpec("Winmgmt", "Windows Management Instrumentation"),
    ServiceSpec("Spooler", "Print Spooler"),
    ServiceSpec("wuauserv", "Windows Update", stopped_is_normal=True),
    ServiceSpec("BITS", "Background Intelligent Transfer", stopped_is_normal=True),
]


def judge_service(state: dict | None, stopped_is_normal: bool) -> Status:
    if state is None:  # not installed or unreadable: not a verdict either way
        return Status.INFO
    if state["status"] == "running":
        return Status.OK
    if state["start_type"] == "disabled":
        return Status.WARNING if stopped_is_normal else Status.CRITICAL
    return Status.OK if stopped_is_normal else Status.WARNING


def check_services() -> CheckResult:
    name = "Essential services"
    if not platforms.IS_WINDOWS:
        return CheckResult(name=name, status=Status.INFO, summary="Service inspection is only available on Windows")

    states = platforms.service_states([s.name for s in SERVICES])
    if states is None:
        return CheckResult(name=name, status=Status.ERROR, summary="Could not read service states")

    rows = []
    for spec in SERVICES:
        state = states.get(spec.name)
        status = judge_service(state, spec.stopped_is_normal)
        rows.append(
            {
                "service": spec.name,
                "label": spec.label,
                "state": state["status"] if state else "not found",
                "start_type": state["start_type"] if state else "-",
                "status": status.value,
            }
        )

    statuses = [Status(r["status"]) for r in rows]
    readable = [s for s in statuses if s is not Status.INFO]
    overall = worst_status(statuses)
    data = {"services": rows}

    if not readable:
        return CheckResult(name=name, status=Status.INFO, summary="Could not read any service", data=data)
    if overall is Status.OK:
        return CheckResult(
            name=name, status=overall, summary=f"{len(readable)} essential services in the expected state", data=data
        )

    flagged = [
        f"{r['label']} {r['state']} ({r['start_type']})" for r in rows if r["status"] in ("warning", "critical")
    ]
    return CheckResult(
        name=name,
        status=overall,
        summary="Not as expected: " + "; ".join(flagged),
        data=data,
        suggestion="Open services.msc, find the service and start it (right-click, Start). A disabled "
        "service must first be set to Manual or Automatic. If it won't start or keeps stopping, "
        "check the event log results for the cause.",
    )