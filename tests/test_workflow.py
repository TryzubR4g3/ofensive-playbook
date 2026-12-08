"""Regression tests for the Phase 4 CI workflow."""

import unittest
from pathlib import Path

from brain_core import ROOT

WORKFLOW = ROOT / ".github" / "workflows" / "brain.yml"


class WorkflowTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.text = WORKFLOW.read_text(encoding="utf-8")

    def test_matrix_covers_supported_pythons_and_operating_systems(self):
        self.assertIn("ubuntu-latest", self.text)
        self.assertIn("windows-latest", self.text)
        for version in ("3.11", "3.12", "3.13"):
            self.assertIn(f"'{version}'", self.text)
        self.assertIn("python-version: ${{ matrix.python }}", self.text)
        self.assertIn("fail-fast: false", self.text)

    def test_workflow_runs_the_release_checks(self):
        commands = (
            "python brain.py check",
            "python brain.py defense check",
            "python brain.py lint --all",
            "python brain.py scripts check",
            "python -m unittest discover -s tests",
            "bash brain guide",
        )
        for command in commands:
            self.assertIn(command, self.text)
