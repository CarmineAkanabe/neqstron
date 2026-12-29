from __future__ import annotations

import argparse
import json
import sys
import os
from datetime import datetime

from pathlib import Path
from dataclasses import asdict

from neqstron.reporting.report import TAGS, detect_format, save_report
from neqstron.core.models import CheckResult, Status
from neqstron import runner
from neqstron.networking import checks as network_checks


def _format_uptime(seconds: int) -> str:
    days, rem = divmod(seconds, 86400)
    hours, rem = divmod(rem, 3600)
    minutes = rem // 60
    return f"{days}d {hours}h {minutes}m"


def _print_system_details(d: dict) -> None:
    print(f"  Host:     {d['hostname']}")
    print(f"  OS:       {d['os']} {d['os_release']} (version {d['os_version']})")
    print(f"  Arch:     {d['architecture']}")
    print(f"  CPU:      {d['processor']}")
    print(f"  Cores:    {d['cpu_physical_cores']} physical / {d['cpu_logical_cores']} logical")
    print(f"  RAM:      {d['ram_total_gb']} GB ({d['ram_used_percent']}% used)")
    print(f"  Uptime:   {_format_uptime(d['uptime_seconds'])} (since {d['boot_time']})")
    print("  Disks:")
    for disk in d["disks"]:
        print(
            f"    {disk['device']:<8} {disk['filesystem']:<6} "
            f"{disk['free_gb']} GB free of {disk['total_gb']} GB "
            f"({disk['used_percent']}% used)"
        )

def _print_process_details(d: dict) -> None:
    for title, key in (("Top memory", "top_memory"), ("Top CPU", "top_cpu")):
        print(f"  {title}:")
        for p in d[key]:
            print(
                f"    {p['name']:<28} pid {p['pid']:<7} "
                f"{p['memory_mb']:>6} MB  {p['cpu_percent']:>5}% CPU"
            )

def _print_service_details(d: dict) -> None:
    for s in d["services"]:
        print(f"    {s['label']:<36} {s['state']:<10} start: {s['start_type']:<10} {s['status'].upper()}")


def _print_event_details(d: dict) -> None:
    capped = "+" if d["capped"] else ""
    print(f"  Errors and critical events in the last {d['window_hours']}h: {d['total']}{capped}")
    for e in d["top_events"]:
        print(f"    x{e['count']:<4} {e['provider']} (ID {e['event_id']}) in {e['log']}")
        if e["hint"]:
            print(f"          {e['hint']}")

def _print_result(result: CheckResult) -> None:
    print(f"{TAGS[result.status]} {result.name}: {result.summary}")
    if "hostname" in result.data:
        _print_system_details(result.data)
    if "top_memory" in result.data:
        _print_process_details(result.data)
    if "services" in result.data:
        _print_service_details(result.data)
    if "top_events" in result.data:
        _print_event_details(result.data)
    if result.suggestion:
        print(f"       -> {result.suggestion}")

def _is_guided_launch(argv: list[str] | None) -> bool:
    """True when the packaged .exe is started with no arguments, e.g. by double-clicking it."""
    args = sys.argv[1:] if argv is None else argv
    return bool(getattr(sys, "frozen", False)) and not args


def _open_file(path: Path) -> None:
    try:
        os.startfile(path)  # Windows only: opens with the default app (the browser, for .html)
    except (AttributeError, OSError):
        pass


def _guided_run() -> int:
    print("Neqstron - running all checks, this takes about 10 seconds...\n")
    results = runner.collect()
    for result in results:
        _print_result(result)

    folder = Path.home() / "Neqstron reports"
    saved = save_report(results, folder / f"neqstron-{datetime.now():%Y%m%d-%H%M%S}.html")
    print(f"\nReport saved to {saved}")
    _open_file(saved)

    try:
        input("\nPress Enter to close...")
    except EOFError:  # no console attached
        pass
    return 1 if any(r.status in (Status.CRITICAL, Status.ERROR) for r in results) else 0


def main(argv: list[str] | None = None) -> int:
    if _is_guided_launch(argv):
        return _guided_run()
    parser = argparse.ArgumentParser(
        prog="neqstron",
        description="Read-only system diagnostics utility.",
    )
    parser.add_argument("--json", action="store_true", help="output raw JSON instead of text")
    parser.add_argument(
        "--only", choices=list(runner.GROUPS), help="run only one group of checks"
    )
    parser.add_argument(
        "--report", metavar="PATH", help="also save a report; format follows the extension (.txt, .html or .csv)"
    )
    args = parser.parse_args(argv)

    report_path = Path(args.report) if args.report else None
    if report_path:
        try:
            detect_format(report_path)  # fail fast, before the slow checks run
        except ValueError as exc:
            parser.error(str(exc))

    results = runner.collect(args.only)

    if args.json:
        print(json.dumps([asdict(r) for r in results], indent=2, default=str))
    else:
        for result in results:
            _print_result(result)

    if report_path:
        saved = save_report(results, report_path)
        print(f"Report saved to {saved.resolve()}", file=sys.stderr)  # stderr keeps --json output clean

    failed = any(r.status in (Status.CRITICAL, Status.ERROR) for r in results)
    return 1 if failed else 0