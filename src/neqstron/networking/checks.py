from __future__ import annotations

import socket
import time
from concurrent.futures import ThreadPoolExecutor
from concurrent.futures import TimeoutError as FutureTimeout

import psutil

from neqstron import platforms
from neqstron.core.models import CheckResult, Status
from neqstron.core.process import run

DNS_TEST_HOSTS = ["example.com", "google.com"]
DNS_TIMEOUT = 5
INTERNET_TARGETS = [("1.1.1.1", 443), ("8.8.8.8", 53)]
TCP_TIMEOUT = 4


def _usable(ip: str) -> bool:
    # 127.x = loopback, 169.254.x = self-assigned when DHCP fails
    return not ip.startswith(("127.", "169.254."))


def check_interfaces() -> CheckResult:
    name = "Network interfaces"
    addrs = psutil.net_if_addrs()
    stats = psutil.net_if_stats()

    interfaces = []
    for iface, entries in addrs.items():
        ipv4 = [a.address for a in entries if a.family == socket.AF_INET]
        if not ipv4:
            continue
        st = stats.get(iface)
        interfaces.append(
            {
                "name": iface,
                "is_up": bool(st and st.isup),
                "speed_mbps": st.speed if st else 0,
                "ipv4": ipv4,
            }
        )

    active = [i for i in interfaces if i["is_up"] and any(_usable(ip) for ip in i["ipv4"])]
    apipa = [i for i in interfaces if i["is_up"] and any(ip.startswith("169.254.") for ip in i["ipv4"])]
    data = {"interfaces": interfaces}

    if active:
        names = ", ".join(i["name"] for i in active)
        return CheckResult(name=name, status=Status.OK, summary=f"{len(active)} active: {names}", data=data)
    if apipa:
        return CheckResult(
            name=name,
            status=Status.CRITICAL,
            summary="Only a self-assigned 169.254.x.x address; DHCP probably failed",
            data=data,
            suggestion="The router isn't handing out addresses. Reconnect to the network, "
            "restart the router, or run 'ipconfig /renew'.",
        )
    return CheckResult(
        name=name,
        status=Status.CRITICAL,
        summary="No active interface with an IP address",
        data=data,
        suggestion="Check the cable or Wi-Fi connection and that the adapter is enabled.",
    )


def _ping(host: str) -> bool:
    cmd = platforms.ping_command(host)
    if cmd is None:
        return False
    proc = run(cmd, timeout=6)
    if proc is None:
        return False
    # Windows ping can return 0 on "host unreachable", so also require a real reply (TTL=)
    return proc.returncode == 0 and "TTL=" in proc.stdout.upper()


def check_gateway() -> CheckResult:
    name = "Default gateway"
    gateway = platforms.default_gateway()
    if gateway is None:
        return CheckResult(
            name=name,
            status=Status.CRITICAL,
            summary="No default gateway found",
            suggestion="This machine has no route out of the local network. Check the Wi-Fi/Ethernet "
            "connection, then run 'ipconfig /all' and look for a Default Gateway.",
        )
    reachable = _ping(gateway)
    data = {"gateway": gateway, "reachable": reachable}
    if reachable:
        return CheckResult(name=name, status=Status.OK, summary=f"Gateway {gateway} replies to ping", data=data)
    return CheckResult(
        name=name,
        status=Status.WARNING,
        summary=f"Gateway {gateway} did not reply to ping",
        data=data,
        suggestion="Some routers ignore ping on purpose. If the internet check passes this is harmless; "
        "if it fails too, check the router, cable or Wi-Fi signal.",
    )


def check_internet() -> CheckResult:
    name = "Internet connectivity (by IP)"
    attempts = []
    for host, port in INTERNET_TARGETS:
        try:
            with socket.create_connection((host, port), timeout=TCP_TIMEOUT):
                reachable = True
        except OSError:
            reachable = False
        attempts.append({"host": host, "port": port, "reachable": reachable})

    ok = sum(a["reachable"] for a in attempts)
    total = len(attempts)
    data = {"attempts": attempts}

    if ok == total:
        return CheckResult(name=name, status=Status.OK, summary=f"Reached {ok}/{total} targets", data=data)
    if ok > 0:
        return CheckResult(
            name=name,
            status=Status.WARNING,
            summary=f"Reached only {ok}/{total} targets",
            data=data,
            suggestion="Connectivity is partial or unstable. A firewall may be blocking one of the ports, "
            "or the connection is flaky.",
        )
    return CheckResult(
        name=name,
        status=Status.CRITICAL,
        summary="Could not reach any internet target",
        data=data,
        suggestion="If the gateway check passed, the problem is upstream: the router's internet "
        "connection or the ISP. Try restarting the router.",
    )


def _resolve(host: str) -> tuple[str | None, int | None]:
    start = time.perf_counter()
    try:
        ip = socket.getaddrinfo(host, None, socket.AF_INET)[0][4][0]
    except OSError:
        return None, None
    return ip, round((time.perf_counter() - start) * 1000)


def check_dns() -> CheckResult:
    name = "DNS resolution"
    # getaddrinfo has no timeout option, so run it in threads and stop waiting after DNS_TIMEOUT
    pool = ThreadPoolExecutor(max_workers=len(DNS_TEST_HOSTS))
    futures = {host: pool.submit(_resolve, host) for host in DNS_TEST_HOSTS}
    results = []
    for host, future in futures.items():
        try:
            ip, ms = future.result(timeout=DNS_TIMEOUT)
        except FutureTimeout:
            ip, ms = None, None
        results.append({"host": host, "ip": ip, "ms": ms, "resolved": ip is not None})
    pool.shutdown(wait=False, cancel_futures=True)

    ok = sum(r["resolved"] for r in results)
    total = len(results)
    data = {"lookups": results}

    if ok == total:
        slowest = max(r["ms"] for r in results)
        return CheckResult(
            name=name, status=Status.OK, summary=f"Resolved {ok}/{total} names (slowest {slowest} ms)", data=data
        )
    if ok > 0:
        return CheckResult(
            name=name,
            status=Status.WARNING,
            summary=f"Resolved only {ok}/{total} names",
            data=data,
            suggestion="DNS is working intermittently. Try another DNS server such as 1.1.1.1 or 8.8.8.8.",
        )
    return CheckResult(
        name=name,
        status=Status.CRITICAL,
        summary="No names could be resolved",
        data=data,
        suggestion="If the internet check passed, DNS is the problem: try 'ipconfig /flushdns', then set a "
        "public DNS server (1.1.1.1 or 8.8.8.8) in the adapter settings.",
    )


def run_all() -> list[CheckResult]:
    # bottom-up order: interface -> gateway -> internet by IP -> DNS by name
    return [check_interfaces(), check_gateway(), check_internet(), check_dns()]