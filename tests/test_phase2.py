"""Regression tests for machine, coverage, identifier and script indexes."""

import json
import tempfile
import unittest
from contextlib import redirect_stdout
from io import StringIO
from pathlib import Path
from unittest.mock import patch

from brain_core import ROOT
from brain_core.catalog import Note
from brain_core.cli import main
from brain_core.coverage import Family, build_coverage
from brain_core.identifiers import add_ids, collect
from brain_core.machines import machine_listing, machine_report
from brain_core.scripts import check_scripts
from tests.support import CommandTestCase


class MachineTests(CommandTestCase):
    def test_listing_distinguishes_files_and_mentions(self):
        with tempfile.TemporaryDirectory() as temp:
            root = Path(temp)
            path = root / "offensive" / "tools" / "note.md"
            path.parent.mkdir(parents=True)
            path.write_text("Used on: **Lab**\n" * 2, encoding="utf-8")
            row, = machine_listing(root)
            self.assertEqual((row["notes"], row["mentions"]), (1, 2))

    def test_stats_machine_count_matches_listing(self):
        rows = machine_listing(ROOT)
        output = self.invoke("--color=never", "stats")
        self.assertIn(f"{len(rows)} machines tracked", output)

    def test_real_machine_groups_notes_and_writeup(self):
        report = machine_report(ROOT, "Silentium")
        self.assertTrue(report["found"])
        self.assertGreater(len(report["entries"]), 0)
        self.assertTrue(
            any(path.endswith("Silentium.md") for path in report["writeups"])
        )
        self.assertTrue(all(entry["line"] > 0 for entry in report["entries"]))
        self.assertTrue(all(entry["heading"] for entry in report["entries"]))

    def test_listing_skips_placeholders(self):
        rows = machine_listing(ROOT)
        self.assertIn("Silentium", [row["machine"] for row in rows])
        self.assertNotIn("<Machine>", [row["machine"] for row in rows])

    def test_report_reads_the_given_root(self):
        with tempfile.TemporaryDirectory() as temp:
            root = Path(temp)
            (root / "offensive" / "tools").mkdir(parents=True)
            (root / "offensive" / "writeups").mkdir()
            (root / "offensive" / "tools" / "example.md").write_text(
                "# Example\n\nUsed on: **TestBox**\n", encoding="utf-8"
            )
            (root / "offensive" / "writeups" / "TestBox.md").write_text(
                "# TestBox\n", encoding="utf-8"
            )
            report = machine_report(root, "TestBox")
            self.assertTrue(report["found"])
            self.assertEqual(
                [entry["path"] for entry in report["entries"]],
                ["offensive/tools/example.md"],
            )
            self.assertEqual(
                report["writeups"], ["offensive/writeups/TestBox.md"]
            )


class CoverageTests(unittest.TestCase):
    def test_links_keep_all_controls_and_the_selected_control_score(self):
        notes = [
            self.note("alpha", ("logs",), "alpha.md"),
            self.note("beta", ("web", "CWE-79"), "beta.md"),
        ]
        family = Family("web", 1, frozenset({"web"}),
                        frozenset({"alpha.md", "beta.md"}),
                        frozenset({"CWE-79"}))
        row, = build_coverage([family], iter(notes))
        self.assertEqual(row.metadata()["controls"], ["alpha", "beta"])
        self.assertEqual((row.control, row.score), ("alpha", 0))

    def note(self, identifier, tags, path):
        return Note(
            identifier,
            "technique",
            identifier.title(),
            "Summary.",
            tuple(tags),
            path,
            "Body.",
        )

    def test_covered_and_missing_families(self):
        notes = [
            self.note(
                "control",
                ("web", "CWE-79"),
                "defensive/techniques/control.md",
            ),
            self.note(
                "other", ("network",), "defensive/techniques/other.md"
            ),
        ]
        covered = Family(
            "offensive/exploits/web",
            2,
            frozenset({"web"}),
            frozenset({"defensive/techniques/control.md"}),
            frozenset(),
        )
        missing = Family(
            "offensive/exploits/cloud",
            1,
            frozenset({"cloud"}),
            frozenset(),
            frozenset(),
        )
        rows = {
            row.family: row
            for row in build_coverage([covered, missing], notes)
        }
        self.assertEqual(rows["offensive/exploits/web"].status, "covered")
        self.assertEqual(rows["offensive/exploits/web"].control, "control")
        self.assertEqual(
            rows["offensive/exploits/cloud"].status, "missing"
        )
        self.assertIsNone(rows["offensive/exploits/cloud"].control)

    def test_inferred_family_scores_shared_tags(self):
        notes = [
            self.note(
                "input-boundaries",
                ("web",),
                "defensive/techniques/input-boundaries.md",
            )
        ]
        family = Family(
            "offensive/techniques/web",
            1,
            frozenset({"web"}),
            frozenset(),
            frozenset(),
        )
        row = build_coverage([family], notes)[0]
        self.assertEqual(row.status, "inferred")
        self.assertEqual(row.control, "input-boundaries")


class IdentifierTests(unittest.TestCase):
    def test_backfilled_cve_is_found(self):
        matches = collect(ROOT, "CVE-2019-15107")
        self.assertTrue(
            any(
                match["path"]
                == "offensive/exploits/web-rce/"
                "webmin-cve-2019-15107-rce.md"
                for match in matches
            )
        )
        self.assertTrue(all(match["line"] > 0 for match in matches))

    def test_collect_reads_the_given_root(self):
        with tempfile.TemporaryDirectory() as temp:
            root = Path(temp)
            (root / "offensive" / "tools").mkdir(parents=True)
            (root / "offensive" / "tools" / "example.md").write_text(
                "# Example\n\nCVE-2030-0001\n", encoding="utf-8"
            )
            matches = collect(root, "CVE-2030-0001")
            self.assertEqual(
                [match["path"] for match in matches],
                ["offensive/tools/example.md"],
            )

    def test_add_ids_is_idempotent(self):
        with tempfile.TemporaryDirectory() as temp:
            root = Path(temp)
            (root / "offensive" / "exploits").mkdir(parents=True)
            path = root / "offensive" / "exploits" / "example.md"
            path.write_text(
                "# Example RCE\n\nCVE-2030-0001\n", encoding="utf-8"
            )
            self.assertEqual(
                add_ids(root), ["offensive/exploits/example.md"]
            )
            text = path.read_text(encoding="utf-8")
            self.assertIn("<!-- ids: CVE-2030-0001 -->", text)
            self.assertEqual(add_ids(root), [])
            self.assertEqual(text.count("<!-- ids:"), 1)


class ScriptTests(unittest.TestCase):
    def test_parser_uses_the_executable_found_on_path(self):
        with tempfile.TemporaryDirectory() as temp:
            root = Path(temp)
            path = root / "offensive" / "scripts" / "sample.sh"
            path.parent.mkdir(parents=True)
            path.write_text("# sample\n", encoding="utf-8")
            executable = str(root / "Git Bash" / "bash.exe")
            with (
                patch("brain_core.scripts.shutil.which",
                      return_value=executable),
                patch("brain_core.scripts._run") as run,
            ):
                run.return_value = (True, "")
                check_scripts(root)
            run.assert_called_once_with([executable, "-n", str(path)])

    def test_valid_and_broken_python_extracts(self):
        with tempfile.TemporaryDirectory() as temp:
            root = Path(temp)
            (root / "offensive" / "scripts").mkdir(parents=True)
            (root / "offensive" / "scripts" / "good.py").write_text(
                "print('ok')\n", encoding="utf-8"
            )
            (root / "offensive" / "scripts" / "bad.py").write_text(
                "print 'bad'\n", encoding="utf-8"
            )
            results = {item["path"]: item for item in check_scripts(root)}
            self.assertEqual(
                results["offensive/scripts/good.py"]["status"], "ok"
            )
            self.assertEqual(
                results["offensive/scripts/bad.py"]["status"], "failed"
            )


class CommandTests(CommandTestCase):

    def test_machine_json_list_and_suggestion(self):
        payload = json.loads(self.invoke("machine", "Silentium", "--json"))
        self.assertTrue(payload["found"])
        self.assertTrue(payload["writeups"])
        listing = json.loads(self.invoke("machine", "--list", "--json"))
        self.assertIn("Silentium", [row["machine"] for row in listing])
        misspelled = self.invoke(
            "--color=never", "machine", "Silentum", expected=1
        )
        self.assertIn("Did you mean", misspelled)

    def test_coverage_json_and_missing(self):
        rows = json.loads(self.invoke("coverage", "--json"))
        self.assertTrue(rows)
        self.assertTrue(
            all(
                row["status"] in {"covered", "inferred", "missing"}
                for row in rows
            )
        )
        self.assertTrue(any(row["status"] == "covered" for row in rows))
        missing = self.invoke("--color=never", "coverage", "--missing")
        self.assertIn("missing", missing)

    def test_cve_cwe_commands(self):
        cve = json.loads(self.invoke("cve", "CVE-2019-15107", "--json"))
        self.assertTrue(cve)
        self.invoke("cve", "CVE-1999-0001", "--json", expected=1)
        cwe = json.loads(self.invoke("cwe", "CWE-434", "--json"))
        self.assertTrue(cwe)
        self.invoke("cwe", "nope", expected=2)

    def test_cwe_lookup_does_not_match_a_longer_identifier(self):
        with tempfile.TemporaryDirectory() as temp:
            root = Path(temp)
            directory = root / "docs"
            directory.mkdir()
            note = directory / "review.md"
            note.write_text("Credential review (CWE-798).", encoding="utf-8")
            with patch("brain_core.legacy.ROOT", root):
                output = StringIO()
                with redirect_stdout(output):
                    self.assertEqual(main(["cwe", "79", "--json"]), 1)
                self.assertEqual(json.loads(output.getvalue()), [])

                note.write_text("CWE-798\nCWE-79\n", encoding="utf-8")
                output = StringIO()
                with redirect_stdout(output):
                    self.assertEqual(main(["cwe", "79", "--json"]), 0)
                rows = json.loads(output.getvalue())
                self.assertEqual([row["line"] for row in rows], [2])

    def test_advisory_cross_links_repository_notes(self):
        output = self.invoke(
            "--color=never", "defense", "advisory", "CVE-2019-15107"
        )
        self.assertIn("Repository notes for CVE-2019-15107", output)
        self.assertIn("webmin-cve-2019-15107-rce.md", output)

    def test_code_and_script_checks(self):
        code = self.invoke("--color=never", "code", "python", "requests")
        self.assertIn("scripts", code)
        self.assertIn(".py", code)
        report = json.loads(self.invoke("scripts", "check", "--json"))
        self.assertTrue(report["ok"])
        self.assertTrue(
            any(item["status"] == "skipped" for item in report["results"])
        )
