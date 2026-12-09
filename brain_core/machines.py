"""Group reference notes by the machine on their `Used on:` line."""

from __future__ import annotations

import re
from dataclasses import dataclass
from pathlib import Path

from .aliases import key as machine_key, suggestions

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
    from .legacy import iter_category, read_text, relpath

    entries: list[MachineEntry] = []
    for section in SECTIONS:
        for path in iter_category(section):
            if path.suffix not in {".md", ".txt"}:
                continue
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
                            relpath(path).replace("\\", "/"),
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


def _writeups_for(root: Path, machine: str) -> list[str]:
    """Find writeups whose filename matches a machine."""
    wanted = machine_key(machine)
    found = []
    writeups = root / "writeups"
    if not writeups.is_dir():
        return found
    for path in sorted(writeups.rglob("*.md")):
        if path.is_file() and machine_key(path.stem) == wanted:
            found.append(path.relative_to(root).as_posix())
    return found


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
    from .legacy import CATEGORY_ORDER

    ordered = sorted(
        group,
        key=lambda entry: (
            CATEGORY_ORDER.get(entry.section, 99),
            entry.path,
            entry.line,
        ),
    )
    return {
        "found": True,
        "machine": display,
        "entries": [entry.metadata() for entry in ordered],
        "writeups": _writeups_for(root, display),
    }


def machine_listing(root: Path) -> list[dict]:
    """One row per machine with its note count, ordered by name."""
    index = machine_index(collect_entries(root))
    rows = []
    for group in index.values():
        rows.append(
            {
                "machine": group[0].machine,
                "notes": len(group),
                "writeups": len(_writeups_for(root, group[0].machine)),
            }
        )
    rows.sort(key=lambda row: row["machine"].casefold())
    return rows
