"""Regression tests for study paths, export, scaffolding and writeup lint."""

import json
import os
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

from brain_core import ROOT
from brain_core.export import export_site
from brain_core.paths import route_report, validate
from brain_core.writeups import create_writeup, lint_file


class PathTests(unittest.TestCase):
    def test_every_curated_step_exists(self):
        self.assertEqual(validate(ROOT), [])
        report = route_report(ROOT, "oscp")
        self.assertTrue(report["found"])
        self.assertGreaterEqual(len(report["steps"]), 4)
        self.assertTrue(all(step["exists"] for step in report["steps"]))
        self.assertTrue(route_report(ROOT, "htb")["found"])

    def test_unknown_path_suggests_a_route(self):
        report = route_report(ROOT, "oscpp")
        self.assertFalse(report["found"])
        self.assertIn("oscp", report["suggestions"])


class ExportTests(unittest.TestCase):
    def test_pages_links_search_index_and_assets(self):
        with tempfile.TemporaryDirectory() as temp:
            root = Path(temp) / "repo"
            out = Path(temp) / "site"
            (root / "tools").mkdir(parents=True)
            (root / "scripts").mkdir()
            (root / "tools" / "a.md").write_text("# A\n\nSee [B](b.md).\n", encoding="utf-8")
            (root / "tools" / "b.md").write_text("# B\n\nTarget.\n", encoding="utf-8")
            (root / "scripts" / "x.py").write_text("print('x')\n", encoding="utf-8")

            result = export_site(root, out)

            self.assertEqual(result["pages"], 2)
            page = (out / "tools" / "a.html").read_text(encoding="utf-8")
            self.assertIn('href="b.html"', page)
            self.assertTrue((out / "tools" / "index.html").is_file())
            index = (out / "index.html").read_text(encoding="utf-8")
            self.assertIn('id="q"', index)
            self.assertIn("tools/index.html", index)
            entries = json.loads((out / "search-index.json").read_text(encoding="utf-8"))
            self.assertEqual(len(entries), 2)
            self.assertTrue((out / "scripts" / "x.py").is_file())


class WriteupTests(unittest.TestCase):
    def test_scaffold_and_lint(self):
        with tempfile.TemporaryDirectory() as temp:
            root = Path(temp)
            note = root / "defense" / "techniques" / "input-boundaries.md"
            note.parent.mkdir(parents=True)
            note.write_text("# Input boundaries\n", encoding="utf-8")

            destination = create_writeup(root, "TRY/Medium/TestBox", difficulty="Hard")
            text = destination.read_text(encoding="utf-8")
            self.assertIn("<!-- brain:report -->", text)
            self.assertIn("- **Difficulty** Hard", text)
            self.assertIn("<!-- /brain:report -->", text)
            self.assertEqual(lint_file(root, destination), [])

            with self.assertRaises(FileExistsError):
                create_writeup(root, "TRY/Medium/TestBox")

            broken = destination.with_name("Broken.md")
            broken.write_text(
                text.replace("<!-- /brain:report -->", "").replace("input-boundaries.md", "missing.md"),
                encoding="utf-8",
            )
            errors = [issue for issue in lint_file(root, broken) if issue["severity"] == "error"]
            self.assertTrue(errors)


class CommandTests(unittest.TestCase):
    def invoke(self, *args, expected=0):
        with tempfile.TemporaryDirectory() as temp:
            result = subprocess.run(
                [sys.executable, "-B", str(ROOT / "brain.py"), *args], cwd=temp,
                text=True, encoding="utf-8", capture_output=True, timeout=30,
                env={**os.environ, "BRAIN_CACHE_DIR": temp, "PYTHONIOENCODING": "utf-8"},
            )
        self.assertEqual(result.returncode, expected, result.stderr)
        return result.stdout + result.stderr

    def test_path_commands(self):
        listing = self.invoke("--color=never", "path")
        self.assertIn("oscp", listing)
        payload = json.loads(self.invoke("path", "oscp", "--json"))
        self.assertTrue(payload["found"])
        misspelled = self.invoke("--color=never", "path", "oscpp", expected=1)
        self.assertIn("quizá", misspelled)

    def test_lint_all_and_single_file(self):
        report = json.loads(self.invoke("lint", "--all", "--json"))
        self.assertTrue(report["ok"])
        self.assertEqual(report["errors"], 0)
        self.invoke("--color=never", "lint", "writeups/TRY/Hard/Ra.md")
        self.invoke("lint", "missing.md", expected=2)

    def test_completion_includes_path_and_lint(self):
        script = self.invoke("completion", "bash")
        for word in ("path", "export", "lint"):
            self.assertIn(word, script)
