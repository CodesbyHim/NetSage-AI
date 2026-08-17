"""
NetSage AI - Deterministic Network Rule Checker

This module performs deterministic checks for common Cisco-style
network configuration problems.

Checks implemented:
1. Duplicate IP addresses
2. Wrong subnet masks
3. Gateway mismatch
4. Interface down
5. Missing VLAN
6. Missing route
"""

from __future__ import annotations

import ipaddress
import re
from collections import Counter
from typing import Any


def check_duplicate_ips(text: str) -> list[dict]:
    """
    Detect possible duplicate host IP addresses.

    Only considers IP addresses assigned to interfaces/hosts.
    Generic addresses such as 0.0.0.0, broadcast addresses,
    network addresses, DNS server addresses, and repeated
    references in command output are not treated as duplicates.
    """

    findings = []

    # Look specifically for interface-style IP assignments.
    patterns = [
        r"(?:Internet address is|IP address|IP-Address)\s+"
        r"(\d{1,3}(?:\.\d{1,3}){3})",

        r"(?:interface|Interface)[^\n]*?"
        r"(?:ip address|IP-Address)\s+"
        r"(\d{1,3}(?:\.\d{1,3}){3})",
    ]

    ips = []

    for pattern in patterns:
        ips.extend(re.findall(pattern, text, re.IGNORECASE))

    counts = Counter(ips)

    ignored = {
        "0.0.0.0",
        "255.255.255.255",
    }

    for ip, count in counts.items():

        if ip in ignored:
            continue

        if count > 1:
            findings.append(
                {
                    "check": "duplicate_ip",
                    "status": "FAIL",
                    "message": (
                        f"Possible duplicate host/interface IP "
                        f"address {ip} detected."
                    ),
                    "evidence": ip,
                }
            )

    return findings


def check_wrong_masks(config: str) -> list[dict[str, Any]]:
    """
    Detect IPv4 addresses with invalid or non-canonical masks.

    Expected format:
        192.168.10.1 255.255.255.0
    """
    findings = []

    pattern = (
        r"\b((?:\d{1,3}\.){3}\d{1,3})\s+"
        r"((?:\d{1,3}\.){3}\d{1,3})\b"
    )

    for ip, mask in re.findall(pattern, config):
        try:
            ipaddress.IPv4Address(ip)
            network = ipaddress.IPv4Network(f"{ip}/{mask}", strict=False)

            # Verify the supplied mask is a valid contiguous IPv4 netmask.
            expected_mask = str(network.netmask)

            if mask != expected_mask:
                findings.append(
                    {
                        "check": "wrong_mask",
                        "status": "FAIL",
                        "message": (
                            f"Subnet mask {mask} is not a valid canonical "
                            f"mask for {ip}."
                        ),
                        "evidence": f"{ip} {mask}",
                    }
                )

        except ValueError:
            findings.append(
                {
                    "check": "wrong_mask",
                    "status": "FAIL",
                    "message": f"Invalid IPv4 address or mask: {ip} {mask}.",
                    "evidence": f"{ip} {mask}",
                }
            )

    return findings


def check_gateway_mismatch(
    host_ip: str,
    subnet_mask: str,
    gateway: str,
) -> list[dict[str, Any]]:
    """Check whether the default gateway belongs to the host's subnet."""
    findings = []

    try:
        network = ipaddress.IPv4Network(
            f"{host_ip}/{subnet_mask}",
            strict=False,
        )

        gateway_ip = ipaddress.IPv4Address(gateway)

        if gateway_ip not in network:
            findings.append(
                {
                    "check": "gateway_mismatch",
                    "status": "FAIL",
                    "message": (
                        f"Gateway {gateway} is outside the host subnet "
                        f"{network}."
                    ),
                    "evidence": (
                        f"Host={host_ip}, Mask={subnet_mask}, "
                        f"Gateway={gateway}"
                    ),
                }
            )

    except ValueError as exc:
        findings.append(
            {
                "check": "gateway_mismatch",
                "status": "FAIL",
                "message": f"Invalid host, mask, or gateway: {exc}",
                "evidence": (
                    f"Host={host_ip}, Mask={subnet_mask}, "
                    f"Gateway={gateway}"
                ),
            }
        )

    return findings


def check_interface_down(config: str) -> list[dict[str, Any]]:
    """Detect interfaces that are administratively down or down/down."""
    findings = []

    for line in config.splitlines():
        line = line.strip()

        if not line or line.startswith("Interface"):
            continue

        # Cisco "show ip interface brief" commonly uses:
        # Interface IP-Address OK? Method Status Protocol
        parts = line.split()

        if len(parts) < 6:
            continue

        interface = parts[0]
        ip = parts[1]
        ok = parts[2]
        method = parts[3]

        # The status can contain two words:
        # "administratively down"
        remaining = parts[4:]

        if remaining[:2] == ["administratively", "down"]:
            status = "administratively down"
            protocol = remaining[2] if len(remaining) > 2 else "unknown"

        else:
            status = remaining[0]
            protocol = remaining[1] if len(remaining) > 1 else "unknown"

        if status.lower() == "administratively down":
            findings.append(
                {
                    "check": "interface_down",
                    "status": "FAIL",
                    "message": f"{interface} is administratively down.",
                    "evidence": (
                        f"{interface} {ip} {ok} {method} "
                        f"{status} {protocol}"
                    ),
                }
            )

        elif (
            status.lower() == "down"
            or protocol.lower() == "down"
        ):
            findings.append(
                {
                    "check": "interface_down",
                    "status": "FAIL",
                    "message": (
                        f"{interface} has status={status}, "
                        f"protocol={protocol}."
                    ),
                    "evidence": (
                        f"{interface} {ip} {ok} {method} "
                        f"{status} {protocol}"
                    ),
                }
            )

    return findings


def check_missing_vlan(
    vlan_id: int,
    show_vlan_output: str,
) -> list[dict[str, Any]]:
    """Check whether a VLAN ID appears in show vlan brief output."""
    findings = []

    vlan_pattern = rf"(?m)^\s*{re.escape(str(vlan_id))}\s+"

    if not re.search(vlan_pattern, show_vlan_output):
        findings.append(
            {
                "check": "missing_vlan",
                "status": "FAIL",
                "message": f"VLAN {vlan_id} is not present.",
                "evidence": f"VLAN {vlan_id} not found in show vlan brief.",
            }
        )

    return findings


def check_missing_route(
    destination: str,
    show_ip_route_output: str,
) -> list[dict[str, Any]]:
    """
    Check whether a destination network appears in show ip route output.

    Example:
        destination = "192.168.20.0/24"
    """
    findings = []

    try:
        network = ipaddress.IPv4Network(destination, strict=False)
    except ValueError as exc:
        return [
            {
                "check": "missing_route",
                "status": "FAIL",
                "message": f"Invalid destination network: {exc}",
                "evidence": destination,
            }
        ]

    network_address = str(network.network_address)
    prefix = network.prefixlen

    route_pattern = rf"\b{re.escape(network_address)}/{prefix}\b"

    if not re.search(route_pattern, show_ip_route_output):
        findings.append(
            {
                "check": "missing_route",
                "status": "FAIL",
                "message": f"No route found for {destination}.",
                "evidence": (
                    f"{destination} not found in show ip route output."
                ),
            }
        )

    return findings


def run_all_checks(
    config: str = "",
    host_ip: str | None = None,
    subnet_mask: str | None = None,
    gateway: str | None = None,
    vlan_id: int | None = None,
    show_vlan_output: str = "",
    destination: str | None = None,
    show_ip_route_output: str = "",
) -> list[dict[str, Any]]:
    """Run all applicable deterministic checks."""

    findings: list[dict[str, Any]] = []

    if config:
        findings.extend(check_duplicate_ips(config))
        findings.extend(check_wrong_masks(config))
        findings.extend(check_interface_down(config))

    if host_ip and subnet_mask and gateway:
        findings.extend(
            check_gateway_mismatch(
                host_ip,
                subnet_mask,
                gateway,
            )
        )

    if vlan_id is not None and show_vlan_output:
        findings.extend(
            check_missing_vlan(
                vlan_id,
                show_vlan_output,
            )
        )

    if destination and show_ip_route_output:
        findings.extend(
            check_missing_route(
                destination,
                show_ip_route_output,
            )
        )

    return findings


if __name__ == "__main__":
    sample_config = """
    GigabitEthernet0/0  192.168.10.1  YES manual up up
    GigabitEthernet0/1  192.168.20.1  YES manual administratively down down
    """

    sample_vlan = """
    VLAN Name                             Status    Ports
    ---- -------------------------------- --------- -------------------------------
    1    default                          active    Fa0/1
    10   Users                            active    Fa0/2
    """

    sample_routes = """
    C    192.168.10.0/24 is directly connected, GigabitEthernet0/0
    """

    findings = run_all_checks(
        config=sample_config,
        host_ip="192.168.10.10",
        subnet_mask="255.255.255.0",
        gateway="192.168.20.1",
        vlan_id=20,
        show_vlan_output=sample_vlan,
        destination="192.168.20.0/24",
        show_ip_route_output=sample_routes,
    )

    for finding in findings:
        print(f"[{finding['status']}] {finding['check']}: {finding['message']}")