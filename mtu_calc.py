#!/usr/bin/env python3
"""MTU / MSS calculator for tunnels (WireGuard, OpenVPN, GRE, IPsec).

Given a path MTU and a tunnel overhead, work out the effective inner MTU,
the TCP MSS for IPv4/IPv6, how many packets a payload needs, and whether
a given packet size would fragment. Zero dependencies.
"""
import argparse
import math
import sys

# Tunnel overhead in bytes (outer IP + transport + tunnel headers + auth tag).
# Values are the commonly cited worst-case figures; override with --overhead.
PRESETS = {
    "none": 0,
    "wireguard-ipv4": 60,   # 20 IP + 8 UDP + 32 WG header/tag
    "wireguard-ipv6": 80,   # 40 IP + 8 UDP + 32 WG header/tag
    "openvpn-udp": 69,      # approx, varies with cipher/auth
    "gre-ipv4": 24,         # 20 IP + 4 GRE
    "ipsec-esp": 73,        # approx tunnel mode, varies
    "vxlan": 50,            # 14 Eth + 20 IP + 8 UDP + 8 VXLAN
    "pppoe": 8,
}

IPV4_HEADER = 20
IPV6_HEADER = 40
TCP_HEADER = 20
UDP_HEADER = 8


def effective_mtu(path_mtu: int, overhead: int) -> int:
    mtu = path_mtu - overhead
    if mtu <= 0:
        raise ValueError("overhead is larger than the path MTU")
    return mtu


def tcp_mss(mtu: int, ip_version: int) -> int:
    header = IPV4_HEADER if ip_version == 4 else IPV6_HEADER
    return mtu - header - TCP_HEADER


def packets_for(payload_bytes: int, mtu: int, ip_version: int = 4) -> int:
    """Packets needed to carry payload_bytes of TCP data at this MTU."""
    mss = tcp_mss(mtu, ip_version)
    if mss <= 0:
        raise ValueError("MTU too small for TCP")
    return math.ceil(payload_bytes / mss)


def wire_bytes(payload_bytes: int, mtu: int, overhead: int, ip_version: int = 4) -> int:
    """Total bytes on the wire: payload + per-packet IP/TCP + tunnel overhead."""
    n = packets_for(payload_bytes, mtu, ip_version)
    header = IPV4_HEADER if ip_version == 4 else IPV6_HEADER
    return payload_bytes + n * (header + TCP_HEADER + overhead)


def would_fragment(packet_size: int, mtu: int) -> bool:
    return packet_size > mtu


def main(argv=None) -> int:
    p = argparse.ArgumentParser(description="MTU/MSS calculator for VPN tunnels")
    p.add_argument("--mtu", type=int, default=1500, help="path MTU (default 1500)")
    p.add_argument("--preset", choices=sorted(PRESETS), default="wireguard-ipv4",
                   help="tunnel overhead preset (default wireguard-ipv4)")
    p.add_argument("--overhead", type=int, default=None,
                   help="override overhead bytes (wins over --preset)")
    p.add_argument("--payload", type=int, default=None,
                   help="also compute packets/wire bytes for this many payload bytes")
    p.add_argument("--packet", type=int, default=None,
                   help="also check whether a packet of this size fragments")
    args = p.parse_args(argv)

    overhead = args.overhead if args.overhead is not None else PRESETS[args.preset]
    if args.mtu <= 0 or overhead < 0:
        print("error: --mtu must be positive and overhead non-negative", file=sys.stderr)
        return 2
    try:
        mtu = effective_mtu(args.mtu, overhead)
    except ValueError as e:
        print(f"error: {e}", file=sys.stderr)
        return 2

    print(f"path MTU        : {args.mtu}")
    print(f"tunnel overhead : {overhead} bytes ({args.preset if args.overhead is None else 'custom'})")
    print(f"effective MTU   : {mtu}")
    print(f"TCP MSS (IPv4)  : {tcp_mss(mtu, 4)}")
    print(f"TCP MSS (IPv6)  : {tcp_mss(mtu, 6)}")
    print(f"UDP payload v4  : {mtu - IPV4_HEADER - UDP_HEADER}")
    print(f"UDP payload v6  : {mtu - IPV6_HEADER - UDP_HEADER}")

    if args.payload is not None:
        if args.payload < 0:
            print("error: --payload must be non-negative", file=sys.stderr)
            return 2
        for ver in (4, 6):
            n = packets_for(args.payload, mtu, ver) if args.payload else 0
            wire = wire_bytes(args.payload, mtu, overhead, ver) if args.payload else 0
            pct = (wire - args.payload) / args.payload * 100 if args.payload else 0.0
            print(f"payload {args.payload} B over IPv{ver}: {n} packets, "
                  f"{wire} B on wire (+{pct:.2f}% overhead)")

    if args.packet is not None:
        frag = would_fragment(args.packet, mtu)
        print(f"packet {args.packet} B: {'FRAGMENTS' if frag else 'fits'} "
              f"(effective MTU {mtu})")
    return 0


if __name__ == "__main__":
    sys.exit(main())
