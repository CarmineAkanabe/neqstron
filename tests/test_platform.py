from neqstron.platforms import linux, windows

ROUTE_PRINT = """
===========================================================================
IPv4 Route Table
===========================================================================
Active Routes:
Network Destination        Netmask          Gateway       Interface  Metric
          0.0.0.0          0.0.0.0      192.168.1.1    192.168.1.50     25
          0.0.0.0          0.0.0.0         10.0.0.1       10.0.0.7      50
        127.0.0.0        255.0.0.0         On-link         127.0.0.1    331
===========================================================================
Persistent Routes:
  None
"""

ROUTE_PRINT_NO_GATEWAY = """
Active Routes:
Network Destination        Netmask          Gateway       Interface  Metric
          0.0.0.0          0.0.0.0         On-link     169.254.10.2    281
"""

PROC_NET_ROUTE = (
    "Iface\tDestination\tGateway\tFlags\tRefCnt\tUse\tMetric\tMask\tMTU\tWindow\tIRTT\n"
    "eth0\t00000000\t0101A8C0\t0003\t0\t0\t100\t00000000\t0\t0\t0\n"
    "eth0\t0001A8C0\t00000000\t0001\t0\t0\t100\t00FFFFFF\t0\t0\t0\n"
)


def test_windows_picks_lowest_metric_gateway():
    assert windows.parse_route_print(ROUTE_PRINT) == "192.168.1.1"


def test_windows_on_link_default_means_no_gateway():
    assert windows.parse_route_print(ROUTE_PRINT_NO_GATEWAY) is None


def test_linux_decodes_little_endian_gateway():
    assert linux.parse_proc_net_route(PROC_NET_ROUTE) == "192.168.1.1"


def test_linux_no_default_route():
    header_only = PROC_NET_ROUTE.splitlines()[0] + "\n"
    assert linux.parse_proc_net_route(header_only) is None