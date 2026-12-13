"""Verify the shipped rule export against a disposable Elastic Stack."""

import base64
import json
import os
import socket
import ssl
import sys
import time
from pathlib import Path
from urllib.error import HTTPError, URLError
from urllib.request import Request, urlopen

from samples import WEB, application_events, windows_events

ES = "https://es:9200"
KIBANA = "http://kibana:5601"
RULES = KIBANA + "/api/detection_engine/rules"
POLICY = Path("/policies/detections.ndjson")
INDICES = ["winlogbeat-bblab", "filebeat-bblab", "logs-bb.audit-bblab"]


def request(method, url, data=None, content_type="application/json"):
    """Access only the internal services using per-run credentials."""
    if not url.startswith((ES + "/", KIBANA + "/")):
        raise ValueError("Unexpected service URL")
    auth = ("elastic:" + os.environ["LAB_PASSWORD"]).encode()
    headers = {
        "Authorization": "Basic " + base64.b64encode(auth).decode(),
        "kbn-xsrf": "test",
        "Content-Type": content_type,
    }
    if data is not None and not isinstance(data, bytes):
        data = json.dumps(data).encode()
    req = Request(url, data=data, method=method, headers=headers)
    context = ssl.create_default_context(cafile="/lab.crt")
    with urlopen(req, timeout=30, context=context) as result:
        return json.load(result)


def wait_for(url, ready, seconds=240):
    """Retry startup errors and fail if the service never becomes ready."""
    end = time.monotonic() + seconds
    while True:
        try:
            result = request("GET", url)
            if ready(result):
                return result
        except (URLError, TimeoutError, ConnectionError):
            if time.monotonic() >= end:
                raise
        if time.monotonic() >= end:
            raise TimeoutError(url)
        time.sleep(3)


def bootstrap():
    """Initialize Kibana credentials and explicit ECS-compatible mappings."""
    wait_for(ES + "/_cluster/health", lambda r: r["status"] != "red")
    print("Elasticsearch", request("GET", ES + "/")["version"]["number"])
    request("POST", ES + "/_security/user/kibana_system/_password", {
        "password": os.environ["KIBANA_PASSWORD"],
    })
    request("PUT", ES + "/_index_template/bblab", {
        "index_patterns": INDICES, "priority": 700,
        "template": {
            "settings": {"number_of_replicas": 0},
            "mappings": {
                "properties": {
                    "@timestamp": {"type": "date"},
                    "event.category": {"type": "keyword"},
                    "http.response.status_code": {"type": "long"},
                },
                "dynamic_templates": [{"strings": {
                    "match_mapping_type": "string",
                    "mapping": {"type": "keyword"},
                }}],
            },
        },
    })
    for name in INDICES:
        request("PUT", ES + "/" + name, {})


def samples():
    """Yield the document ID, log fields and expected rule for each event."""
    for name, data, _, expected in application_events():
        yield name, {"bb": data}, expected
    for i, (channel, code, fields, _, expected) in enumerate(windows_events()):
        winlog = {"channel": channel}
        if fields:
            winlog["event_data"] = fields
        yield f"win-{i}", {"winlog": winlog, "event": {"code": code}}, expected
    cases = [
        ("/.env", 200, WEB), ("/.git/config", 299, WEB),
        ("/.env", 403, None), ("/.env", 300, None),
        ("/.git/config", 199, None), ("/about", 200, None),
    ]
    for i, (path, status, expected) in enumerate(cases):
        yield f"web-{i}", {
            "url": {"path": path},
            "http": {"response": {"status_code": status}},
        }, expected


def ingest():
    """Feed Logstash JSON lines and require all controls to reach the index."""
    records = list(samples())
    end = time.monotonic() + 120
    while True:
        try:
            connection = socket.create_connection(("logstash", 5050), 5)
            break
        except OSError:
            if time.monotonic() >= end:
                raise
            time.sleep(2)
    with connection:
        for name, fields, _ in records:
            fields.setdefault("event", {})["id"] = name
            connection.sendall((json.dumps(fields) + "\n").encode())
    target = ES + "/" + ",".join(INDICES)
    wait_for(target + "/_count", lambda r: r["count"] == len(records), 90)
    rows = request("GET", target + "/_search?size=100&_source=false")
    assert {row["_id"] for row in rows["hits"]["hits"]} == {
        name for name, _, _ in records
    }
    print(f"Logstash indexed all {len(records)} fixture IDs")
    return sorted((name, key) for name, _, key in records if key)


def import_rules(expected):
    """Import the exact NDJSON file with rules disabled and no connectors."""
    raw = POLICY.read_bytes()
    rules = [json.loads(line) for line in raw.splitlines()]
    ids = {row["rule_id"] for row in rules}
    assert ids == {key for _, key in expected}
    assert len(ids) == len(rules)
    assert all(not row["enabled"] and not row["actions"] for row in rules)
    form = (
        b'--bb-test\r\nContent-Disposition: form-data; name="file"; '
        b'filename="detections.ndjson"\r\n'
        b'Content-Type: application/x-ndjson\r\n\r\n'
        + raw + b"\r\n--bb-test--\r\n"
    )
    result = request("POST", RULES + "/_import", form,
                     "multipart/form-data; boundary=bb-test")
    if result.get("success_count") != len(ids) or result.get("errors"):
        raise ValueError(result)
    print(f"Kibana imported {len(ids)} rules")
    for key in sorted(ids):
        row = request("GET", RULES + "?rule_id=" + key)
        assert not row["enabled"] and not row["actions"]
        request("PATCH", RULES, {"rule_id": key, "enabled": True})
    return ids


def verify_alerts(expected, ids):
    """Compare every rule and ancestor ID, including unexpected matches."""
    end = time.monotonic() + 180
    url = ES + "/.alerts-security.alerts-default/_search"
    while True:
        result = request("POST", url + "?ignore_unavailable=true", {
            "size": 100,
            "_source": False,
            "fields": ["kibana.alert.rule.rule_id",
                       "kibana.alert.ancestors.id"],
        })
        actual = sorted(
            (hit["fields"]["kibana.alert.ancestors.id"][0],
             hit["fields"]["kibana.alert.rule.rule_id"][0])
            for hit in result["hits"]["hits"]
        )
        if actual == expected:
            print(f"Elastic Security matched {actual}")
            return
        if time.monotonic() > end or set(actual) - set(expected):
            for key in ids - {key for _, key in actual}:
                row = request("GET", RULES + "?rule_id=" + key)
                print(key, row.get("execution_summary"))
            raise AssertionError(f"Expected {expected}, received {actual}")
        time.sleep(5)


def verify():
    """Run the detection engine in a fresh default space."""
    info = wait_for(KIBANA + "/api/status",
                    lambda r: r["status"]["overall"]["level"] == "available")
    print("Kibana", info["version"]["number"])
    expected = ingest()
    ids = import_rules(expected)
    verify_alerts(expected, ids)


if __name__ == "__main__":
    try:
        {"bootstrap": bootstrap, "verify": verify}[sys.argv[1]]()
    except HTTPError as exc:
        print(exc.code, exc.read().decode(errors="replace")[:2000])
        raise
