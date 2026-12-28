from __future__ import annotations

import sys

if sys.platform == "win32":
    from neqstron.platforms.windows import default_gateway, ping_command
elif sys.platform.startswith("linux"):
    from neqstron.platforms.linux import default_gateway, ping_command
else:

    def default_gateway() -> str | None:
        return None

    def ping_command(host: str) -> list[str] | None:
        return None


__all__ = ["default_gateway", "ping_command"]