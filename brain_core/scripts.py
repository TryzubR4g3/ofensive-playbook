"""Syntax-check the standalone extracts under `scripts/`."""

from __future__ import annotations

import shutil
import subprocess
from pathlib import Path

LANGUAGES = {
    ".py": "python",
    ".sh": "bash",
    ".js": "javascript",
    ".php": "php",
}

# Decompiler output kept as evidence, not as an executable Python 3 program.
SKIPPED = {"scripts/bytecode-analysis/output.py"}


def _run(command: list[str]) -> tuple[bool, str]:
    try:
        result = subprocess.run(command, capture_output=True, text=True, timeout=20)
    except (OSError, subprocess.SubprocessError) as error:
        return False, str(error)
    output = (result.stderr or result.stdout).strip().splitlines()
    return result.returncode == 0, output[0] if output else ""


def check_scripts(root: Path) -> list[dict]:
    """Run the available syntax checker for each extract and report its status."""
    results = []
    directory = root / "scripts"
    if not directory.is_dir():
        return results
    for path in sorted(directory.rglob("*")):
        if not path.is_file() or path.suffix not in LANGUAGES:
            continue
        language = LANGUAGES[path.suffix]
        relative = path.relative_to(root).as_posix()
        status, detail = "ok", ""
        if relative in SKIPPED:
            status, detail = "skipped", "recorded artifact, not executable"
        elif path.suffix == ".py":
            try:
                compile(path.read_text(encoding="utf-8-sig"), str(path), "exec")
            except (SyntaxError, OSError) as error:
                status, detail = "failed", str(error)
        elif path.suffix == ".sh":
            if not shutil.which("bash"):
                status, detail = "skipped", "bash not available"
            else:
                ok, detail = _run(["bash", "-n", str(path)])
                status = "ok" if ok else "failed"
        elif path.suffix == ".js":
            if not shutil.which("node"):
                status, detail = "skipped", "node not available"
            else:
                ok, detail = _run(["node", "--check", str(path)])
                status = "ok" if ok else "failed"
        elif path.suffix == ".php":
            if not shutil.which("php"):
                status, detail = "skipped", "php not available"
            else:
                ok, detail = _run(["php", "-l", str(path)])
                status = "ok" if ok else "failed"
        results.append({
            "path": relative,
            "language": language,
            "status": status,
            "detail": detail,
        })
    return results
