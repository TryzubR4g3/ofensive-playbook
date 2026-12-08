"""Scaffold writeup reports and lint their structure."""

from __future__ import annotations

import os
import re
from pathlib import Path

from .audit import END, REPORT_STATUS, SECTIONS, START
from .markdown import relative_links

USED_ON = re.compile(r"^\s*Used on:\s*(.+?)\s*$")
USED_ON_VALID = re.compile(r"^(\*\*[^*]+\*\*)(,\s*\*\*[^*]+\*\*)*$")


def create_writeup(
    root: Path,
    target: str,
    platform: str | None = None,
    difficulty: str = "Medium",
    status: str = "Documented",
    title: str | None = None,
) -> Path:
    """Create a writeup skeleton with a valid report block."""
    target = target.replace("\\", "/").strip("/")
    if target.endswith(".md"):
        target = target[:-3]
    if not target or ".." in target.split("/"):
        raise ValueError("writeup path must stay inside writeups/")
    if status not in {"Documented", "Limited detail"}:
        raise ValueError("status must be Documented or Limited detail")
    destination = root / "writeups" / f"{target}.md"
    if destination.exists():
        raise FileExistsError(f"{destination.relative_to(root).as_posix()} already exists")
    platform = platform or target.split("/")[0]
    title = title or target.rsplit("/", 1)[-1].replace("-", " ").replace("_", " ")
    reference = os.path.relpath(
        root / "defense" / "techniques" / "input-boundaries.md", destination.parent
    ).replace("\\", "/")
    content = f"""# {title}

<!-- brain:report -->
- **Platform** {platform}
- **Difficulty** {difficulty}
- **Source status** {status}

## Report overview

Describe the case context and the controls under review.

## Defensive takeaways

- Identify a control or evidence to verify.

## Defensive references

- [Input and interpreter boundaries]({reference})

<!-- /brain:report -->

## Original writeup

Record the lab steps, commands and captured output here.
"""
    destination.parent.mkdir(parents=True, exist_ok=True)
    destination.write_text(content, encoding="utf-8")
    return destination


def lint_text(root: Path, path: Path, text: str) -> list[dict]:
    """Return errors and warnings for one writeup."""
    issues: list[dict] = []

    def add(severity: str, line: int, message: str) -> None:
        issues.append({"severity": severity, "line": line, "message": message})

    before, start, rest = text.partition(START)
    report, end, original = rest.partition(END)
    if not start:
        add("error", 1, "missing brain:report block")
    elif not end:
        add("error", 1, "report block has no closing marker")
    else:
        if not REPORT_STATUS.search(report):
            add("error", 1, "report block needs a Source status of Documented or Limited detail")
        if not re.search(r"^- \*\*Platform\*\* \S", report, re.MULTILINE):
            add("error", 1, "report block needs a Platform line")
        for section in SECTIONS:
            if f"\n{section}\n" not in report:
                add("error", 1, f"report block is missing {section}")
        links = list(relative_links(report))
        if not links:
            add("error", 1, "report block needs at least one defensive reference")
        for number, link in links:
            target = (path.parent / link).resolve()
            try:
                target.relative_to((root / "defense").resolve())
            except ValueError:
                add("error", number, f"reference is outside defense/: {link}")
                continue
            if not target.is_file():
                add("error", number, f"missing defensive reference: {link}")
        if before.strip() and not original.strip():
            add("warning", 1, "original writeup is empty after the report block")

    for number, link in relative_links(text):
        if (path.parent / link).resolve().exists():
            continue
        add("error", number, f"missing relative link: {link}")

    in_code = False
    for number, line in enumerate(text.splitlines(), 1):
        stripped = line.strip()
        if stripped.startswith("```"):
            if not in_code:
                language = stripped[3:].strip()
                if not language:
                    add("warning", number, "fenced block has no language label")
                in_code = True
            else:
                in_code = False
            continue
        if in_code:
            continue
        match = USED_ON.match(line)
        if match and not USED_ON_VALID.fullmatch(match[1].strip()):
            add("warning", number, "Used on: must contain bold machine names only")

    return issues


def lint_file(root: Path, path: Path) -> list[dict]:
    return lint_text(root, path, path.read_text(encoding="utf-8-sig", errors="replace"))


def lint_all(root: Path) -> list[dict]:
    results = []
    for path in sorted((root / "writeups").rglob("*.md")):
        if not path.is_file():
            continue
        for issue in lint_file(root, path):
            results.append({"path": path.relative_to(root).as_posix(), **issue})
    return results
