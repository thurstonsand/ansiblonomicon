#!/usr/bin/env python3
"""Verify pod042's live physical network contract."""

import json
from pathlib import Path
import socket
import subprocess
from typing import Any, cast

import probe

INTERFACE = "enp5s0"
MAC = "a0:36:bc:28:37:41"
ADDRESS = "10.10.10.42"
GATEWAY = "10.10.10.1"
TAILSCALE_ADDRESS = "100.64.249.18"
TAILSCALE_DNS_NAME = "pod042.tail5f024.ts.net."
TAILSCALE_TAGS = ["tag:pod042"]
UPSTREAM_RESOLVER = Path("/run/systemd/resolve/resolv.conf")


def output(*command: str) -> str:
    return subprocess.run(command, check=True, capture_output=True, text=True).stdout


def verify(
    links: list[dict[str, Any]],
    addresses: list[dict[str, Any]],
    routes: list[dict[str, Any]],
    resolver: str,
    ipv4_forwarding: str,
    ipv6_forwarding: str,
    ethernet: str,
    rings: str,
    forward_policies: dict[str, str],
) -> list[str]:
    errors: list[str] = []
    links_by_name = {str(link["ifname"]): link for link in links}
    physical = links_by_name.get(INTERFACE)
    if physical is None:
        return [f"missing physical interface {INTERFACE}"]
    if physical.get("address") != MAC:
        errors.append(f"{INTERFACE} does not have expected MAC {MAC}")
    if physical.get("mtu") != 1500:
        errors.append(f"{INTERFACE} MTU is not 1500")
    if physical.get("operstate") != "UP":
        errors.append(f"{INTERFACE} link is not up")
    if physical.get("master") is not None:
        errors.append(f"{INTERFACE} must not be enslaved to a host bridge")
    if "br0" in links_by_name:
        errors.append(
            "host bridge br0 exists; containers must attach to the physical NIC"
        )

    addresses_by_name = {str(interface["ifname"]): interface for interface in addresses}
    physical_addresses = cast(
        list[dict[str, Any]],
        addresses_by_name.get(INTERFACE, {}).get("addr_info", []),
    )
    ipv4 = [
        address for address in physical_addresses if address.get("family") == "inet"
    ]
    if len(ipv4) != 1 or ipv4[0].get("local") != ADDRESS:
        errors.append(f"{INTERFACE} does not have sole IPv4 address {ADDRESS}")
    elif not ipv4[0].get("dynamic", False):
        errors.append(f"{INTERFACE} IPv4 address is not DHCP-managed")
    global_ipv6 = [
        address
        for address in physical_addresses
        if address.get("family") == "inet6" and address.get("scope") == "global"
    ]
    if global_ipv6:
        errors.append(f"{INTERFACE} has unexpected routed IPv6")
    wifi_addresses = cast(
        list[dict[str, Any]],
        addresses_by_name.get("wlo1", {}).get("addr_info", []),
    )
    if wifi_addresses:
        errors.append("wlo1 must not have an address")

    defaults = [route for route in routes if route.get("dst") == "default"]
    if len(defaults) != 1:
        errors.append("expected exactly one default route")
    elif defaults[0].get("dev") != INTERFACE or defaults[0].get("gateway") != GATEWAY:
        errors.append(f"default route must use {GATEWAY} through {INTERFACE}")
    if not any(
        line.strip() == f"nameserver {GATEWAY}" for line in resolver.splitlines()
    ):
        errors.append(f"resolver does not use {GATEWAY}")
    if ipv4_forwarding.strip() != "1":
        errors.append("IPv4 forwarding is not enabled")
    if ipv6_forwarding.strip() != "0":
        errors.append("IPv6 forwarding must remain disabled")
    for family, policy in sorted(forward_policies.items()):
        if policy != "DROP":
            errors.append(f"{family} FORWARD policy is {policy}, not DROP")
    if "Speed: 2500Mb/s" not in ethernet:
        errors.append(f"{INTERFACE} did not negotiate 2.5 Gb/s")
    if "Link detected: yes" not in ethernet:
        errors.append(f"{INTERFACE} has no carrier")
    if "Wake-on: g" not in ethernet:
        errors.append(f"{INTERFACE} magic-packet wake is not enabled")
    current_rings = rings.partition("Current hardware settings:")[2]
    if not any(
        line.startswith("RX:") and line.partition(":")[2].strip() == "4096"
        for line in current_rings.splitlines()
    ):
        errors.append(f"{INTERFACE} RX ring is not 4096 entries")
    return errors


def verify_probe(
    legs: list[dict[str, Any]],
    routes: list[dict[str, Any]],
    forwarding: str,
    root_addresses: list[dict[str, Any]],
) -> list[str]:
    """The client VLANs must terminate in the namespace and nowhere else."""
    errors: list[str] = []
    addresses_by_name = {str(leg["ifname"]): leg for leg in legs}
    for leg in probe.LEGS:
        configured = addresses_by_name.get(leg.name)
        if configured is None:
            errors.append(f"probe namespace is missing the {leg.name} leg")
            continue
        held = [
            f"{entry.get('local')}/{entry.get('prefixlen')}"
            for entry in cast(list[dict[str, Any]], configured.get("addr_info", []))
            if entry.get("family") == "inet"
        ]
        if held != [leg.address]:
            errors.append(f"probe leg {leg.name} does not hold {leg.address}")

    if any(route.get("dst") == "default" for route in routes):
        errors.append("probe namespace must not have a default route")
    if forwarding.strip() != "0":
        errors.append("probe namespace must not forward")

    parents = {leg.parent for leg in probe.LEGS}
    for interface in root_addresses:
        name = str(interface.get("ifname"))
        addresses = cast(list[dict[str, Any]], interface.get("addr_info", []))
        if name in parents and addresses:
            errors.append(f"{name} must stay addressless in the root namespace")
        if name in parents:
            continue
        for entry in addresses:
            local = str(entry.get("local", ""))
            if any(local.startswith(f"10.10.{vlan}.") for vlan in (20, 30, 40, 50)):
                errors.append(f"{name} holds client VLAN address {local} in root")
    return errors


def forward_policy(binary: str) -> str:
    for line in output(binary, "--list-rules").splitlines():
        if line.startswith("-P FORWARD "):
            return line.split()[-1]
    return "unset"


def verify_tailscale(status: dict[str, Any], preferences: dict[str, Any]) -> list[str]:
    errors: list[str] = []
    self = cast(dict[str, Any], status.get("Self", {}))
    if status.get("BackendState") != "Running" or self.get("Online") is not True:
        errors.append("Tailscale is not online")
    if self.get("DNSName") != TAILSCALE_DNS_NAME:
        errors.append("Tailscale node name is not pod042")
    addresses = cast(list[object], self.get("TailscaleIPs", []))
    if TAILSCALE_ADDRESS not in addresses:
        errors.append(f"Tailscale IPv4 address is not {TAILSCALE_ADDRESS}")
    if preferences.get("CorpDNS") is not False:
        errors.append("Tailscale DNS acceptance must remain disabled")
    if preferences.get("RouteAll") is not False:
        errors.append("Tailscale route acceptance must remain disabled")
    if preferences.get("AdvertiseRoutes"):
        errors.append("Tailscale must not advertise routes")
    if preferences.get("AdvertiseTags") != TAILSCALE_TAGS:
        errors.append(f"Tailscale must advertise only {', '.join(TAILSCALE_TAGS)}")
    if preferences.get("ExitNodeID") or preferences.get("ExitNodeIP"):
        errors.append("Tailscale must not use an exit node")
    if preferences.get("RunSSH") is not True:
        errors.append("Tailscale SSH must be enabled")
    try:
        resolved = {
            info[4][0]
            for info in socket.getaddrinfo(
                TAILSCALE_DNS_NAME.rstrip("."), None, socket.AF_INET
            )
        }
    except OSError as error:
        errors.append(
            f"Tailscale MagicDNS name {TAILSCALE_DNS_NAME} failed to resolve: {error}"
        )
    else:
        if TAILSCALE_ADDRESS not in resolved:
            errors.append(
                f"Tailscale MagicDNS name {TAILSCALE_DNS_NAME} resolved to "
                f"{sorted(resolved)}, not {TAILSCALE_ADDRESS}"
            )
    return errors


def main() -> int:
    errors = verify(
        json.loads(output("/usr/sbin/ip", "-json", "link", "show")),
        json.loads(output("/usr/sbin/ip", "-json", "address", "show")),
        json.loads(output("/usr/sbin/ip", "-json", "route", "show", "table", "main")),
        UPSTREAM_RESOLVER.read_text(),
        output("/usr/sbin/sysctl", "-n", "net.ipv4.ip_forward"),
        output("/usr/sbin/sysctl", "-n", "net.ipv6.conf.all.forwarding"),
        output("/usr/sbin/ethtool", INTERFACE),
        output("/usr/sbin/ethtool", "-g", INTERFACE),
        {
            "IPv4": forward_policy("/usr/sbin/iptables"),
            "IPv6": forward_policy("/usr/sbin/ip6tables"),
        },
    )
    errors.extend(
        verify_probe(
            json.loads(
                output(
                    "/usr/sbin/ip", "-n", probe.NAMESPACE, "-json", "address", "show"
                )
            ),
            json.loads(
                output("/usr/sbin/ip", "-n", probe.NAMESPACE, "-json", "route", "show")
            ),
            output(
                "/usr/sbin/ip",
                "netns",
                "exec",
                probe.NAMESPACE,
                "/usr/sbin/sysctl",
                "-n",
                "net.ipv4.ip_forward",
            ),
            json.loads(output("/usr/sbin/ip", "-json", "address", "show")),
        )
    )
    errors.extend(
        verify_tailscale(
            json.loads(output("/usr/bin/tailscale", "status", "--json")),
            json.loads(output("/usr/bin/tailscale", "debug", "prefs")),
        )
    )
    if errors:
        for error in errors:
            print(f"FAIL  {error}")
        return 1
    print(
        f"PASS  {INTERFACE} {ADDRESS} via {GATEWAY}, "
        "2.5 Gb/s, MTU 1500, RX ring 4096, WOL and Tailscale enabled, "
        "routing default-denied, "
        f"{len(probe.LEGS)} client VLANs observed from the probe namespace"
    )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
