# mtu-calc

MTU / MSS calculator for VPN tunnels. Given a path MTU and a tunnel
(WireGuard, OpenVPN, GRE, IPsec, VXLAN, PPPoE), it works out the effective
inner MTU, the TCP MSS for IPv4 and IPv6, the max UDP payload, how many
packets a payload needs and the wire overhead, and whether a given packet
size would fragment.

Zero-dependency Python CLI — handy when tuning a VPS tunnel and wondering
why large packets stall or fragment.

## Install

No dependencies. Python 3.8+.

```bash
git clone https://github.com/heyzcx/mtu-calc.git
cd mtu-calc
```

## Usage

```bash
# WireGuard over IPv4 on a normal 1500-byte path (default)
python3 mtu_calc.py

# WireGuard over IPv6, plus overhead for a 1 MB payload
python3 mtu_calc.py --preset wireguard-ipv6 --payload 1000000

# Custom overhead, check if a 1400-byte packet fragments
python3 mtu_calc.py --mtu 1500 --overhead 80 --packet 1400

# PPPoE line
python3 mtu_calc.py --mtu 1492 --preset pppoe
```

## Example

```text
$ python3 mtu_calc.py --preset wireguard-ipv4 --payload 1000000 --packet 1500
path MTU        : 1500
tunnel overhead : 60 bytes (wireguard-ipv4)
effective MTU   : 1440
TCP MSS (IPv4)  : 1400
TCP MSS (IPv6)  : 1380
UDP payload v4  : 1412
UDP payload v6  : 1392
payload 1000000 B over IPv4: 715 packets, 1071500 B on wire (+7.15% overhead)
payload 1000000 B over IPv6: 725 packets, 1087000 B on wire (+8.70% overhead)
packet 1500 B: FRAGMENTS (effective MTU 1440)
```

Preset overheads are the commonly cited worst-case figures; real overhead
varies with cipher/auth options, so use `--overhead` when you know yours.

## License

MIT
