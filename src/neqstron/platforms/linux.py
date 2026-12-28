from __future__ import annotations

import socket
import struct
from pathlib import Path

GATEWAY_FLAG = 0x2


def parse_proc_net_route(text: str) -> str | None:
    for line in text.splitlines()[1:]:  # skip header
        fields = line.split()
        if len(fields) < 4:
            continue
        destination, gateway, flags = fields[1], fields[2], int(fields[3], 16)
        if destination == "00000000" and flags & GATEWAY_FLAG:
            # the kernel stores the address as little-endian hex
            return socket.inet_ntoa(struct.pack("<L", int(gateway, 16)))
    return None


def default_gateway() -> str | None:
    try:
        return parse_proc_net_route(Path("/proc/net/route").read_text())
    except OSError:
        return None


def ping_command(host: str) -> list[str]:
    return ["ping", "-c", "1", "-W", "2", host]