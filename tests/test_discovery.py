"""Regression tests for links, orphans, context and completion."""

import json
import tempfile
import unittest
from contextlib import redirect_stdout
from io import StringIO
from pathlib import Path

from brain_core import ROOT
from brain_core.aliases import canonical, suggestions
from brain_core.legacy import _resolve_file
from brain_core.links import check_links, orphan_notes
from tests.support import CommandTestCase


class LinkTests(unittest.TestCase):
    def test_repository_has_no_broken_links(self):
        self.assertEqual(check_links(ROOT), [])

    def test_broken_link_is_reported_with_position(self):
        with tempfile.TemporaryDirectory() as temp:
            root = Path(temp)
            (root / "notes").mkdir()
            (root / "notes" / "good.md").write_text(
                "# Good\n", encoding="utf-8"
            )
            (root / "page.md").write_text(
                "[ok](notes/good.md)\n[bad](notes/missing.md)\n",
                encoding="utf-8",
            )
            broken = check_links(root)
            self.assertEqual(
                [(item.path, item.line, item.target) for item in broken],
                [("page.md", 2, "notes/missing.md")],
            )


class OrphanTests(unittest.TestCase):
    def test_linked_note_is_not_orphan_and_readme_is_not_a_source(self):
        with tempfile.TemporaryDirectory() as temp:
            root = Path(temp)
            (root / "tools").mkdir()
            (root / "writeups").mkdir()
            (root / "tools" / "linked.md").write_text(
                "# Linked\n", encoding="utf-8"
            )
            (root / "tools" / "orphan.md").write_text(
                "# Orphan\n", encoding="utf-8"
            )
            (root / "tools" / "README.md").write_text(
                "[orphan](orphan.md)\n", encoding="utf-8"
            )
            (root / "writeups" / "Case.md").write_text(
                "[linked](../tools/linked.md)\n", encoding="utf-8"
            )
            orphans = orphan_notes(root)
            self.assertEqual(
                [item["path"] for item in orphans], ["tools/orphan.md"]
            )
            self.assertEqual(orphans[0]["title"], "Orphan")


class CommandTests(CommandTestCase):

    def test_check_json_reports_clean_repository(self):
        report = json.loads(self.invoke("check", "--json"))
        self.assertTrue(report["ok"])
        self.assertEqual(report["broken_links"], [])
        self.assertEqual(report["notes"], 30)
        self.assertEqual(
            report["reports"],
            len(list((ROOT / "writeups").rglob("*.md"))),
        )

    def test_search_context_and_json(self):
        plain = json.loads(self.invoke("search", "kerberos", "--json"))
        self.assertEqual(plain["context"], {"before": 0, "after": 0})
        self.assertNotIn("before", plain["files"][0]["matches"][0])

        context = json.loads(
            self.invoke("search", "kerberos", "--json", "-C", "1")
        )
        self.assertEqual(context["context"], {"before": 1, "after": 1})
        match = context["files"][0]["matches"][0]
        self.assertIn("before", match)
        self.assertIn("after", match)

        text = self.invoke("--color=never", "search", "kerberos", "-C", "1")
        self.assertIn("match(es) across", text)

    def test_ambiguous_fuzzy_resolution_lists_all_matches(self):
        captured = StringIO()
        with redirect_stdout(captured):
            self.assertIsNone(_resolve_file("tools", "bloodhound"))
        output = captured.getvalue().replace("\\", "/")
        self.assertIn("Ambiguous", output)
        self.assertIn("tools/ad/bloodhound.md", output)
        self.assertIn("tools/recon/bloodhound.md", output)

    def test_alias_does_not_open_an_unrelated_partial_name(self):
        captured = StringIO()
        with redirect_stdout(captured):
            self.assertIsNone(_resolve_file("tools", "sqli"))
        output = captured.getvalue()
        self.assertIn("No tool matching 'sqli'.", output)

    def test_alias_and_fuzzy_resolution(self):
        self.assertEqual(canonical("sqli"), "sql-injection")
        self.assertEqual(canonical("privesc"), "privilege-escalation")
        self.assertIn(
            "mimikatz", suggestions("mimikatzx", ["mimikatz", "nmap"])
        )
        output = self.invoke(
            "--color=never", "tool", "blood hound", expected=1
        )
        self.assertIn("Ambiguous", output)
        self.assertIn("BloodHound", output)
        self.assertIn("tools/ad/bloodhound.md", output.replace("\\", "/"))
        self.assertIn(
            "tools/recon/bloodhound.md", output.replace("\\", "/")
        )
        captured = StringIO()
        with redirect_stdout(captured):
            self.assertIsNone(_resolve_file("tools", "mimikatzx"))
        self.assertIn("quizá", captured.getvalue())
        self.assertIn(
            "quizá",
            self.invoke("--color=never", "search", "mimikatzx", expected=1),
        )

    def test_defense_search_suggestion(self):
        output = self.invoke(
            "--color=never",
            "defense",
            "search",
            "api-mass-assigment",
            expected=1,
        )
        self.assertIn("brain defense show api-mass-assignment", output)

    def test_completion_scripts(self):
        bash = self.invoke("completion", "bash")
        self.assertIn("complete -F _brain_complete brain", bash)
        for word in ("techniques", "recon", "mimikatz"):
            self.assertIn(word, bash)
        self.assertIn("compdef _brain brain", self.invoke("completion", "zsh"))
        self.assertIn(
            "Register-ArgumentCompleter",
            self.invoke("completion", "powershell"),
        )
        self.invoke("completion", "fish", expected=2)

    def test_missing_targets_and_empty_searches_exit_non_zero(self):
        for args in (
            ("tool", "zzznotaterm"),
            ("used-on", "zzznotaterm"),
            ("code", "python", "zzznotaterm"),
            ("search", "zzznotaterm"),
            ("web", "zzznotaterm"),
            ("open", "missing-file.md"),
        ):
            output = self.invoke("--color=never", *args, expected=1)
            self.assertTrue(output.strip())
        self.invoke("orphans", "--section", "nope", expected=2)
        self.invoke("machine", expected=2)
