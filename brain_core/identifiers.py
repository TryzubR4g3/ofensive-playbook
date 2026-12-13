"""Index CVE and CWE identifiers across notes, writeups and documentation."""

from __future__ import annotations

import re
from pathlib import Path

from . import SECTIONS, section_path
from .inventory import read_text, section_files

CVE = re.compile(r"CVE-\d{4}-\d{4,}", re.IGNORECASE)
CWE = re.compile(r"CWE-\d+", re.IGNORECASE)
IDS = re.compile(r"<!--\s*ids:\s*([^>]*?)\s*-->", re.IGNORECASE)
H1 = re.compile(r"^#\s+\S")


def collect(root: Path, identifier: str) -> list[dict]:
    """Return every line that mentions one identifier."""
    wanted = identifier.upper()
    boundary = re.compile(
        rf"(?<![A-Z0-9-]){re.escape(wanted)}(?![0-9])"
    )
    matches = []
    for section in SECTIONS:
        for path in section_files(root, section):
            try:
                lines = read_text(path).splitlines()
            except OSError:
                continue
            for number, line in enumerate(lines, 1):
                if IDS.search(line):
                    continue
                if boundary.search(line.upper()):
                    matches.append(
                        {
                            "identifier": wanted,
                            "section": section,
                            "path": path.relative_to(root).as_posix(),
                            "line": number,
                            "text": line.strip(),
                        }
                    )
    return matches


def add_ids(root: Path) -> list[str]:
    """Add an `ids:` comment to exploit notes that cite identifiers."""
    changed = []
    directory = section_path(root, "exploits")
    if not directory.is_dir():
        return changed
    for path in sorted(directory.rglob("*.md")):
        if not path.is_file():
            continue
        with path.open("r", encoding="utf-8-sig", newline="") as handle:
            text = handle.read()
        if IDS.search(text):
            continue
        identifiers = sorted(
            {match.upper() for match in CVE.findall(text)}
            | {match.upper() for match in CWE.findall(text)}
        )
        if not identifiers:
            continue
        lines = text.splitlines(keepends=True)
        index = next(
            (i for i, line in enumerate(lines) if H1.match(line)), None
        )
        if index is None:
            continue
        newline = "\r\n" if lines[index].endswith("\r\n") else "\n"
        lines.insert(
            index + 1,
            f"{newline}<!-- ids: {', '.join(identifiers)} -->{newline}",
        )
        with path.open("w", encoding="utf-8", newline="") as handle:
            handle.write("".join(lines))
        changed.append(path.relative_to(root).as_posix())
    return changed
