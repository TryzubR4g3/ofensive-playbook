"""Shared helpers for the CLI regression tests."""

import os
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]


class CommandTestCase(unittest.TestCase):
    """Run brain from a temporary directory to keep caches out."""

    def invoke(self, *args, expected=0, timeout=20):
        with tempfile.TemporaryDirectory() as temp:
            result = subprocess.run(
                [sys.executable, "-B", str(ROOT / "brain.py"), *args],
                cwd=temp,
                text=True,
                encoding="utf-8",
                capture_output=True,
                timeout=timeout,
                env={
                    **os.environ,
                    "BRAIN_CACHE_DIR": temp,
                    "PYTHONIOENCODING": "utf-8",
                },
            )
        if result.returncode != expected:
            raise AssertionError(
                f"brain {' '.join(args)} exited {result.returncode}, "
                f"expected {expected}\n{result.stderr}"
            )
        return result.stdout + result.stderr
