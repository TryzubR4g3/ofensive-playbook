"""Validate relative links and find notes without inbound references."""

from __future__ import annotations

import os
import re
from dataclasses import dataclass
from pathlib import Path

from .inventory import INDEX_NAMES, NOTE_SECTIONS, SKIP_DIRS, section_files
from .markdown import relative_links

H1 = re.compile(r"^#\s+(.+?)\s*$", re.MULTILINE)


@dataclass(frozen=True)
class BrokenLink:
    path: str
    line: int
    target: str

    def metadata(self) -> dict:
        """Return a JSON-ready broken-link record."""
        return {"path": self.path, "line": self.line, "target": self.target}


def markdown_files(root: Path):
    """Every Markdown file outside generated or vendor directories."""
    for parent, directories, files in os.walk(root):
        directories[:] = sorted(set(directories) - SKIP_DIRS)
        for filename in sorted(files):
            if filename.endswith(".md"):
                yield Path(parent, filename)


def _relative(path: Path, root: Path) -> str:
    """Return a repository-relative POSIX path."""
    try:
        return path.relative_to(root).as_posix()
    except ValueError:
        return str(path)


def iter_links(root: Path):
    """Yield ``(source, line, target)`` for every relative Markdown link."""
    for path in markdown_files(root):
        try:
            text = path.read_text(encoding="utf-8-sig", errors="replace")
        except OSError:
            continue
        for line, link in relative_links(text):
            yield path, line, link


def check_links(root: Path) -> list[BrokenLink]:
    """Return relative links whose target does not exist."""
    broken = []
    resolved_root = root.resolve()
    for path, line, link in iter_links(root):
        try:
            target = (path.parent / link).resolve()
        except (OSError, ValueError):
            continue
        if not target.is_relative_to(resolved_root) or not target.exists():
            broken.append(BrokenLink(_relative(path, root), line, link))
    return broken


def note_files(root: Path, section: str | None = None):
    """Reference notes, excluding section indexes."""
    sections = (section,) if section else NOTE_SECTIONS
    for name in sections:
        if name not in NOTE_SECTIONS:
            continue
        for path in section_files(root, name):
            if path.name.casefold() not in INDEX_NAMES:
                yield name, path


def _title(path: Path) -> str:
    """Read a note title, or use its file stem."""
    if path.suffix != ".md":
        return path.stem
    try:
        text = path.read_text(encoding="utf-8-sig", errors="replace")
    except OSError:
        return path.stem
    match = H1.search(text)
    return match[1].strip() if match else path.stem


def inbound_references(root: Path) -> dict[Path, list[tuple[str, int]]]:
    """Map every linked file to the Markdown files that reference it.

    Section indexes such as ``offensive/scripts/README.md`` are catalogs,
    not evidence that a note is reachable in context, so they do not count
    as inbound links.
    """
    inbound: dict[Path, list[tuple[str, int]]] = {}
    resolved_root = root.resolve()
    for path, line, link in iter_links(root):
        if path.name.casefold() in INDEX_NAMES:
            continue
        try:
            target = (path.parent / link).resolve()
        except (OSError, ValueError):
            continue
        if (
            not target.is_relative_to(resolved_root)
            or not target.is_file()
            or target == path.resolve()
        ):
            continue
        inbound.setdefault(target, []).append((_relative(path, root), line))
    return inbound


def orphan_notes(root: Path, section: str | None = None) -> list[dict]:
    """Notes that no Markdown file links to, with their section and title."""
    inbound = inbound_references(root)
    orphans = []
    for name, path in note_files(root, section):
        if path.resolve() in inbound:
            continue
        orphans.append(
            {
                "section": name,
                "path": _relative(path, root),
                "title": _title(path),
            }
        )
    return orphans


def orphan_counts(orphans: list[dict]) -> dict[str, int]:
    """Count orphans in each note section."""
    counts = {section: 0 for section in NOTE_SECTIONS}
    for note in orphans:
        counts[note["section"]] = counts.get(note["section"], 0) + 1
    return counts


def editorial_review(root: Path) -> dict:
    """List review candidates without treating them as broken documents."""
    by_title: dict[str, list[str]] = {}
    for _, path in note_files(root):
        title = _title(path).casefold()
        by_title.setdefault(title, []).append(_relative(path, root))
    return {
        "unlinked_notes": orphan_notes(root),
        "repeated_titles": {
            title: paths for title, paths in by_title.items() if len(paths) > 1
        },
    }
