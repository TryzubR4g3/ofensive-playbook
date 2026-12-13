"""Regression tests for study paths, export, scaffolding and writeup lint."""

import json
import html
import re
import tempfile
import unittest
from contextlib import redirect_stdout
from io import StringIO
from pathlib import Path

from brain_core import ROOT
from brain_core.cli import export_command
from brain_core.export import check_site, export_site
from brain_core.web_markdown import render_markdown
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
    def test_citations_and_unresolved_sections_survive_export(self):
        with tempfile.TemporaryDirectory() as temp:
            root = Path(temp)
            docs = root / "docs"
            docs.mkdir()
            (docs / "guide.md").write_text(
                "# Guide\n\n[Reference](source.md)\n\n[Old](#gone)",
                encoding="utf-8",
            )
            (docs / "source.md").write_text("# Reference", encoding="utf-8")
            out = root / "site"
            export_site(root, out)
            self.assertEqual(check_site(out), [
                {"page": "docs/guide.html", "target": "#gone"}
            ])
            page = (out / "docs/source.html").read_text(encoding="utf-8")
            self.assertIn("Referenced by (1)", page)
            self.assertIn('href="../docs/guide.html"', page)

    def test_contents_links_follow_unique_headings(self):
        body = render_markdown(
            "[Overview](#1-overview) and [Appendix](#appendix)\n\n"
            "## 2. Overview and scope"
        )
        self.assertIn('href="#2-overview-and-scope"', body)
        self.assertIn("Appendix <small>(section unavailable)</small>", body)

    def test_links_use_safe_schemes_and_preserve_markup_as_text(self):
        body = render_markdown(
            '[unsafe](file:///private) ![image](data:text/plain,value) '
            '[reference](<a b.md?view=1#heading>) <b>literal</b>'
        )
        self.assertNotIn("file:", body)
        self.assertNotIn("data:", body)
        self.assertIn('href="a b.html?view=1#heading"', body)
        self.assertIn('&lt;b&gt;literal&lt;/b&gt;', body)

    def test_export_protects_sources_and_indexes_public_documents(self):
        with tempfile.TemporaryDirectory() as temp:
            root = Path(temp)
            directory = root / "defensive" / "tools"
            directory.mkdir(parents=True)
            (directory / "report.md").write_text(
                "# Review\n\n<!-- tags: audit, inventory -->\n\n" +
                "word " * 1200 + "final observation",
                encoding="utf-8",
            )
            (directory / ".private.md").write_text("Private", encoding="utf-8")
            (directory / "unused.env").write_text("private", encoding="utf-8")
            with self.assertRaises(ValueError):
                export_site(root, directory)
            out = root / "dist"
            export_site(root, out)
            entries = json.loads(
                (out / "search-index.json").read_text(encoding="utf-8"))
            self.assertEqual(len(entries), 1)
            self.assertIn("final observation", entries[0]["text"])
            self.assertEqual(entries[0]["tags"], "audit, inventory")
            self.assertFalse((out / "defensive/tools/unused.env").exists())
            category = (
                out / "defensive/tools/index.html").read_text(encoding="utf-8")
            self.assertIn(
                'href="../../defensive/index.html" aria-current="location"',
                category,
            )

    def test_pages_links_search_index_and_assets(self):
        with tempfile.TemporaryDirectory() as temp:
            root = Path(temp) / "repo"
            out = Path(temp) / "site"
            (root / "offensive" / "tools").mkdir(parents=True)
            (root / "offensive" / "scripts").mkdir()
            (root / "offensive" / "tools" / "a.md").write_text(
                "# A\n\nSee [B](b.md) and [X](../scripts/x.py).\n",
                encoding="utf-8",
            )
            (root / "offensive" / "tools" / "b.md").write_text(
                "# B\n\nTarget.\n", encoding="utf-8"
            )
            (root / "offensive" / "scripts" / "x.py").write_text(
                "print('x')\nprint('y')\n", encoding="utf-8"
            )

            result = export_site(root, out)

            self.assertEqual(result["pages"], 3)
            page = (out / "offensive" / "tools" / "a.html").read_text(
                encoding="utf-8"
            )
            self.assertIn('href="b.html"', page)
            version = page.split("style.css?v=", 1)[1].split('"', 1)[0]
            self.assertRegex(version, r"^[0-9a-f]{10}$")
            self.assertIn(f"search.js?v={version}", page)
            self.assertIn(f'../../assets/reader.js?v={version}', page)
            self.assertTrue((out / "assets" / "reader.js").is_file())
            self.assertIn('aria-label="Breadcrumb"', page)
            self.assertIn('href="../scripts/x.py.html"', page)
            self.assertTrue(
                (out / "offensive" / "tools" / "index.html").is_file()
            )
            index = (out / "index.html").read_text(encoding="utf-8")
            self.assertIn('id="q"', index)
            self.assertIn("offensive/tools/index.html", index)
            self.assertIn(
                "<title>Workspace · Breach &amp; Bastion</title>", index)
            entries = json.loads(
                (out / "search-index.json").read_text(encoding="utf-8")
            )
            self.assertEqual(len(entries), 3)
            self.assertTrue(
                (out / "offensive" / "scripts" / "x.py").is_file()
            )
            viewer = (out / "offensive" / "scripts" / "x.py.html").read_text(
                encoding="utf-8"
            )
            self.assertIn("Download raw file", viewer)
            self.assertIn('<body class="viewer"', viewer)
            self.assertIn('class="line"', viewer)
            block = viewer.split('<pre tabindex="0"><code>', 1)[
                1].split("</code>", 1)[0]
            self.assertEqual(html.unescape(
                re.sub("<[^>]+>", "", block)), "print('x')\nprint('y')\n")
            self.assertTrue((out / "assets" / "style.css").is_file())
            self.assertIn('id="theme"', viewer)
            script = (out / "assets" / "search.js").read_text(
                encoding="utf-8"
            )
            self.assertIn(f"search-index.json?v={version}", script)
            self.assertNotIn("__VERSION__", script)

    def test_asset_version_changes_with_search_content(self):
        with tempfile.TemporaryDirectory() as temp:
            root = Path(temp) / "repo"
            out = Path(temp) / "site"
            (root / "offensive" / "tools").mkdir(parents=True)
            note = root / "offensive" / "tools" / "a.md"
            note.write_text("# A\n\nFirst.\n", encoding="utf-8")

            def version():
                page = (out / "offensive" / "tools" / "a.html").read_text(
                    encoding="utf-8"
                )
                return page.split("style.css?v=", 1)[1].split('"', 1)[0]

            export_site(root, out)
            first = version()
            note.write_text("# A\n\nSecond.\n", encoding="utf-8")
            export_site(root, out)
            self.assertNotEqual(version(), first)
            script = (out / "assets" / "search.js").read_text(
                encoding="utf-8"
            )
            self.assertIn(f"search-index.json?v={version()}", script)

    def test_heading_anchors_code_labels_and_list_wrapping(self):
        with tempfile.TemporaryDirectory() as temp:
            root = Path(temp) / "repo"
            out = Path(temp) / "site"
            (root / "offensive" / "tools").mkdir(parents=True)
            (root / "offensive" / "tools" / "a.md").write_text(
                "# A\n\n<!-- hidden -->\n\n"
                "- first line\n  second line\n\n"
                "## Map it\n\n```bash\necho hi\n```\n",
                encoding="utf-8",
            )

            export_site(root, out)

            page = (out / "offensive" / "tools" / "a.html").read_text(
                encoding="utf-8"
            )
            self.assertIn('id="map-it"', page)
            self.assertIn('class="code-lang">bash', page)
            self.assertNotIn("<!-- hidden -->", page)
            self.assertNotIn("<p>hidden</p>", page)
            self.assertIn("<li>first line second line</li>", page)


class ExportCommandTests(unittest.TestCase):
    def test_clean_removes_stale_pages_and_check_reports_breakage(self):
        with tempfile.TemporaryDirectory() as temp:
            root = Path(temp) / "repo"
            out = Path(temp) / "site"
            (root / "offensive" / "tools").mkdir(parents=True)
            (root / "offensive" / "tools" / "a.md").write_text(
                "# A\n\nSee [B](b.md).\n", encoding="utf-8"
            )
            (root / "offensive" / "tools" / "b.md").write_text(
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
            note = (
                root / "defensive" / "techniques" / "input-boundaries.md"
            )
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
        self.assertIn("Did you mean", misspelled)

    def test_lint_all_and_single_file(self):
        report = json.loads(self.invoke("lint", "--all", "--json"))
        self.assertTrue(report["ok"])
        self.assertEqual(report["errors"], 0)
        self.invoke(
            "--color=never", "lint", "offensive/writeups/TRY/Hard/Ra.md"
        )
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
