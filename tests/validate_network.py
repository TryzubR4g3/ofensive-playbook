"""Replay inert HTTP records offline and check each per-flow verdict."""

import json
import re
import sys
from pathlib import Path

RULES = Path(__file__).resolve().parents[1] / "defensive/rules"
# Each expected number is the last three digits of the paired alert SIDs.
REQUESTS = [
    ("GET", "/.env?test=1", 1),
    ("GET", "/.environment", None),
    ("GET", "/.git/config", 2),
    ("GET", "/.git/configuration", None),
    ("GET", "/example/.git/HEAD", 4),
    ("GET", "/.git/index?test=1", 4),
    ("GET", "/.git/index.html", None),
    ("GET", "/example/data.sql", 5),
    ("GET", "/example/data.sql.gz?test=1", 5),
    ("GET", "/example/data.sqlite", None),
    ("GET", "/media/uploads/example.phtml", 6),
    ("GET", "/uploads/file.php?test=1", 6),
    ("GET", "/uploads/file.php.jpg", None),
    ("GET", "/page?name=/uploads/file.php", None),
    ("PUT", "/webdav/example.php", 7),
    ("GET", "/webdav/example.php", None),
    ("PUT", "/webdav/example.txt", None),
    ("POST", "/manager/html/upload?test=1", 8),
    ("POST", "/manager/html/uploads", None),
    ("GET", "/manager/html/upload", None),
    ("POST", "/v1.40/containers/create", 9),
    ("POST", "/containers/create", 9),
    ("GET", "/containers/create", None),
    ("POST", "/containers/createx", None),
    ("GET", "/login", None),
] + [("POST", "/login", None)] * 14 + [("POST", "/login", 3)]
FIRST_PORT = 40100


def capture(directory):
    """Write a deterministic PCAP. There is no live transport or body data."""
    from scapy.layers.inet import IP, TCP
    from scapy.layers.l2 import Ether
    from scapy.utils import wrpcap

    client, server = "192.0.2.10", "10.0.0.10"
    frames = []
    for port, (method, path, _) in enumerate(REQUESTS, FIRST_PORT):
        request = (f"{method} {path} HTTP/1.1\r\nHost: lab.invalid\r\n"
                   "Content-Length: 0\r\nConnection: close\r\n\r\n").encode()
        response = b"HTTP/1.1 403 Forbidden\r\nContent-Length: 0\r\n\r\n"
        end = 101 + len(request)
        exchange = [
            (True, "S", 100, 0, b""),
            (False, "SA", 500, 101, b""),
            (True, "A", 101, 501, b""),
            (True, "PA", 101, 501, request),
            (False, "PA", 501, end, response),
            (True, "A", end, 501 + len(response), b""),
        ]
        for outbound, flags, seq, ack, payload in exchange:
            src, dst = (client, server) if outbound else (server, client)
            sport, dport = (port, 80) if outbound else (80, port)
            tcp = TCP(sport=sport, dport=dport, flags=flags, seq=seq, ack=ack)
            eth = Ether(src="02:00:00:00:00:01", dst="02:00:00:00:00:02")
            frame = eth / IP(src=src, dst=dst) / tcp / payload
            frame.time = 1700000000 + len(frames) * .01
            frames.append(frame)
    wrpcap(str(directory / "lab.pcap"), frames)


def alerts(log, engine):
    """Read native JSON logs and associate custom rule IDs with requests."""
    for line in log.read_text(encoding="utf-8").splitlines():
        if not line.strip().startswith("{"):
            continue
        row = json.loads(line)
        if engine == "snort":
            gid, sid, _ = row["rule"].split(":")
            if gid == "1":
                yield int(row["src_ap"].split(":")[-1]), int(sid)
        elif row["event_type"] == "alert":
            if engine == "inline":
                assert row["alert"]["action"] == "blocked", row
            yield row["src_port"], row["alert"]["signature_id"]


def check(directory, engine):
    """Require every shipped signature to match only its expected flows."""
    base = {"snort": 9902000, "suricata": 9901000, "inline": 9901010}[engine]
    policy = (RULES / "suricata/inline-opt-in.rules" if engine == "inline"
              else RULES / engine / "monitor.rules")
    sids = {int(s) for s in re.findall(r"sid:(\d+);", policy.read_text())}
    expected = [(port, base + tag)
                for port, (_, _, tag) in enumerate(REQUESTS, FIRST_PORT)
                if tag and (engine != "inline" or tag in {1, 2})]
    assert sids == {sid for _, sid in expected}
    log = (directory / "snort.json" if engine == "snort"
           else directory / engine / "eve.json")
    actual = sorted(alerts(log, engine))
    assert actual == expected, (engine, actual, expected)
    print(f"{engine}: {len(sids)} rules, {len(REQUESTS)} flows, "
          f"{len(actual)} matches {actual}")


if __name__ == "__main__":
    folder = Path(sys.argv[1])
    if sys.argv[2] == "capture":
        capture(folder)
    else:
        check(folder, sys.argv[2])
