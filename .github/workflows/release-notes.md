## Download

Download `neqstron.exe` below and run it. No installation and no Python needed.

- **Double-click it** for a guided run: it checks the machine and opens an HTML report in your browser.
- **Run it from a terminal** for the command-line options (`neqstron.exe --help`).

## Verify the download

Compare the hash of your download with the one in `neqstron.exe.sha256`:

```powershell
Get-FileHash .\neqstron.exe -Algorithm SHA256
```

## Windows warnings

The executable is not code-signed, so Windows SmartScreen may show "Windows protected your PC" (click *More info*, then *Run anyway*), and some antivirus tools flag executables built with PyInstaller. Neqstron is read-only and its full source is in this repository; you can also run it from source (see the README).