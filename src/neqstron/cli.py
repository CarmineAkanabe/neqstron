from __future__ import annotations

import argparse
import json
import sys
import os
from datetime import datetime
import sqlite3

from pathlib import Path
from dataclasses import asdict
from contextlib import closing

from neqstron.reporting.report import TAGS, detect_format, save_report
from neqstron.core.models import CheckResult, Status
from neqstron.networking import checks as network_checks
from neqstron import api, history, runner, updates


_HISTORY_ERRORS = (OSError, sqlite3.Error, history.HistoryError)
_UPDATE_ERRORS = (OSError, updates.UpdateError)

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
        with closing(history.connect()) as conn:
            history.save_run(conn, results)
    except _HISTORY_ERRORS as exc:
        print(f"(Could not save history: {exc})")
    
    try:
        input("\nPress Enter to close...")
    except EOFError:  # no console attached
        pass
    return 1 if any(r.status in (Status.CRITICAL, Status.ERROR) for r in results) else 0

def _show_history(trend_key: str | None) -> int:
    try:
        with closing(history.connect()) as conn:
            if trend_key:
                series = history.metric_series(conn, trend_key)
                if not series:
                    known = ", ".join(history.metric_keys(conn)) or "none yet"
                    print(f"No data for '{trend_key}'. Available metrics: {known}", file=sys.stderr)
                    return 1
                top = max(point["value"] for point in series)
                for point in series:
                    bar = "#" * round(point["value"] / top * 30) if top else ""
                    print(f"{point['t']}  {point['value']:>9.1f}  {bar}")
                return 0

            runs = history.list_runs(conn, 10)
            if not runs:
                print("No saved runs yet. Use --save to record one.")
                return 0
            for run in runs:
                print(f"#{run['id']:<5} {run['started_at']}  {run['overall'].upper():<9} {run['machine']}")
            return 0
    except _HISTORY_ERRORS as exc:
        print(f"Could not read history: {exc}", file=sys.stderr)
        return 1


def main(argv: list[str] | None = None) -> int:
    if _is_guided_launch(argv):
        from neqstron.desktop import launch

        return launch()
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
    parser.add_argument("--save", action="store_true", help="save this run to the local history database")
    parser.add_argument("--history", action="store_true", help="list recent saved runs and exit")
    parser.add_argument("--trend", metavar="METRIC", help="show one saved metric over time and exit")
    parser.add_argument("--api", action="store_true", help="serve the local JSON API on a loopback address")
    parser.add_argument("--api-port", type=int, default=8765, help="local API port when using --api (default: 8765)")
    update_actions = parser.add_mutually_exclusive_group()
    update_actions.add_argument(
        "--check-updates", action="store_true", help="check GitHub for a newer Neqstron release and exit"
    )
    update_actions.add_argument(
        "--download-update", metavar="PATH", help="download and verify the latest release to PATH, without installing it"
    )


    args = parser.parse_args(argv)
    if args.history or args.trend:
        return _show_history(args.trend)
    if args.api:
        api.serve(port=args.api_port)
        return 0
    if args.check_updates or args.download_update:
        try:
            info = updates.check_for_updates()
            print(f"Current version: {info.current_version}")
            print(f"Latest version:  {info.latest_version}")
            if not info.update_available:
                print("Neqstron is up to date.")
                return 0
            print(f"Update available: {info.release_url}")
            if args.download_update:
                downloaded = updates.download_update(info, args.download_update)
                print(f"Verified download saved to {downloaded}")
            return 0
        except _UPDATE_ERRORS as exc:
            print(f"Could not check for or download an update: {exc}", file=sys.stderr)
            return 1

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

    if args.save:
        try:
            with closing(history.connect()) as conn:
                run_id = history.save_run(conn, results)
            print(f"Saved as run #{run_id} in {history.default_db_path()}", file=sys.stderr)
        except _HISTORY_ERRORS as exc:
            print(f"Could not save history: {exc}", file=sys.stderr)

    failed = any(r.status in (Status.CRITICAL, Status.ERROR) for r in results)
    return 1 if failed else 0