## Neqstron v0.2.0

Neqstron now includes a native Windows desktop dashboard alongside its command-line diagnostics.

### What's new

- **Desktop dashboard:** Run full or focused checks, inspect structured results, and view key system readings.
- **Local history and trends:** Review saved runs and plot metric readings over time. History stays in the local Neqstron database.
- **Loopback API:** The desktop UI uses a local-only API; no account or cloud service is required.
- **Verified update downloads:** Check for releases and optionally download the executable to a chosen path after SHA-256 verification. Updates are never installed automatically.

### Launch and command line

Double-click `neqstron.exe` to open the desktop dashboard. Existing terminal options remain available (`neqstron.exe --help`); use `--check-updates` to check for a release and `--download-update PATH` to download and verify one.

## Download and verify

Download `neqstron.exe` and `neqstron.exe.sha256` below. Compare the hash of the executable with the published checksum:

```powershell
Get-FileHash .\neqstron.exe -Algorithm SHA256
```

## Windows warnings

The executable is not code-signed, so Windows SmartScreen may show "Windows protected your PC" (click *More info*, then *Run anyway*), and some antivirus tools flag executables built with PyInstaller. Neqstron is read-only and its full source is in this repository; you can also run it from source (see the README).