"""Exercise native decoders in a disposable, offline Wazuh manager."""

import json
import socket
import time
from pathlib import Path
from xml.etree import ElementTree

from samples import application_events, windows_events

HOME = Path("/var/ossec")
QUEUE = HOME / "queue/sockets/queue"
ARCHIVE = HOME / "logs/archives/archives.json"
ALERTS = HOME / "logs/alerts/alerts.json"


def windows_message(channel, event, fields, number):
    """Model the EventChannel XML envelope produced by the Windows agent."""
    cleared = event == "1102"
    provider = "Eventlog" if cleared else "Security-Auditing"
    keywords = "0x4020000000000000" if cleared else "0x8020000000000000"
    data = "".join(
        f"<Data Name='{key}'>{value}</Data>" for key, value in fields.items()
    )
    xml = (
        # Match the single-quoted attributes produced by Windows EventChannel.
        "<Event xmlns='http://schemas.microsoft.com/win/2004/08/events/event'>"
        f"<System><Provider Name='Microsoft-Windows-{provider}'/>"
        f'<EventID>{event}</EventID><Version>0</Version>'
        f'<Level>{4 if cleared else 0}</Level>'
        f'<Keywords>{keywords}</Keywords>'
        f'<EventRecordID>{number}</EventRecordID>'
        f'<Channel>{channel}</Channel><Computer>lab-{number}</Computer>'
        '</System><EventData>'
        "<Data Name='SubjectUserName'>sample</Data>"
        f"{data}"
        '</EventData></Event>'
    )
    return "f:EventChannel:" + json.dumps({"Event": xml, "Message": "Test"})


def records(path):
    """Collect decoded fixture IDs and local alerts from one manager log."""
    seen, matched = set(), []
    if not path.exists():
        return seen, matched
    for line in path.read_text().splitlines(keepends=True):
        if not line.endswith("\n"):
            continue
        row = json.loads(line)
        data = row.get("data", {})
        system = data.get("win", {}).get("system", {})
        sample = system.get("computer") or data.get("bb", {}).get("sample")
        if sample:
            seen.add(sample)
            key = row.get("rule", {}).get("id", "")
            if key.startswith("1102"):
                matched.append((sample, key))
    return seen, sorted(matched)


def run():
    """Require every fixture to be decoded and the exact local alert set."""
    if not Path("/.dockerenv").exists() or not Path("/lab").is_dir():
        raise RuntimeError("Run only inside the isolated test container.")
    samples = {}
    for number, row in enumerate(windows_events()):
        channel, event, fields, expected, _ = row
        message = windows_message(channel, event, fields, number)
        samples[f"lab-{number}"] = message, expected
    for name, data, expected, _ in application_events():
        data["sample"] = name
        message = "1:audit:" + json.dumps({"bb": data})
        samples[name] = message, expected

    expected = sorted((k, v) for k, (_, v) in samples.items() if v)
    end = time.monotonic() + 60
    while not QUEUE.is_socket() and time.monotonic() < end:
        time.sleep(1)
    with socket.socket(socket.AF_UNIX, socket.SOCK_DGRAM) as sender:
        sender.settimeout(10)
        sender.connect(str(QUEUE))
        for message, _ in samples.values():
            sender.send(message.encode())

    while True:
        seen, archived = records(ARCHIVE)
        _, alerts = records(ALERTS)
        missing = samples.keys() - seen
        if not missing and alerts == archived == expected:
            break
        if time.monotonic() > end:
            if ARCHIVE.exists():
                for line in ARCHIVE.read_text().splitlines():
                    if "EventChannel" in line:
                        print(line[:1200])
            raise AssertionError(
                f"Undecoded: {sorted(missing)}. Missing alerts: "
                f"{set(expected) - set(alerts)}. Received: {alerts}. "
                f"Archived matches: {archived}"
            )
        time.sleep(1)
    print(f"Wazuh decoded {len(samples)} events. Matched {alerts}")


if __name__ == "__main__":
    run()
