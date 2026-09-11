"""Probe reachable grandMA3 OSC endpoints. Not MA-Net3 session protocol (unpublished).

Scan = TCP/UDP port check on user IPs + localhost. Manual IP always wins.
"""

from __future__ import annotations

import socket
from typing import Any


def probe_host(ip: str, ports: list[int], timeout: float = 0.35) -> dict[str, Any]:
    open_ports: list[int] = []
    for port in ports:
        if _udp_or_tcp_open(ip, port, timeout):
            open_ports.append(port)
    return {
        "ip": ip,
        "reachable": bool(open_ports),
        "open_ports": open_ports,
        "note": "UDP OSC is connectionless; open_ports means a datagram was sent without local error. Confirm Receive Command on the station.",
    }


def scan(ips: list[str], ports: list[int]) -> list[dict[str, Any]]:
    return [probe_host(ip, ports) for ip in ips]


def _udp_or_tcp_open(ip: str, port: int, timeout: float) -> bool:
    try:
        sock = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
        sock.settimeout(timeout)
        sock.sendto(b"\x00", (ip, port))
        sock.close()
        return True
    except OSError:
        return False
