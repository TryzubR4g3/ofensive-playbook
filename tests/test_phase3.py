"""Regression tests for study paths, export, scaffolding and writeup lint."""

import json
import tempfile
import unittest
from contextlib import redirect_stdout
from io import StringIO
from pathlib import Path

from brain_core import ROOT
from brain_core.cli import export_command
from brain_core.export import export_site
from brain_core.paths import route_report, validate
from brain_core.writeups import create_writeup, lint_file
from tests.support import CommandTestCase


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
            (root / "tools" / "a.md").write_text(
                "# A\n\nSee [B](b.md) and [X](../scripts/x.py).\n",
                encoding="utf-8",
            )
            (root / "tools" / "b.md").write_text(
                "# B\n\nTarget.\n", encoding="utf-8"
            )
            (root / "scripts" / "x.py").write_text(
                "print('x')\nprint('y')\n", encoding="utf-8"
            )

            result = export_site(root, out)

            self.assertEqual(result["pages"], 3)
            page = (out / "tools" / "a.html").read_text(encoding="utf-8")
            self.assertIn('href="b.html"', page)
            self.assertIn('href="../scripts/x.py.html"', page)
            self.assertTrue((out / "tools" / "index.html").is_file())
            index = (out / "index.html").read_text(encoding="utf-8")
            self.assertIn('id="q"', index)
            self.assertIn("tools/index.html", index)
            self.assertIn("<title>brain</title>", index)
            entries = json.loads(
                (out / "search-index.json").read_text(encoding="utf-8")
            )
            self.assertEqual(len(entries), 3)
            self.assertTrue((out / "scripts" / "x.py").is_file())
            viewer = (out / "scripts" / "x.py.html").read_text(
                encoding="utf-8"
            )
            self.assertIn("Download raw file", viewer)
            self.assertIn('<body class="viewer"', viewer)
            self.assertIn('class="line"', viewer)
            self.assertIn("print(&#x27;x&#x27;)", viewer)
            self.assertIn("print(&#x27;y&#x27;)", viewer)
            self.assertIn('</span><span class="line">', viewer)
            css = (out / "assets" / "style.css").read_text(encoding="utf-8")
            self.assertIn("white-space:pre-wrap", css)
            self.assertIn("body.viewer .wrap{max-width:1400px", css)
            self.assertIn("body.viewer .prose{max-width:none", css)
            self.assertNotIn("overflow:auto", css)

    def test_heading_anchors_code_labels_and_list_wrapping(self):
        with tempfile.TemporaryDirectory() as temp:
            root = Path(temp) / "repo"
            out = Path(temp) / "site"
            (root / "tools").mkdir(parents=True)
            (root / "tools" / "a.md").write_text(
                "# A\n\n<!-- hidden -->\n\n"
                "- first line\n  second line\n\n"
                "## Map it\n\n```bash\necho hi\n```\n",
                encoding="utf-8",
            )

            export_site(root, out)

            page = (out / "tools" / "a.html").read_text(encoding="utf-8")
            self.assertIn('id="map-it"', page)
            self.assertIn('class="code-lang">bash', page)
            self.assertNotIn("hidden", page)
            self.assertIn("<li>first line second line</li>", page)


class ExportCommandTests(unittest.TestCase):
    def test_clean_removes_stale_pages_and_check_reports_breakage(self):
        with tempfile.TemporaryDirectory() as temp:
            root = Path(temp) / "repo"
            out = Path(temp) / "site"
            (root / "tools").mkdir(parents=True)
            (root / "tools" / "a.md").write_text(
                "# A\n\nSee [B](b.md).\n", encoding="utf-8"
            )
            (root / "tools" / "b.md").write_text(
                "# B\n", encoding="utf-8"
            )
            (root / "README.md").write_text(
                "# Overview\n", encoding="utf-8"
            )
            (root / "CONVENTIONS.md").write_text(
                "# Conventions\n", encoding="utf-8"
            )
            out.mkdir()
            stale = out / "stale.html"
            stale.write_text(
                '<a href="missing.html">old</a>\n', encoding="utf-8"
            )

            captured = StringIO()
            with redirect_stdout(captured):
                status = export_command(
                    root, ["--out", str(out), "--clean", "--check"]
                )
            self.assertEqual(status, 0)
            self.assertFalse(stale.exists())
            self.assertIn("0 broken internal link(s)", captured.getvalue())

            stale.write_text(
                '<a href="missing.html">old</a>\n', encoding="utf-8"
            )
            captured = StringIO()
            with redirect_stdout(captured):
                status = export_command(root, ["--out", str(out), "--check"])
            self.assertEqual(status, 1)
            self.assertIn("stale.html: missing.html", captured.getvalue())


class WriteupTests(unittest.TestCase):
    def test_scaffold_and_lint(self):
        with tempfile.TemporaryDirectory() as temp:
            root = Path(temp)
            note = root / "defense" / "techniques" / "input-boundaries.md"
            note.parent.mkdir(parents=True)
            note.write_text("# Input boundaries\n", encoding="utf-8")
            (note.parent / "web-access-control.md").write_text(
                "# Web access control\n", encoding="utf-8"
            )

            destination = create_writeup(
                root, "TRY/Medium/TestBox", difficulty="Hard"
            )
            text = destination.read_text(encoding="utf-8")
            self.assertIn("<!-- brain:report -->", text)
            self.assertIn("- **Difficulty** Hard", text)
            self.assertIn("## Attack Chain Overview", text)
            self.assertIn("## 1. Reconnaissance", text)
            self.assertIn("## Table of Contents", text)
            self.assertIn("<!-- /brain:report -->", text)
            self.assertEqual(lint_file(root, destination), [])

            web = create_writeup(
                root, "PortSwigger/Web/TestLab", platform="PortSwigger"
            )
            web_text = web.read_text(encoding="utf-8")
            self.assertIn("## Application mapping", web_text)
            self.assertIn("## Request and response observations", web_text)
            self.assertIn("## Lab completion", web_text)
            self.assertNotIn("nmap", web_text.casefold())
            self.assertEqual(lint_file(root, web), [])

            override = create_writeup(
                root,
                "PortSwigger/Web/Override",
                platform="PortSwigger",
                template="lab",
            )
            self.assertIn(
                "## 1. Reconnaissance", override.read_text(encoding="utf-8")
            )

            with self.assertRaises(ValueError):
                create_writeup(
                    root, "TRY/Medium/BadTemplate", template="other"
                )
            with self.assertRaises(FileExistsError):
                create_writeup(root, "TRY/Medium/TestBox")

            broken = destination.with_name("Broken.md")
            broken.write_text(
                text.replace("<!-- /brain:report -->", "").replace(
                    "input-boundaries.md", "missing.md"
                ),
                encoding="utf-8",
            )
            errors = [
                issue
                for issue in lint_file(root, broken)
                if issue["severity"] == "error"
            ]
            self.assertTrue(errors)


class CommandTests(CommandTestCase):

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

    def test_new_writeup_help_shows_template_choice(self):
        output = self.invoke("new", "writeup", "--help")
        self.assertIn("--template", output)
        self.assertIn("lab", output)
        self.assertIn("web", output)
