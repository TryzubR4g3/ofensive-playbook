"""Group reference notes by the machine on their `Used on:` line."""

from __future__ import annotations

import re
from dataclasses import dataclass
from pathlib import Path

from . import SECTIONS as ALL_SECTIONS
from .aliases import key as machine_key, suggestions
from .inventory import read_text, section_files

SECTIONS = (
    "tools",
    "techniques",
    "exploits",
    "payloads",
    "privesc",
    "playbooks",
    "scripts",
)
HEADING = re.compile(r"^(#{1,6})\s+(.+?)\s*$")
USED_ON = re.compile(r"^\s*Used on:\s*(.+?)\s*$")
BOLD = re.compile(r"\*\*(.+?)\*\*")


@dataclass(frozen=True)
class MachineEntry:
    machine: str
    section: str
    path: str
    line: int
    heading: str
    text: str

    def metadata(self) -> dict:
        """Return a JSON-ready machine entry."""
        return {
            "machine": self.machine,
            "section": self.section,
            "path": self.path,
            "line": self.line,
            "heading": self.heading,
            "text": self.text,
        }


def collect_entries(root: Path) -> list[MachineEntry]:
    """Parse `Used on: **Machine**` lines with file and heading."""
    entries: list[MachineEntry] = []
    for section in SECTIONS:
        for path in section_files(root, section):
            heading = ""
            try:
                lines = read_text(path).splitlines()
            except OSError:
                continue
            for number, line in enumerate(lines, 1):
                title = HEADING.match(line)
                if title:
                    heading = title[2].strip()
                    continue
                used = USED_ON.match(line)
                if not used:
                    continue
                for name in BOLD.findall(used[1]):
                    name = name.strip()
                    if (
                        not name
                        or name.startswith("<")
                        or name.casefold() in {"machine", "machinename"}
                    ):
                        continue
                    entries.append(
                        MachineEntry(
                            name,
                            section,
                            path.relative_to(root).as_posix(),
                            number,
                            heading,
                            line.strip(),
                        )
                    )
    return entries


def machine_index(
    entries: list[MachineEntry],
) -> dict[str, list[MachineEntry]]:
    """Group entries by normalized machine name."""
    index: dict[str, list[MachineEntry]] = {}
    for entry in entries:
        index.setdefault(machine_key(entry.machine), []).append(entry)
    return index


def _writeup_index(root: Path) -> dict[str, list[str]]:
    """Group each writeup once, preserving duplicate names across labs."""
    index: dict[str, list[str]] = {}
    for path in section_files(root, "writeups"):
        key = machine_key(path.stem)
        index.setdefault(key, []).append(path.relative_to(root).as_posix())
    return index


def machine_report(root: Path, name: str) -> dict:
    """Collect one machine's notes and writeup, or suggest names."""
    entries = collect_entries(root)
    index = machine_index(entries)
    wanted = machine_key(name)
    if wanted not in index:
        names = sorted({entry.machine for entry in entries})
        return {
            "found": False,
            "machine": name,
            "suggestions": suggestions(name, names),
            "entries": [],
            "writeups": [],
        }
    group = index[wanted]
    display = group[0].machine

    ordered = sorted(
        group,
        key=lambda entry: (
            ALL_SECTIONS.index(entry.section),
            entry.path,
            entry.line,
        ),
    )
    return {
        "found": True,
        "machine": display,
        "entries": [entry.metadata() for entry in ordered],
        "writeups": _writeup_index(root).get(wanted, []),
    }


def machine_listing(root: Path) -> list[dict]:
    """One row per machine with its note count, ordered by name."""
    index = machine_index(collect_entries(root))
    writeups = _writeup_index(root)
    rows = []
    for key, group in index.items():
        rows.append(
            {
                "machine": group[0].machine,
                "notes": len({entry.path for entry in group}),
                "mentions": len(group),
                "writeups": len(writeups.get(key, [])),
            }
        )
    rows.sort(key=lambda row: row["machine"].casefold())
    return rows
