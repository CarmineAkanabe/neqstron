# Neqstron
![CI](https://github.com/CarmineAkanabe/neqstron/actions/workflows/ci.yml/badge.svg)

**Read-only system and network diagnostics for IT support, written in Python.**

![Python 3.10+](https://img.shields.io/badge/python-3.10%2B-blue)
![License: MIT](https://img.shields.io/badge/license-MIT-green)
![Status: in development](https://img.shields.io/badge/status-in%20development-orange)

## Download

Grab `neqstron.exe` from the [latest release](https://github.com/CarmineAkanabe/neqstron/releases/latest). No Python needed. Double-click it for a guided run that opens an HTML report in your browser, or run it from a terminal for the options below. Windows SmartScreen may warn because the file isn't code-signed; each release includes a SHA-256 checksum.

## Overview

Neqstron is a small diagnostic tool of the kind an IT support technician reaches for when someone says "my computer is slow" or "the internet doesn't work". It collects information about a machine, runs a series of checks, and reports what it found along with a suggested next step.

It is **strictly read-only**. It never deletes files, kills processes or changes configuration. It only observes and reports.

> **Status:** early development. The core engine, system information and network diagnostics work today. Health checks, report generation and a desktop (tkinter) interface are in progress; see the [roadmap](#roadmap).

## What it does today

### System information

OS and version, CPU (physical and logical cores), RAM, uptime and per-disk usage.

### Network diagnostics

The network checks run **bottom-up**, the same way a technician would troubleshoot. Each layer depends on the one below it, so the first failure points at the likely cause.

| Order | Check | What it tests | What a failure usually means |
| ----- | ----- | ------------- | ---------------------------- |
| 1 | Network interfaces | Is there an active adapter with a usable IP address? | No connection, or DHCP failed (self-assigned `169.254.x.x` address) |
| 2 | Default gateway | Is a default route present, and does the router answer ping? | Cable, Wi-Fi or router problem. A silent gateway is only a warning, since some routers ignore ping |
| 3 | Internet (by IP) | Can it open TCP connections to public addresses without using DNS? | The problem is upstream: router WAN side or ISP |
| 4 | DNS resolution | Can it resolve hostnames, with a timeout? | If step 3 passed, DNS is the culprit |

Every check returns a status (`INFO`, `OK`, `WARNING`, `CRITICAL`, `ERROR`), a one-line summary, structured data, and, when something is wrong, a plain-language suggestion.

## Example output

```text
[INFO] System information: Windows 11, 8 logical cores, 13.9 GB RAM
  Host:     DESKTOP-XXXXXXX
  OS:       Windows 11 (version 10.0.26100)
  ...
[ OK ] Network interfaces: 1 active: Wi-Fi
[ OK ] Default gateway: Gateway 192.168.1.1 replies to ping
[ OK ] Internet connectivity (by IP): Reached 2/2 targets
[ OK ] DNS resolution: Resolved 2/2 names (slowest 41 ms)
```
![Neqstron HTML report](screenshots/report.png)

## Getting started

**Requirements:** Python 3.10 or newer. Windows 10/11 is the primary target.

```bash
git clone https://github.com/CarmineAkanabe/neqstron.git
cd neqstron

python -m venv .venv
source .venv/Scripts/activate      # Git Bash on Windows
# .\.venv\Scripts\Activate.ps1     # PowerShell
# source .venv/bin/activate        # Linux

pip install -r requirements.txt
pip install -e .
```

## Usage

```bash
python -m neqstron                  # run all checks
python -m neqstron --only network   # network checks only
python -m neqstron --only system    # system information only
python -m neqstron --json           # machine-readable output
python -m neqstron --only events    # system events only (windows)
python -m neqstron --only services  # running system services only (windows)
python -m neqstron --report reports/file-name.html    # generate a report file either html, txt, or csv
python -m neqstron --only health --report reports/file-name.txt   # generate a report file for a particular diagnostic type
```

**Exit codes:** `0` if nothing is critical, `1` if any check is `CRITICAL` or `ERROR`, so it can be used in scripts.

## Design notes

- **Read-only by design.** A diagnostic tool should never be the thing that breaks the machine.
- **The core never imports the UI.** Every check returns a plain `CheckResult`. The CLI, the planned GUI and the planned reports all consume the same data.
- **OS-specific code is isolated** in `platforms/`, so the rest of the app doesn't care whether it runs on Windows or Linux.
- **Parsing is separated from running commands**, so the logic can be unit-tested with sample output instead of a real network. Parsing relies on numeric fields and return codes, not on translated text, so it is not tied to the system language.
- **Tests don't depend on your network.** Network checks are tested with mocked sockets and gateways.

## Project structure

```text
neqstron/
├── src/neqstron/
│   ├── core/          # CheckResult model, subprocess helper
│   ├── diagnostics/   # system information (health checks planned)
│   ├── networking/    # layered network checks
│   ├── platforms/     # OS-specific code: gateway lookup, ping
│   ├── reporting/     # report generation (planned)
│   ├── ui/            # tkinter interface (planned)
│   └── cli.py         # command-line entry point
├── tests/
├── docs/
└── screenshots/
```

## Platform support

| Platform | Status |
| -------- | ------ |
| Windows 10/11 | Primary target, developed and tested here |
| Linux | Gateway and ping support implemented and unit-tested; not yet validated on a real machine |
| macOS | Not supported yet |

## Roadmap

- [x] Core data model (`CheckResult`, `Status`)
- [x] System information
- [x] Network diagnostics (interfaces, gateway, internet, DNS)
- [x] Command-line interface with JSON output
- [x] System health checks: disk space, RAM and CPU pressure, top resource-heavy processes
- [x] Service and event-log inspection
- [x] Report generation (text, HTML, CSV)
- [x] Diagnostic history and trends (local SQLite)
- [ ] Desktop interface (tkinter)
- [x] Windows executable release (PyInstaller)

## Development

```bash
pip install -r requirements.txt
pip install -e .
pytest -v
```

## License

Released under the [MIT License](LICENSE).

## Author

Ade Serge ([@CarmineAkanabe](https://github.com/CarmineAkanabe))