from __future__ import annotations

import subprocess


def run(args: list[str], timeout: float = 5) -> subprocess.CompletedProcess | None:
    """Run a command and capture its output. Returns None if it can't run or times out."""
    try:
        return subprocess.run(
            args,
            capture_output=True,
            text=True,
            errors="replace",
            timeout=timeout,
            creationflags=getattr(subprocess, "CREATE_NO_WINDOW", 0),
        )
    except (OSError, subprocess.TimeoutExpired):
        return None