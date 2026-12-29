from neqstron.platforms import linux, windows

import xml.etree.ElementTree as ET

import pytest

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

EVENTS_XML = (
    "<Event xmlns='http://schemas.microsoft.com/win/2004/08/events/event'><System>"
    "<Provider Name='Microsoft-Windows-Kernel-Power' Guid='{331C3B3A-2005-44C2-AC5E-77220C37D6B4}'/>"
    "<EventID>41</EventID><Level>1</Level><TimeCreated SystemTime='2026-12-29T10:11:12.1234567Z'/>"
    "<Channel>System</Channel></System></Event>\r\n"
    "<Event xmlns='http://schemas.microsoft.com/win/2004/08/events/event'><System>"
    "<Provider Name='disk'/><EventID Qualifiers='49156'>7</EventID><Level>2</Level>"
    "<TimeCreated SystemTime='2026-12-29T09:00:00.0000000Z'/></System></Event>"
)


def test_windows_parses_wevtutil_xml():
    events = windows.parse_events_xml(EVENTS_XML)
    assert [(e["provider"], e["event_id"], e["level"]) for e in events] == [
        ("Microsoft-Windows-Kernel-Power", 41, 1),
        ("disk", 7, 2),
    ]
    assert events[0]["time"].startswith("2026-12-29T10:11")


def test_windows_empty_event_output():
    assert windows.parse_events_xml("  \r\n") == []


def test_windows_malformed_event_xml_raises():
    with pytest.raises(ET.ParseError):
        windows.parse_events_xml("<Event>")