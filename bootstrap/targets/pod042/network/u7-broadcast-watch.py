#!/usr/bin/env python3
"""Watch YoRHa for the UniFi U7 broadcast/multicast drop and capture live AP state.

On U7 Pro Max firmware, a client can stop receiving broadcast ARP and multicast
traffic while remaining fully reachable via unicast. AP syslogs look normal
throughout the fault, so diagnosing it requires live bridge/VAP packet captures
and driver state while the failure is active.

Each run probes from pod042's isolated `probe` namespace on `yorha`:
1. Send a broadcast ARP first so healthy ticks avoid warming the client or AP
   with unicast traffic ahead of the broadcast check.
2. Only if broadcast ARP times out, send a unicast ARP to the client's MAC.
3. Increment a persistent streak only when broadcast fails while unicast
   succeeds. After 3 consecutive ticks (and outside cooldown), SSH to the
   serving U7 AP via thurstonsand's SSH aliases, capture `br0.20` and the
   client's VAP while sending a short probe burst, collect bridge/driver/log
   state, and save a bounded bundle.
"""

from __future__ import annotations

import argparse
from dataclasses import asdict, dataclass
import fcntl
import json
from pathlib import Path
import re
import select
import shutil
import socket
import struct
import subprocess
import sys
import time
from typing import Any, Literal, cast

NAMESPACE = "probe"
INTERFACE = "yorha"
TARGET_MAC = "e2:fb:bc:d5:7f:79"
DEFAULT_TARGET_IP = "10.10.20.196"
AP_HOSTS = ("u7-pro-max", "u7-pro-max-central")
SSH_USER = "thurstonsand"
STATE_FILE = Path("/var/lib/u7-broadcast-watch/state.json")
CAPTURE_ROOT = Path("/var/log/u7-broadcast-watch")

FAILURE_THRESHOLD = 3
CAPTURE_COOLDOWN_SECONDS = 1800
IP_REFRESH_INTERVAL_SECONDS = 1800
MAX_CAPTURES = 20

ETH_P_ARP = 0x0806
SIOCGIFADDR = 0x8915
SIOCGIFHWADDR = 0x8927
BROADCAST_MAC = "ff:ff:ff:ff:ff:ff"
MULTICAST_GROUP = "224.0.0.167"
MULTICAST_PROBE_PORT = 53318
VAP_RE = re.compile(r"^wifi\d+ap\d+$")

Decision = Literal["healthy", "unreachable", "degraded", "cooldown", "capture"]


@dataclass
class WatchState:
    target_ip: str = DEFAULT_TARGET_IP
    consecutive_failures: int = 0
    last_seen_ts: float | None = None
    last_capture_ts: float | None = None
    last_ip_refresh_ts: float | None = None


@dataclass(frozen=True)
class ProbeResult:
    ok: bool
    rtt_ms: float | None = None
    responder_mac: str | None = None


def parse_mac(mac: str) -> bytes:
    parts = mac.split(":")
    if len(parts) != 6:
        raise ValueError(f"invalid MAC address: {mac!r}")
    return bytes(int(part, 16) for part in parts)


def format_mac(raw: bytes) -> str:
    return ":".join(f"{byte:02x}" for byte in raw)


def interface_identity(iface: str) -> tuple[str, bytes]:
    encoded = struct.pack("256s", iface.encode("ascii")[:15])
    with socket.socket(socket.AF_INET, socket.SOCK_DGRAM) as sock:
        addr_res = fcntl.ioctl(sock.fileno(), SIOCGIFADDR, encoded)
        mac_res = fcntl.ioctl(sock.fileno(), SIOCGIFHWADDR, encoded)
    ip_addr = socket.inet_ntoa(addr_res[20:24])
    mac_bytes = mac_res[18:24]
    return ip_addr, mac_bytes


def build_arp_request(
    src_mac: bytes, src_ip: str, dst_mac: bytes, target_ip: str
) -> bytes:
    eth_header = struct.pack("!6s6sH", dst_mac, src_mac, ETH_P_ARP)
    arp_payload = struct.pack(
        "!HHBBH6s4s6s4s",
        1,  # Ethernet
        0x0800,  # IPv4
        6,
        4,
        1,  # ARP request
        src_mac,
        socket.inet_aton(src_ip),
        b"\x00" * 6,
        socket.inet_aton(target_ip),
    )
    return eth_header + arp_payload


def send_arp_probe(
    iface: str,
    target_ip: str,
    target_mac: str,
    *,
    broadcast: bool,
    attempts: int = 2,
    timeout: float = 1.0,
) -> ProbeResult:
    src_ip, src_mac = interface_identity(iface)
    dst_mac = parse_mac(BROADCAST_MAC if broadcast else target_mac)
    expected_mac = target_mac.lower()
    expected_sender_ip = socket.inet_aton(target_ip)
    expected_target_ip = socket.inet_aton(src_ip)
    frame = build_arp_request(src_mac, src_ip, dst_mac, target_ip)

    with socket.socket(
        socket.AF_PACKET, socket.SOCK_RAW, socket.htons(ETH_P_ARP)
    ) as sock:
        sock.bind((iface, 0))
        sock.setblocking(False)
        for _ in range(attempts):
            started = time.monotonic()
            sock.send(frame)
            deadline = started + timeout
            while True:
                remaining = deadline - time.monotonic()
                if remaining <= 0:
                    break
                ready, _, _ = select.select([sock], [], [], remaining)
                if not ready:
                    break
                packet = sock.recv(2048)
                if len(packet) < 42:
                    continue
                eth_type = struct.unpack("!H", packet[12:14])[0]
                if eth_type != ETH_P_ARP:
                    continue
                op, sha, spa, _tha, tpa = struct.unpack("!H6s4s6s4s", packet[20:42])
                if op != 2 or spa != expected_sender_ip or tpa != expected_target_ip:
                    continue
                responder = format_mac(sha)
                if responder == expected_mac:
                    rtt_ms = round((time.monotonic() - started) * 1000.0, 2)
                    return ProbeResult(ok=True, rtt_ms=rtt_ms, responder_mac=responder)
    return ProbeResult(ok=False)


def send_multicast_probe(iface: str, count: int = 2) -> None:
    src_ip, _ = interface_identity(iface)
    with socket.socket(socket.AF_INET, socket.SOCK_DGRAM, socket.IPPROTO_UDP) as sock:
        sock.setsockopt(socket.IPPROTO_IP, socket.IP_MULTICAST_TTL, 1)
        sock.setsockopt(
            socket.IPPROTO_IP, socket.IP_MULTICAST_IF, socket.inet_aton(src_ip)
        )
        for idx in range(count):
            payload = f"u7-broadcast-watch:{idx}".encode("ascii")
            sock.sendto(payload, (MULTICAST_GROUP, MULTICAST_PROBE_PORT))
            time.sleep(0.3)


def evaluate_probe(
    state: WatchState,
    *,
    broadcast_ok: bool,
    unicast_ok: bool,
    now: float,
    threshold: int = FAILURE_THRESHOLD,
    cooldown: float = CAPTURE_COOLDOWN_SECONDS,
) -> tuple[Decision, WatchState]:
    updated = WatchState(**asdict(state))
    if broadcast_ok:
        updated.consecutive_failures = 0
        updated.last_seen_ts = now
        return "healthy", updated
    if not unicast_ok:
        updated.consecutive_failures = 0
        return "unreachable", updated

    updated.consecutive_failures += 1
    updated.last_seen_ts = now
    if updated.consecutive_failures < threshold:
        return "degraded", updated
    if updated.last_capture_ts is not None and now - updated.last_capture_ts < cooldown:
        return "cooldown", updated
    return "capture", updated


def load_state(path: Path) -> WatchState:
    if not path.exists():
        return WatchState()
    raw = cast(dict[str, Any], json.loads(path.read_text(encoding="utf-8")))
    return WatchState(**raw)


def save_state(path: Path, state: WatchState) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    tmp = path.with_suffix(".tmp")
    tmp.write_text(json.dumps(asdict(state), indent=2) + "\n", encoding="utf-8")
    tmp.replace(path)


def prune_captures(root: Path, max_captures: int = MAX_CAPTURES) -> None:
    if not root.exists():
        return
    dirs = sorted(entry for entry in root.iterdir() if entry.is_dir())
    for stale in dirs[:-max_captures] if max_captures > 0 else dirs:
        shutil.rmtree(stale, ignore_errors=True)


def scan_for_ip(target_mac: str) -> str | None:
    res = subprocess.run(
        [
            "ip",
            "netns",
            "exec",
            NAMESPACE,
            "/usr/sbin/arp-scan",
            f"--interface={INTERFACE}",
            "--retry=1",
            "--timeout=400",
            "--localnet",
        ],
        check=False,
        capture_output=True,
        text=True,
    )
    needle = target_mac.lower()
    for line in res.stdout.splitlines():
        parts = line.split()
        if len(parts) >= 2 and parts[1].lower() == needle:
            return parts[0]
    return None


def run_netns_probe(
    script_path: Path, target_ip: str, target_mac: str, mode: Literal["check", "burst"]
) -> dict[str, Any]:
    flag = "--probe-check" if mode == "check" else "--probe-burst"
    res = subprocess.run(
        [
            "ip",
            "netns",
            "exec",
            NAMESPACE,
            sys.executable,
            str(script_path),
            flag,
            "--target-ip",
            target_ip,
            "--target-mac",
            target_mac,
        ],
        check=True,
        stdout=subprocess.PIPE,
        text=True,
    )
    data: object = json.loads(res.stdout)
    if not isinstance(data, dict):
        raise RuntimeError(f"unexpected probe output: {res.stdout!r}")
    return cast(dict[str, Any], data)


def ssh_command(ap_host: str, remote_cmd: str) -> list[str]:
    return [
        "runuser",
        "-u",
        SSH_USER,
        "--",
        "ssh",
        "-o",
        "BatchMode=yes",
        "-o",
        "StrictHostKeyChecking=accept-new",
        "-o",
        "ConnectTimeout=5",
        ap_host,
        remote_cmd,
    ]


def run_ap_ssh(
    ap_host: str,
    remote_cmd: str,
    *,
    timeout: int = 30,
    check: bool = True,
) -> subprocess.CompletedProcess[str]:
    return subprocess.run(
        ssh_command(ap_host, remote_cmd),
        check=check,
        capture_output=True,
        text=True,
        timeout=timeout,
    )


def find_serving_ap(ap_hosts: tuple[str, ...], target_mac: str) -> tuple[str, str]:
    mac = target_mac.lower()
    # Bridge members under br0.20 carry a `.20` VLAN suffix (`wifi1ap6.20`),
    # whereas wlanconfig and cfg80211tool operate on the parent VAP (`wifi1ap6`).
    find_cmd = (
        "for p in /sys/class/net/br0.20/brif/wifi*; do "
        '[ -e "$p" ] || continue; '
        'b=$(basename "$p"); v=${b%%.*}; '
        f"if wlanconfig \"$v\" list sta 2>/dev/null | grep -qi '{mac}'; then "
        'printf "%s\\n" "$v"; exit 0; fi; '
        "done; exit 1"
    )
    for ap_host in ap_hosts:
        res = run_ap_ssh(ap_host, find_cmd, timeout=15, check=False)
        if res.returncode == 1:
            continue
        if res.returncode != 0:
            raise RuntimeError(
                f"SSH check on {ap_host} failed (rc={res.returncode}): {res.stderr.strip()}"
            )
        vap = res.stdout.strip().splitlines()[0] if res.stdout.strip() else ""
        if not VAP_RE.fullmatch(vap):
            raise RuntimeError(f"unexpected VAP name from {ap_host}: {vap!r}")
        return ap_host, vap
    raise RuntimeError(f"target {mac} not associated on any AP in {ap_hosts}")


def capture_ap_state(
    script_path: Path,
    capture_root: Path,
    ap_hosts: tuple[str, ...],
    target_ip: str,
    target_mac: str,
    reason: str,
    initial_probe: dict[str, Any],
) -> Path:
    ap_host, vap = find_serving_ap(ap_hosts, target_mac)
    prune_captures(capture_root, max_captures=MAX_CAPTURES - 1)

    stamp = time.strftime("%Y%m%dT%H%M%SZ", time.gmtime())
    bundle = capture_root / stamp
    bundle.mkdir(parents=True, exist_ok=True)
    (bundle / "initial-probe.json").write_text(
        json.dumps(initial_probe, indent=2) + "\n", encoding="utf-8"
    )

    mac = target_mac.lower()
    pcap_br = f"/tmp/u7watch-{stamp}-br0.20.pcap"
    pcap_vap = f"/tmp/u7watch-{stamp}-{vap}.pcap"
    bpf = f"arp or host {MULTICAST_GROUP} or ether host {mac}"
    tcpdump_cmd = (
        f"tcpdump -n -U -s 256 -i br0.20 -w '{pcap_br}' '{bpf}' >/dev/null 2>&1 & p1=$!; "
        f"tcpdump -n -U -s 256 -i '{vap}' -w '{pcap_vap}' '{bpf}' >/dev/null 2>&1 & p2=$!; "
        "sleep 0.5; echo ready; "
        "sleep 10; kill $p1 $p2 2>/dev/null || true; wait $p1 $p2 2>/dev/null || true"
    )

    burst_result: dict[str, Any] = {}
    try:
        cap_proc = subprocess.Popen(
            ssh_command(ap_host, tcpdump_cmd),
            stdout=subprocess.PIPE,
            stderr=subprocess.DEVNULL,
            text=True,
        )
        try:
            assert cap_proc.stdout is not None
            ready_line = cap_proc.stdout.readline().strip()
            if ready_line != "ready":
                raise RuntimeError(
                    f"remote tcpdump on {ap_host} did not signal ready (got {ready_line!r})"
                )
            burst_result = run_netns_probe(script_path, target_ip, target_mac, "burst")
        finally:
            cap_proc.wait(timeout=25)
        if cap_proc.returncode != 0:
            raise RuntimeError(
                f"remote tcpdump on {ap_host} exited with {cap_proc.returncode}"
            )
        (bundle / "probe-burst.json").write_text(
            json.dumps(burst_result, indent=2) + "\n", encoding="utf-8"
        )

        diag_cmd = (
            "echo '=== DATE ==='; date -u; "
            f"echo '=== WLANCONFIG {vap} ==='; wlanconfig '{vap}' list sta 2>&1; "
            "echo '=== BRCTL SHOW br0.20 ==='; brctl show br0.20 2>&1; "
            "echo '=== BRCTL SHOWMACS br0.20 ==='; brctl showmacs br0.20 2>&1; "
            f"echo '=== CFG80211TOOL {vap} ==='; "
            f"for f in get_proxyarp g_mcastenhance get_medropmcast get_dtim_period; do "
            f"cfg80211tool '{vap}' \"$f\" 2>&1; done; "
            "echo '=== IP LINK STATS ==='; "
            f"ip -s link show dev br0.20 2>&1; ip -s link show dev '{vap}' 2>&1; "
            "echo '=== ATHSTATS ==='; athstats 2>&1; "
            "echo '=== SYSLOG TAIL ==='; tail -n 200 /var/log/messages 2>&1"
        )
        diag = run_ap_ssh(ap_host, diag_cmd, timeout=25, check=True)
        (bundle / "ap-state.txt").write_text(
            diag.stdout + ("\n--- STDERR ---\n" + diag.stderr if diag.stderr else ""),
            encoding="utf-8",
        )

        for remote_pcap, local_name in (
            (pcap_br, "br0.20.pcap"),
            (pcap_vap, f"{vap}.pcap"),
        ):
            raw = subprocess.run(
                ssh_command(ap_host, f"cat '{remote_pcap}'"),
                check=True,
                capture_output=True,
                timeout=20,
            )
            (bundle / local_name).write_bytes(raw.stdout)
    finally:
        run_ap_ssh(ap_host, f"rm -f '{pcap_br}' '{pcap_vap}'", timeout=10, check=False)

    (bundle / "summary.txt").write_text(
        f"timestamp={stamp}\n"
        f"reason={reason}\n"
        f"target_ip={target_ip}\n"
        f"target_mac={target_mac}\n"
        f"serving_ap={ap_host}\n"
        f"vap={vap}\n"
        f"initial_probe={json.dumps(initial_probe)}\n"
        f"burst_probe={json.dumps(burst_result)}\n",
        encoding="utf-8",
    )
    return bundle


def handle_probe_check(target_ip: str, target_mac: str) -> int:
    bcast = send_arp_probe(INTERFACE, target_ip, target_mac, broadcast=True)
    if bcast.ok:
        payload = {"broadcast": asdict(bcast), "unicast": None}
    else:
        ucast = send_arp_probe(INTERFACE, target_ip, target_mac, broadcast=False)
        payload = {"broadcast": asdict(bcast), "unicast": asdict(ucast)}
    print(json.dumps(payload))
    return 0


def handle_probe_burst(target_ip: str, target_mac: str) -> int:
    bcast = send_arp_probe(
        INTERFACE, target_ip, target_mac, broadcast=True, attempts=2, timeout=0.8
    )
    time.sleep(0.4)
    ucast = send_arp_probe(
        INTERFACE, target_ip, target_mac, broadcast=False, attempts=2, timeout=0.8
    )
    time.sleep(0.4)
    send_multicast_probe(INTERFACE, count=2)
    print(json.dumps({"broadcast": asdict(bcast), "unicast": asdict(ucast)}))
    return 0


def parse_args(argv: list[str]) -> argparse.Namespace:
    parser = argparse.ArgumentParser(description=__doc__)
    mode = parser.add_mutually_exclusive_group()
    mode.add_argument("--probe-check", action="store_true")
    mode.add_argument("--probe-burst", action="store_true")
    parser.add_argument("--force-capture", action="store_true")
    parser.add_argument("--target-ip", default=None)
    parser.add_argument("--target-mac", default=TARGET_MAC)
    parser.add_argument("--ap-host", action="append", dest="ap_hosts", default=None)
    parser.add_argument("--state-file", type=Path, default=STATE_FILE)
    parser.add_argument("--capture-root", type=Path, default=CAPTURE_ROOT)
    return parser.parse_args(argv)


def main(argv: list[str] | None = None) -> int:
    args = parse_args(sys.argv[1:] if argv is None else argv)
    if args.probe_check:
        if not args.target_ip:
            raise SystemExit("--target-ip is required with --probe-check")
        return handle_probe_check(args.target_ip, args.target_mac)
    if args.probe_burst:
        if not args.target_ip:
            raise SystemExit("--target-ip is required with --probe-burst")
        return handle_probe_burst(args.target_ip, args.target_mac)

    script_path = Path(__file__).resolve()
    ap_hosts = tuple(args.ap_hosts) if args.ap_hosts else AP_HOSTS
    now = time.time()
    state = load_state(args.state_file)
    if args.target_ip:
        state.target_ip = args.target_ip

    probe = run_netns_probe(script_path, state.target_ip, args.target_mac, "check")
    broadcast_ok = bool(probe["broadcast"]["ok"])
    unicast_ok = bool(probe["unicast"]["ok"]) if probe["unicast"] is not None else False

    if not broadcast_ok and not unicast_ok:
        due = (
            state.last_ip_refresh_ts is None
            or now - state.last_ip_refresh_ts >= IP_REFRESH_INTERVAL_SECONDS
        )
        if due:
            state.last_ip_refresh_ts = now
            scanned_ip = scan_for_ip(args.target_mac)
            if scanned_ip and scanned_ip != state.target_ip:
                state.target_ip = scanned_ip
                probe = run_netns_probe(
                    script_path, state.target_ip, args.target_mac, "check"
                )
                broadcast_ok = bool(probe["broadcast"]["ok"])
                unicast_ok = (
                    bool(probe["unicast"]["ok"])
                    if probe["unicast"] is not None
                    else False
                )

    decision, updated = evaluate_probe(
        state, broadcast_ok=broadcast_ok, unicast_ok=unicast_ok, now=now
    )

    if args.force_capture or decision == "capture":
        reason = (
            "force-capture"
            if args.force_capture
            else f"broadcast_failed_unicast_ok_x{updated.consecutive_failures}"
        )
        bundle = capture_ap_state(
            script_path,
            args.capture_root,
            ap_hosts,
            updated.target_ip,
            args.target_mac,
            reason,
            probe,
        )
        if not args.force_capture:
            updated.last_capture_ts = now
            updated.consecutive_failures = 0
        save_state(args.state_file, updated)
        print(f"u7-broadcast-watch: {reason} -> {bundle}")
        return 0

    save_state(args.state_file, updated)
    print(
        f"u7-broadcast-watch: {decision} ip={updated.target_ip} "
        f"streak={updated.consecutive_failures}/{FAILURE_THRESHOLD} "
        f"probe={json.dumps(probe)}"
    )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
