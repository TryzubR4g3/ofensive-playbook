"""Syntax-check the standalone extracts under `offensive/scripts/`."""

from __future__ import annotations

import shutil
import subprocess
from pathlib import Path

from . import section_path

LANGUAGES = {
    ".py": "python",
    ".sh": "bash",
    ".js": "javascript",
    ".php": "php",
}

# Suffixes checked by an external parser and the arguments it needs.
EXTERNAL = {
    ".sh": ("bash", ["-n"]),
    ".js": ("node", ["--check"]),
    ".php": ("php", ["-l"]),
}

# Decompiler output kept as evidence, not as an executable Python 3 program.
SKIPPED = {"offensive/scripts/bytecode-analysis/output.py"}


def _run(command: list[str]) -> tuple[bool, str]:
    """Run a syntax checker and return its status and first error."""
    try:
        result = subprocess.run(
            command, capture_output=True, text=True, timeout=20
        )
    except (OSError, subprocess.SubprocessError) as error:
        return False, str(error)
    output = (result.stderr or result.stdout).strip().splitlines()
    return result.returncode == 0, output[0] if output else ""


def check_scripts(root: Path) -> list[dict]:
    """Run the available syntax checker for each extract."""
    results = []
    directory = section_path(root, "scripts")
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
                compile(
                    path.read_text(encoding="utf-8-sig"), str(path), "exec"
                )
            except (SyntaxError, OSError) as error:
                status, detail = "failed", str(error)
        else:
            tool, options = EXTERNAL[path.suffix]
            executable = shutil.which(tool)
            if not executable:
                status, detail = "skipped", f"{tool} not available"
            else:
                # Windows can resolve a bare name to the WSL launcher
                # even when Git Bash comes first on PATH.
                ok, detail = _run([executable, *options, str(path)])
                status = "ok" if ok else "failed"
        results.append(
            {
                "path": relative,
                "language": language,
                "status": status,
                "detail": detail,
            }
        )
    return results
