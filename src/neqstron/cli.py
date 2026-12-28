from __future__ import annotations

import argparse
import json
from dataclasses import asdict

from neqstron.core.models import CheckResult
from neqstron.diagnostics import system_info


def _format_uptime(seconds: int) -> str:
    days, rem = divmod(seconds, 86400)
    hours, rem = divmod(rem, 3600)
    minutes = rem // 60
    return f"{days}d {hours}h {minutes}m"


def _print_human(result: CheckResult) -> None:
    d = result.data
    print(f"== {result.name} ==")
    print(f"Host:     {d['hostname']}")
    print(f"OS:       {d['os']} {d['os_release']} (build {d['os_version']})")
    print(f"Arch:     {d['architecture']}")
    print(f"CPU:      {d['processor']}")
    print(f"Cores:    {d['cpu_physical_cores']} physical / {d['cpu_logical_cores']} logical")
    print(f"RAM:      {d['ram_total_gb']} GB ({d['ram_used_percent']}% used)")
    print(f"Uptime:   {_format_uptime(d['uptime_seconds'])} (since {d['boot_time']})")
    print("Disks:")
    for disk in d["disks"]:
        print(
            f"  {disk['device']:<8} {disk['filesystem']:<6} "
            f"{disk['free_gb']} GB free of {disk['total_gb']} GB "
            f"({disk['used_percent']}% used)"
        )


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(
        prog="neqstron",
        description="Read-only system diagnostics utility.",
    )
    parser.add_argument("--json", action="store_true", help="output raw JSON instead of text")
    args = parser.parse_args(argv)

    result = system_info.collect()

    if args.json:
        print(json.dumps(asdict(result), indent=2, default=str))
    else:
        _print_human(result)
    return 0