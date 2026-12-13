"""Check rule inventory, offline selectors and defensive CLI filters."""

import json
import re
import unittest
from collections import Counter
from uuid import UUID
from xml.etree import ElementTree

from brain_core import ROOT, web_rules
from brain_core.detections import load_detections
from brain_core.export import check_site, export_site
from tests.siem.samples import application_events, windows_events
from tests.support import CommandTestCase, temporary_workspace


class DetectionTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.rules = load_detections(ROOT)

    def test_inventory_and_modes(self):
        self.assertEqual(Counter(rule.engine for rule in self.rules), {
            "snort": 9, "suricata": 11, "sigma": 8, "wazuh": 12,
            "elastic": 13, "yara": 7,
        })
        for rule in self.rules:
            if rule.mode == "drop":
                self.assertTrue(rule.source.endswith("inline-opt-in.rules"))

    def test_duplicate_ids_and_enabled_imports_are_rejected(self):
        with temporary_workspace() as root:
            directory = root / "defensive" / "rules" / "elastic"
            directory.mkdir(parents=True)
            file = directory / "policy.ndjson"
            rule = next(r for r in self.rules if r.engine == "elastic")
            file.write_text((rule.code + "\n") * 2, encoding="utf-8")
            with self.assertRaisesRegex(ValueError, "duplicate rule ID"):
                load_detections(root)
            record = json.loads(rule.code)
            record["enabled"] = True
            file.write_text(json.dumps(record), encoding="utf-8")
            with self.assertRaisesRegex(ValueError, "disabled"):
                load_detections(root)

    def test_case_links_cover_the_expected_rules(self):
        source = ROOT / "defensive/rules/host-cases.md"
        pages = {web_rules.HOST_GUIDE: {"text": source.read_text("utf-8")}}
        matches = [rule for rule in self.rules if web_rules.has_host_case(
            rule.identifier, pages
        )]
        self.assertEqual(Counter(rule.engine for rule in matches), {
            "snort": 6, "suricata": 6, "sigma": 6, "wazuh": 3,
            "elastic": 3, "yara": 5,
        })
        ids = {rule.identifier.partition("-")[0] for rule in matches}
        self.assertEqual(len(ids), len(matches))

    def test_windows_field_conditions_on_synthetic_events(self):
        # Exercise only the shared regular expression subset. Wazuh
        # parent selection and decoding still require manager validation.
        for channel, event, data, expected, _ in windows_events():
            fields = {
                "win.system.eventID": event,
                "win.system.channel": channel,
            }
            for key, value in data.items():
                fields["win.eventdata." + key[0].lower() + key[1:]] = value
            matched = []
            for rule in self.rules:
                if rule.engine != "wazuh" or not rule.source.endswith(
                        "-security.xml"):
                    continue
                node = ElementTree.fromstring(rule.code)
                if all(re.search(field.text, fields.get(field.get("name"), ""))
                       for field in node.findall("field")):
                    matched.append(rule.identifier)
            self.assertEqual(matched, [expected] if expected else [])

    def test_application_selectors(self):
        nodes = [ElementTree.fromstring(rule.code) for rule in self.rules
                 if rule.source.endswith("application-audit.xml")]
        for name, event, expected, _ in application_events():
            fields = {f"bb.{key}": value for key, value in event.items()}
            matches = [
                node.get("id") for node in nodes
                if all(re.search(field.text, fields.get(field.get("name"), ""))
                       for field in node.findall("field"))
            ]
            self.assertEqual(matches, [expected] if expected else [], name)

    def test_snort_path_patterns_on_synthetic_paths(self):
        examples = {
            "9902001": ("/.env", "/.environment"),
            "9902002": ("/.git/config", "/.git/configuration"),
            "9902003": ("/login", "/login/help"),
            "9902004": ("/.git/HEAD", "/.git/HEAD.txt"),
            "9902005": ("/data/test.sql", "/data/test.sqlite"),
            "9902006": ("/uploads/test.php", "/uploads/test.php.jpg"),
            "9902007": ("/webdav/test.php", "/webdav/test.jpg"),
            "9902008": ("/manager/html/upload", "/manager/html/uploads"),
            "9902009": ("/v1.40/containers/create", "/containers/createx"),
        }
        for rule in self.rules:
            if rule.engine != "snort":
                continue
            self.assertEqual(rule.mode, "alert")
            uri = rule.code.split("http_uri:path;")[1]
            pattern = re.search(r'pcre:"/(.*)/i?";', uri)[1]
            positive, negative = examples[rule.identifier]
            self.assertRegex(positive, pattern)
            self.assertNotRegex(negative, pattern)

    def test_elastic_import_contract(self):
        for rule in self.rules:
            if rule.engine != "elastic":
                continue
            row = json.loads(rule.code)
            self.assertEqual(str(UUID(row["rule_id"])), row["rule_id"])
            self.assertIs(row["enabled"], False)
            self.assertEqual(row["actions"], [])
            self.assertEqual(row["interval"], "5m")
            self.assertEqual(row["from"], "now-6m")
            if row["type"] == "eql":
                self.assertEqual(row["language"], "eql")
                self.assertIn(
                    "winlog.event_data.ServiceFileName", row["query"]
                )
                self.assertIn(r"*\\Windows\\Temp\\*", row["query"])
            else:
                self.assertEqual(row["language"], "kuery")
                self.assertEqual(row["type"], "query")

    def test_export_preserves_original_policy_bytes(self):
        with temporary_workspace() as root:
            rule = next(r for r in self.rules if r.identifier == "110201")
            path = root / rule.source
            path.parent.mkdir(parents=True)
            raw = (ROOT / rule.source).read_bytes()
            path.write_bytes(raw)
            out = root / "dist"
            export_site(root, out)
            self.assertEqual((out / rule.source).read_bytes(), raw)
            self.assertEqual(check_site(out), [])
            listing = out / "defensive/rules/index.html"
            self.assertIn("110201.html", listing.read_text(encoding="utf-8"))


class DetectionCommandTests(CommandTestCase):
    def test_filters_and_unknown_id(self):
        result = self.invoke("defense", "rules", "4697", "--engine", "wazuh",
                             "--json")
        self.assertEqual([r["id"] for r in json.loads(result)], ["110202"])
        result = self.invoke("defense", "rules", "--engine", "ELK", "--json")
        self.assertEqual(len(json.loads(result)), 13)
        empty = self.invoke("defense", "rules", "--id", "9902", "--json",
                            expected=1)
        self.assertEqual(json.loads(empty), [])
