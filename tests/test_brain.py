"""Regression tests for defensive search, coverage and advisories."""

import json
import os
import tempfile
import unittest
from contextlib import redirect_stderr, redirect_stdout
from dataclasses import replace
from io import StringIO
from unittest.mock import patch

from brain_core import ROOT
from brain_core.advisories import format_advisory, get_advisory
from brain_core.audit import audit_writeups
from brain_core.catalog import check_notes, load_notes, normalize, rank_notes
from brain_core.cli import main
from brain_core.markdown import relative_links
from tests.support import CommandTestCase, temporary_workspace


class CatalogTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.notes = load_notes(ROOT)

    def test_reference_queries(self):
        cases = [
            ("mass assignment", None, "api-mass-assignment"),
            ("BOPLA", None, "api-mass-assignment"),
            ("CWE-915", "technique", "api-mass-assignment"),
            ("API5:2023", "technique", "api-function-authorization"),
            (
                "function level authorization",
                None,
                "api-function-authorization",
            ),
            ("OpenAPI", "tool", "spectral"),
            ("shadow API", None, "api-inventory"),
            ("API9:2023", "technique", "api-inventory"),
            ("SSPP", None, "api-parameter-pollution"),
            ("CWE-235", None, "api-parameter-pollution"),
            ("CWE-434", "technique", "file-upload"),
            ("file upload", "playbook", "file-upload-review"),
            ("WINDOWS EVENT LOGS", "tool", "windows-event-logs"),
            ("PCAP", "tool", "wireshark"),
            ("Caido", "tool", "caido-http-history"),
            ("password change", "technique", "login-throttling"),
            ("password change", "playbook", "login-query-review"),
            ("password change", "tool", "caido-http-history"),
            ("Kerberos", "technique", "directory-access-review"),
            ("systemd", "technique", "host-privilege-review"),
            ("Docker", "technique", "container-isolation"),
            ("credential reuse", "technique", "secret-handling"),
            ("segméntation", "technique", "network-segmentation"),
            ("CISA KEV", "playbook", "vulnerability-remediation"),
        ]
        for query, kind, expected in cases:
            with self.subTest(query=query, kind=kind):
                hits = rank_notes(self.notes.values(), normalize(query), kind)
                self.assertIn(expected, [note.id for note in hits[:3]])

    def test_catalog_and_all_writeup_headers(self):
        self.assertEqual(check_notes(ROOT, self.notes), [])
        audit = audit_writeups(ROOT, self.notes)
        self.assertEqual(audit["errors"], [])
        self.assertEqual(audit["missing_reports"], [])
        writeups = list((ROOT / "offensive" / "writeups").rglob("*.md"))
        self.assertEqual(audit["reports"], len(writeups))
        portswigger_count = len(
            list(
                (ROOT / "offensive" / "writeups" / "PortSwigger").rglob(
                    "*.md"
                )
            )
        )
        self.assertEqual(
            audit["by_platform"]["PortSwigger"],
            {"writeups": portswigger_count, "reports": portswigger_count},
        )
        expected_limited = {
            path.relative_to(ROOT).as_posix()
            for path in writeups
            if "- **Source status** Limited detail"
            in path.read_text(encoding="utf-8-sig").splitlines()
        }
        self.assertEqual(set(audit["limited_sources"]), expected_limited)

    def test_identifiers_must_appear_together_and_exact_titles_win(self):
        source = self.notes["spectral"]
        note = replace(
            source, id="review", title="Release review",
            tags=("CWE-915", "API3:2023"),
            body="Tracks CVE-2020-1234 and CVE-2021-5678.",
        )
        for absent in ("CWE-2023", "CVE-2021-1234", "API3:2021"):
            self.assertEqual(rank_notes([note], absent), [])
        self.assertEqual(rank_notes([note], "cve-2020-1234 review"), [note])
        alias = replace(note, id="a", title="Checklist", tags=(note.title,))
        self.assertEqual(rank_notes([alias, note], "RELEASE review")[0], note)

    def test_duplicate_ids_fail_validation(self):
        with temporary_workspace() as root:
            for folder in ("tools", "techniques"):
                directory = root / "defensive" / folder
                directory.mkdir(parents=True)
                (directory / "same-id.md").write_text(
                    "# Example\n\n<!-- tags: example -->\n\nOverview.\n",
                    encoding="utf-8",
                )
            with self.assertRaisesRegex(ValueError, "duplicate note ID"):
                load_notes(root)

    def test_relative_links_skip_code_images_and_remote_links(self):
        lines = [
            "````md",
            "[Ignored](example.md)",
            "```",
            "[Also ignored](a.md)",
            "````",
            "[Real](<two%20words.md#section>)",
            "![Image](image.png)",
            "[Web](https://example.org)",
        ]
        self.assertEqual(
            list(relative_links("\n".join(lines))), [(6, "two words.md")]
        )


class AdvisoryTests(unittest.TestCase):
    def test_source_details_and_offline_cache(self):
        cve = "CVE-2030-1234"
        nvd = {
            "vulnerabilities": [
                {
                    "cve": {
                        "id": cve,
                        "lastModified": "2030-01-02",
                        "cisaExploitAdd": "2030-01-03",
                        "cisaRequiredAction": "Apply updates.",
                        "references": [{"url": "https://example.invalid"}],
                        "configurations": [
                            {
                                "nodes": [
                                    {
                                        "cpeMatch": [
                                            {
                                                "criteria": (
                                                    "cpe:2.3:a:vendor:example:"
                                                    "*:*:*:*:*:*:*:*"
                                                ),
                                                "vulnerable": True,
                                                "versionEndExcluding": "2.0",
                                            },
                                            {
                                                "criteria": "ignored-platform",
                                                "vulnerable": False,
                                            },
                                        ]
                                    }
                                ]
                            }
                        ],
                    }
                }
            ]
        }
        github = [
            {
                "ghsa_id": "GHSA-abcd-1234-efgh",
                "cve_id": cve,
                "withdrawn_at": None,
                "vulnerabilities": [
                    {
                        "package": {"ecosystem": "pip", "name": "example"},
                        "vulnerable_version_range": "< 2.0",
                        "first_patched_version": {"identifier": "2.0"},
                    }
                ],
            }
        ]
        with tempfile.TemporaryDirectory() as temp, patch.dict(
            os.environ, BRAIN_CACHE_DIR=temp
        ):
            with patch(
                "brain_core.advisories.fetch_json", side_effect=[nvd, github]
            ) as fetch:
                online = get_advisory(cve, refresh=True)
                self.assertIn("cveId=" + cve, fetch.call_args_list[0].args[0])
                self.assertIn("cve_id=" + cve, fetch.call_args_list[1].args[0])
            with patch("brain_core.advisories.fetch_json") as fetch:
                offline = get_advisory(cve, refresh=False)
                fetch.assert_not_called()
            with patch(
                "brain_core.advisories.fetch_json",
                side_effect=OSError("offline"),
            ):
                retry = get_advisory(cve, refresh=True)
                self.assertEqual(retry["data"], online["data"])
                self.assertEqual(len(retry["warnings"]), 2)
        self.assertEqual(offline["data"], online["data"])
        self.assertEqual(
            online["data"]["nvd"]["details"]["kev_added"], "2030-01-03"
        )
        self.assertEqual(
            online["data"]["github"]["details"][0]["first_patched_version"],
            "2.0",
        )
        text = format_advisory(offline)
        self.assertIn("versionEndExcluding=2.0", text)
        self.assertIn("first patched 2.0", text)
        self.assertNotIn("example.invalid", text)


class CommandTests(CommandTestCase):
    def test_defense_exact_tag_is_combined_with_type(self):
        rows = json.loads(self.invoke(
            "defense", "search", "--tag", "cwe-915", "--type", "technique",
            "--json",
        ))
        self.assertEqual([row["id"] for row in rows], ["api-mass-assignment"])
        self.invoke("defense", "search", "--tag", "CWE-91", expected=1)

    def test_help_handles_commands_and_subcommands_without_running_them(self):
        for path in (["stats"], ["defense", "search"], ["scripts", "check"]):
            with self.subTest(path=path):
                self.assertEqual(
                    self.invoke("help", *path), self.invoke(*path, "--help")
                )
        self.invoke("help", "open", "README.md", expected=2)

    def test_stats_json_and_invalid_arguments(self):
        report = json.loads(self.invoke("--color=always", "stats", "--json"))
        self.assertIn("docs", report["sections"])
        self.assertEqual(report["files"], sum(report["sections"].values()))
        self.assertGreater(report["machines"], 0)
        self.invoke("stats", "--unknown", expected=2)

    def test_unknown_command_writes_only_a_short_diagnostic_to_stderr(self):
        output, error = StringIO(), StringIO()
        with redirect_stdout(output), redirect_stderr(error):
            status = main(["--color=never", "sttas", "--help"])
        self.assertEqual(status, 2)
        self.assertEqual(output.getvalue(), "")
        self.assertIn("Did you mean: stats?", error.getvalue())
        self.assertLessEqual(len(error.getvalue().splitlines()), 3)

    def test_defense_shortlist_reports_total_and_honors_type_in_hints(self):
        text = self.invoke("defense", "search", "api", "--limit", "1")
        self.assertRegex(text, r"1 of \d+ matches")
        self.assertIn("brain defense show ", text)
        miss = self.invoke(
            "defense", "search", "api-mass-assigment", "--type", "tool",
            expected=1,
        )
        self.assertNotIn("brain defense show api-mass-assignment", miss)

    def test_defense_filters_can_separate_query_terms(self):
        prefix = ("defense", "search", "--json")
        expected = self.invoke(*prefix, "api", "review", "--type", "playbook")
        actual = self.invoke(*prefix, "api", "--type", "playbook", "review")
        self.assertEqual(json.loads(actual), json.loads(expected))

    def test_search_show_and_exit_codes(self):
        results = json.loads(
            self.invoke(
                "defense", "search", "CWE-915", "--limit", "1", "--json"
            )
        )
        self.assertEqual(results[0]["id"], "api-mass-assignment")
        self.assertIn(
            "## Mitigation",
            self.invoke("defense", "show", "api-mass-assignment"),
        )
        self.assertEqual(
            json.loads(
                self.invoke(
                    "defense", "search", "nomatch021", "--json", expected=1
                )
            ),
            [],
        )
        self.invoke("defense", "search", "--limit", "0", expected=2)
        self.invoke("defense", "show", "../README", expected=1)

    def test_default_advisory_and_legacy_dispatch(self):
        offline = json.loads(
            self.invoke("defense", "advisory", "cve-2021-44228", "--json")
        )
        self.assertEqual(offline["cve"], "CVE-2021-44228")
        self.assertEqual(offline["data"], {})
        self.invoke("defense", "advisory", "invalid", expected=2)
        stats = self.invoke("--color=never", "stats")
        self.assertIn("writeups", stats)
        self.assertIn("scripts", stats)

    def test_unified_search_covers_offensive_and_defensive_sections(self):
        offensive = self.invoke("--color=never", "search", "kerberos")
        self.assertIn("tools", offensive)
        defensive = self.invoke(
            "--color=never", "search", "defense", "mass assignment"
        )
        self.assertIn("api-mass-assignment.md", defensive)
        extracts = self.invoke(
            "--color=never", "search", "scripts", "reverse shell"
        )
        self.assertIn("reverse-shells", extracts)
        labs = self.invoke(
            "--color=never", "search", "writeups", "Broken brute-force"
        )
        self.assertIn("PortSwigger", labs)

    def test_script_extract_dispatch_and_backrefs(self):
        output = self.invoke("--color=never", "script", "broken-brute")
        self.assertIn("VALID PASSWORD FOUND", output)
        listed = self.invoke("--color=never", "list", "scripts")
        self.assertIn("tar-wildcard-sudoers", listed)
        refs = self.invoke(
            "--color=never", "backrefs", "tar-wildcard-sudoers.sh"
        )
        self.assertIn("Skynet.md", refs)

    def test_search_requires_every_term_on_the_line(self):
        both = self.invoke("--color=never", "search", "kerberos asrep")
        self.assertIn("AS-REP", both)
        missing = self.invoke(
            "--color=never", "search", "kerberos zzznotaterm", expected=1
        )
        self.assertIn("no text matches", missing)
        self.assertNotIn("match(es) across", missing)

    def test_search_json_reports_sections_and_matches(self):
        payload = json.loads(
            self.invoke("--color=never", "search", "--json", "kerberos")
        )
        self.assertEqual(payload["query"], "kerberos")
        self.assertEqual(payload["terms"], ["kerberos"])
        self.assertGreater(payload["total"], 0)
        sections = {entry["section"] for entry in payload["files"]}
        self.assertIn("tools", sections)
        self.assertTrue(
            all(
                m["line"] > 0
                for entry in payload["files"]
                for m in entry["matches"]
            )
        )

    def test_search_json_uses_text_ranking(self):
        payload = json.loads(
            self.invoke("--color=never", "search", "nmap", "--json")
        )
        self.assertTrue(payload["files"])
        self.assertTrue(
            payload["files"][0]["path"].endswith(
                "offensive/tools/recon/nmap.md"
            )
        )

    def test_legacy_help_and_multiword_lookup(self):
        for command in ("search", "cmd", "tool"):
            output = self.invoke("--color=never", command, "--help")
            self.assertIn("Usage", output)
        output = self.invoke(
            "--color=never", "tool", "blood", "hound", expected=1
        )
        normalized = output.replace("\\", "/")
        self.assertIn("Ambiguous", normalized)
        self.assertIn("offensive/tools/ad/bloodhound.md", normalized)
        self.assertIn("offensive/tools/recon/bloodhound.md", normalized)
        self.assertIn("use: brain open", normalized)
        inline = self.invoke(
            "--color=never",
            "writeup",
            "2FA",
            "simple",
            "bypass",
            "search",
            "200",
        )
        self.assertIn("matches for 200", inline)
        self.invoke("tool", "hydra", "search", expected=2)

    def test_ambiguous_lookup_reports_every_match(self):
        cases = {
            "bloodhound": {
                "offensive/tools/ad/bloodhound.md",
                "offensive/tools/recon/bloodhound.md",
            },
            "evil-winrm": {
                "offensive/tools/exploitation/evil-winrm.md",
                "offensive/tools/windows/evil-winrm.md",
            },
        }
        for name, expected in cases.items():
            with self.subTest(name=name):
                plain = self.invoke(
                    "--color=never", "tool", name, expected=1
                )
                normalized = plain.replace("\\", "/")
                self.assertIn("Ambiguous", normalized)
                for path in expected:
                    self.assertIn(path, normalized)

                payload = json.loads(
                    self.invoke(
                        "--color=never", "tool", name, "--json"
                    )
                )
                self.assertTrue(payload["ambiguous"])
                self.assertEqual(
                    {match["path"] for match in payload["matches"]},
                    expected,
                )

                inline = self.invoke(
                    "--color=never",
                    "tool",
                    name,
                    "search",
                    "auth",
                    expected=1,
                )
                inline = inline.replace("\\", "/")
                self.assertIn("Ambiguous", inline)
                for path in expected:
                    self.assertIn(path, inline)

                inline_payload = json.loads(
                    self.invoke(
                        "--color=never",
                        "tool",
                        name,
                        "search",
                        "auth",
                        "--json",
                    )
                )
                self.assertEqual(inline_payload["search"], "auth")
                self.assertEqual(
                    {match["path"] for match in inline_payload["matches"]},
                    expected,
                )

    def test_unique_lookup_is_unchanged(self):
        for command, name, title in (
            ("tool", "nmap", "# nmap"),
            ("technique", "docker-enumeration", "# Docker"),
            ("writeup", "2FA simple bypass", "# 2FA simple bypass"),
        ):
            with self.subTest(command=command, name=name):
                output = self.invoke(
                    "--color=never", command, name
                )
                self.assertTrue(output.startswith(title), output[:80])
                self.assertNotIn("Ambiguous", output)

        payload = json.loads(
            self.invoke("--color=never", "tool", "nmap", "--json")
        )
        self.assertFalse(payload["ambiguous"])
        self.assertEqual(
            [match["path"] for match in payload["matches"]],
            ["offensive/tools/recon/nmap.md"],
        )

    def test_search_shows_section_badges_and_scopes(self):
        output = self.invoke("--color=never", "search", "kerberos")
        self.assertIn("[tools]", output)
        self.assertIn("[exploits]", output)
        docs = self.invoke("--color=never", "search", "docs", "advisory")
        self.assertIn("[docs]", docs)
        self.assertIn("defense-cli-plan.md", docs)
