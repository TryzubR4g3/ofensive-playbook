"""Compare offensive families with the defensive catalog."""

from __future__ import annotations

import re
from dataclasses import dataclass
from pathlib import Path

from . import section_path
from .catalog import load_notes, normalize
from .markdown import relative_links

CWE = re.compile(r"CWE-\d+", re.IGNORECASE)
BASES = ("exploits", "techniques")


@dataclass(frozen=True)
class Family:
    name: str
    notes: int
    tokens: frozenset[str]
    links: frozenset[str]
    cwes: frozenset[str]


@dataclass(frozen=True)
class CoverageRow:
    family: str
    notes: int
    control: str | None
    score: int
    status: str
    controls: tuple[str, ...] = ()

    def metadata(self) -> dict:
        """Return a JSON-ready coverage row."""
        return {
            "family": self.family,
            "notes": self.notes,
            "control": self.control,
            "controls": list(self.controls),
            "score": self.score,
            "status": self.status,
        }


def _read(path: Path) -> str:
    """Read a note and replace invalid bytes."""
    return path.read_text(encoding="utf-8-sig", errors="replace")


def collect_families(root: Path) -> list[Family]:
    """Build one family per exploit or technique subdirectory."""
    families: list[Family] = []
    for base in BASES:
        directory = section_path(root, base)
        if not directory.is_dir():
            continue
        for folder in sorted(directory.iterdir()):
            if not folder.is_dir():
                continue
            files = [path for path in folder.rglob("*.md") if path.is_file()]
            if not files:
                continue
            links: set[str] = set()
            cwes: set[str] = set()
            for path in files:
                text = _read(path)
                cwes.update(match.upper() for match in CWE.findall(text))
                for _, link in relative_links(text):
                    try:
                        target = (path.parent / link).resolve()
                        target.relative_to(
                            section_path(root, "defense").resolve()
                        )
                    except (OSError, ValueError):
                        continue
                    if target.is_file():
                        links.add(
                            target.relative_to(root.resolve()).as_posix()
                        )
            tokens = frozenset(normalize(folder.name).split())
            families.append(
                Family(
                    f"offensive/{base}/{folder.name}",
                    len(files),
                    tokens,
                    frozenset(links),
                    frozenset(cwes),
                )
            )
    return families


def build_coverage(families: list[Family], notes) -> list[CoverageRow]:
    """Classify a family as covered, inferred or missing."""
    notes = tuple(notes)
    note_tokens = {
        note.id: set(
            normalize(
                " ".join((note.title, note.id, *note.tags, note.summary))
            ).split()
        )
        for note in notes
    }
    note_ids = {note.path: note.id for note in notes}
    rows = []
    for family in families:
        scores = {}
        for note in notes:
            score = len(family.tokens & note_tokens[note.id])
            if family.cwes & {tag.upper() for tag in note.tags}:
                score += 3
            scores[note.id] = score
        direct = sorted(
            note_ids[path] for path in family.links if path in note_ids
        )
        best, best_score = max(
            scores.items(),
            key=lambda item: (item[1], item[0]),
            default=(None, 0),
        )
        if direct:
            rows.append(
                CoverageRow(
                    family.name,
                    family.notes,
                    direct[0],
                    scores[direct[0]],
                    "covered",
                    tuple(direct),
                )
            )
        elif best_score:
            rows.append(
                CoverageRow(
                    family.name, family.notes, best, best_score, "inferred"
                )
            )
        else:
            rows.append(
                CoverageRow(family.name, family.notes, None, 0, "missing")
            )
    rows.sort(key=lambda row: (-row.notes, row.family))
    return rows


def coverage_report(root: Path) -> list[CoverageRow]:
    """Build coverage rows for the repository."""
    return build_coverage(collect_families(root), load_notes(root).values())
