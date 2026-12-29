from __future__ import annotations

import html
import platform
import csv
import io
from datetime import datetime
from pathlib import Path

from neqstron.core.models import CheckResult, Status, worst_status

TAGS = {
    Status.INFO: "[INFO]",
    Status.OK: "[ OK ]",
    Status.WARNING: "[WARN]",
    Status.CRITICAL: "[FAIL]",
    Status.ERROR: "[ERR ]",
}

NEEDS_ATTENTION = (Status.WARNING, Status.CRITICAL, Status.ERROR)

_CSS = """
body { margin: 0; background: #E8EDF3; color: #263445; font-family: Arial, sans-serif; }
main { max-width: 860px; margin: 24px auto; background: #fff; padding: 32px 36px; border-top: 8px solid #102D4A; }
h1 { margin: 0 0 4px; color: #102D4A; }
h2 { margin: 28px 0 10px; color: #102D4A; border-bottom: 2px solid #4D8FC7; padding-bottom: 4px; font-size: 1.1rem; }
.meta { color: #687B8E; margin: 2px 0; }
table { width: 100%; border-collapse: collapse; }
td { padding: 6px 8px; border-bottom: 1px solid #DCE4EC; vertical-align: top; }
.tag { display: inline-block; min-width: 4.5em; text-align: center; padding: 1px 8px; border-radius: 4px;
       color: #fff; font-size: 0.8rem; font-weight: bold; }
.ok { background: #2E7D32; } .info { background: #23699F; } .warning { background: #B26A00; }
.critical { background: #B3261E; } .error { background: #6A1B9A; }
li { margin-bottom: 10px; }
pre { background: #F3F6FA; padding: 14px; overflow-x: auto; font-size: 0.85rem; }
@media print { body { background: #fff; } main { margin: 0; } }
"""


def detect_format(path: Path) -> str:
    suffix = path.suffix.lower()
    if suffix in (".html", ".htm"):
        return "html"
    if suffix == ".txt":
        return "text"
    if suffix == ".csv":
        return "csv"
    raise ValueError(f"Unsupported report format '{suffix or path.name}'. Use a .txt, .html or .csv file name.")

def _overall(results: list[CheckResult]) -> Status:
    # INFO results are context, not verdicts, so they don't count towards overall health
    return worst_status(r.status for r in results if r.status is not Status.INFO)


def _machine(results: list[CheckResult]) -> str:
    for r in results:
        if "hostname" in r.data:
            return f"{r.data['hostname']} ({r.data['os']} {r.data['os_release']})"
    return platform.node() or "unknown"


def _detail_lines(results: list[CheckResult]) -> list[str]:
    lines: list[str] = []
    for r in results:
        d = r.data
        if "hostname" in d:
            lines += [
                "System",
                f"  Host:    {d['hostname']}",
                f"  OS:      {d['os']} {d['os_release']} (version {d['os_version']})",
                f"  CPU:     {d['processor']}",
                f"  Cores:   {d['cpu_physical_cores']} physical / {d['cpu_logical_cores']} logical",
                f"  RAM:     {d['ram_total_gb']} GB ({d['ram_used_percent']}% used)",
                "  Disks:",
            ]
            lines += [
                f"    {x['device']:<6} {x['free_gb']} GB free of {x['total_gb']} GB ({x['used_percent']}% used)"
                for x in d["disks"]
            ]
            lines.append("")
        if "top_memory" in d:
            for title, key in (("Top processes by memory", "top_memory"), ("Top processes by CPU", "top_cpu")):
                lines.append(title)
                lines += [
                    f"  {p['name']:<28} pid {p['pid']:<7} {p['memory_mb']:>6} MB  {p['cpu_percent']:>5}% CPU"
                    for p in d[key]
                ]
                lines.append("")
        if "services" in d:
            lines.append("Essential services")
            lines += [f"  {s['label']:<36} {s['state']:<10} start: {s['start_type']}" for s in d["services"]]
            lines.append("")
        if "top_events" in d:
            lines.append(f"Most notable errors (last {d['window_hours']}h)")
            lines += [
                f"  x{e['count']:<4} {e['provider']} (ID {e['event_id']}, {e['log']})"
                + (f" - {e['hint']}" if e["hint"] else "")
                for e in d["top_events"]
            ]
            lines.append("")
    return lines


def render_text(results: list[CheckResult], generated_at: datetime | None = None) -> str:
    generated_at = generated_at or datetime.now()
    overall = _overall(results)
    lines = [
        "NEQSTRON DIAGNOSTIC REPORT",
        "==========================",
        f"Generated: {generated_at:%Y-%m-%d %H:%M:%S}",
        f"Machine:   {_machine(results)}",
        f"Overall:   {overall.value.upper()}",
        "",
        "FINDINGS",
        "--------",
    ]
    lines += [f"{TAGS[r.status]} {r.name}: {r.summary}" for r in results]

    issues = [r for r in results if r.status in NEEDS_ATTENTION]
    lines += ["", "RECOMMENDED ACTIONS", "-------------------"]
    if not issues:
        lines.append("No issues detected.")
    for r in issues:
        lines.append(f"* {r.name}: {r.summary}")
        if r.suggestion:
            lines.append(f"    -> {r.suggestion}")

    details = _detail_lines(results)
    if details:
        lines += ["", "DETAILS", "-------", *details]
    return "\n".join(lines).rstrip() + "\n"


def render_html(results: list[CheckResult], generated_at: datetime | None = None) -> str:
    generated_at = generated_at or datetime.now()
    esc = html.escape
    overall = _overall(results)

    rows = "\n".join(
        f'<tr><td><span class="tag {r.status.value}">{r.status.value.upper()}</span></td>'
        f"<td>{esc(r.name)}</td><td>{esc(r.summary)}</td></tr>"
        for r in results
    )

    issues = [r for r in results if r.status in NEEDS_ATTENTION]
    if issues:
        items = []
        for r in issues:
            suggestion = f"<br>{esc(r.suggestion)}" if r.suggestion else ""
            items.append(f"<li><strong>{esc(r.name)}:</strong> {esc(r.summary)}{suggestion}</li>")
        actions = "<ul>" + "\n".join(items) + "</ul>"
    else:
        actions = "<p>No issues detected.</p>"

    details = esc("\n".join(_detail_lines(results)).rstrip())
    machine = esc(_machine(results))
    stamp = f"{generated_at:%Y-%m-%d %H:%M:%S}"

    return f"""<!doctype html>
<html lang="en">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>Neqstron report - {machine}</title>
<style>{_CSS}</style>
</head>
<body>
<main>
<h1>Neqstron diagnostic report</h1>
<p class="meta">Machine: {machine}</p>
<p class="meta">Generated: {stamp}</p>
<p><span class="tag {overall.value}">Overall: {overall.value.upper()}</span></p>
<h2>Findings</h2>
<table>
{rows}
</table>
<h2>Recommended actions</h2>
{actions}
<h2>Details</h2>
<pre>{details}</pre>
</main>
</body>
</html>
"""

CSV_COLUMNS = ["timestamp", "machine", "status", "check", "summary", "suggestion"]


def _csv_safe(value: str) -> str:
    # spreadsheets run cells starting with = + - @ as formulas, and these values come
    # from the machine being inspected, so defuse them
    return "'" + value if value[:1] in ("=", "+", "-", "@", "\t", "\r") else value


def render_csv(results: list[CheckResult], generated_at: datetime | None = None) -> str:
    generated_at = generated_at or datetime.now()
    stamp = f"{generated_at:%Y-%m-%d %H:%M:%S}"
    machine = _csv_safe(_machine(results))
    buffer = io.StringIO()
    writer = csv.writer(buffer)
    writer.writerow(CSV_COLUMNS)
    for r in results:
        writer.writerow(
            [stamp, machine, r.status.value, _csv_safe(r.name), _csv_safe(r.summary), _csv_safe(r.suggestion or "")]
        )
    return buffer.getvalue()

def save_report(results: list[CheckResult], path: Path, generated_at: datetime | None = None) -> Path:
    path = Path(path)
    fmt = detect_format(path)
    if fmt == "html":
        content = render_html(results, generated_at)
    elif fmt == "csv":
        content = render_csv(results, generated_at)
    else:
        content = render_text(results, generated_at)
    path.parent.mkdir(parents=True, exist_ok=True)
    # utf-8-sig writes a BOM so Excel reads non-ASCII text correctly; newline="" keeps csv's own line endings
    is_csv = fmt == "csv"
    path.write_text(content, encoding="utf-8-sig" if is_csv else "utf-8", newline="" if is_csv else None)
    return path