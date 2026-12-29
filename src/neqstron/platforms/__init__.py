from __future__ import annotations

import sys

IS_WINDOWS = sys.platform == "win32"

if IS_WINDOWS:
    from neqstron.platforms.windows import default_gateway, ping_command, recent_events, service_states
else:
    if sys.platform.startswith("linux"):
        from neqstron.platforms.linux import default_gateway, ping_command
    else:

        def default_gateway() -> str | None:
            return None

        def ping_command(host: str) -> list[str] | None:
            return None

    # Windows-only for now. Diagnostics check IS_WINDOWS before calling these.
    def service_states(names: list[str]) -> dict[str, dict | None] | None:
        return None

    def recent_events(hours: int, limit: int) -> list[dict] | None:
        return None


__all__ = ["IS_WINDOWS", "default_gateway", "ping_command", "recent_events", "service_states"]