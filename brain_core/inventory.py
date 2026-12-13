"""Enumerate repository sources and decode documents for CLI readers."""

from pathlib import Path

from . import SECTIONS, section_path

SKIP_DIRS = {".git", ".freebuff", "dist", "node_modules", "__pycache__"}
NOTE_SECTIONS = tuple(
    section for section in SECTIONS if section not in {"docs", "writeups"}
)
NOTE_SUFFIXES = {
    ".md",
    ".txt",
    ".py",
    ".sh",
    ".ps1",
    ".c",
    ".php",
    ".js",
    ".sql",
    ".asp",
}
INDEX_NAMES = {"readme.md"}
SECTION_SUFFIXES = {
    "payloads": {".md", ".txt"},
    "scripts": NOTE_SUFFIXES - {".txt"},
}


def section_files(root: Path, section: str):
    """Yield indexable documents, including native source files.

    Payload directories also hold plain-text lists. Script inventory indexes
    are catalogs, not notes, so they stay out of this walk.
    """
    directory = section_path(root, section)
    if not directory.is_dir():
        return
    suffixes = SECTION_SUFFIXES.get(section, {".md"})
    for path in sorted(directory.rglob("*")):
        if not path.is_file() or path.suffix.casefold() not in suffixes:
            continue
        if section == "scripts" and path.name.casefold() in INDEX_NAMES:
            continue
        if any(part.startswith(".") or part in SKIP_DIRS
               for part in path.relative_to(directory).parts):
            continue
        if not path.is_symlink():
            yield path


def read_text(p: Path) -> str:
    """Read a file with the repository encoding fallbacks."""
    encodings = ("utf-8-sig", "cp1252", "latin-1")
    for enc in encodings:
        try:
            return _repair_text(p.read_text(encoding=enc))
        except UnicodeDecodeError:
            continue
        except OSError:
            return ""
    return ""


def _repair_text(text: str) -> str:
    replacements = {
        "\u00e2\u20ac\u201d": "\u2014",
        "\u00e2\u20ac\u201c": "\u2013",
        "\u00e2\u20ac\u2019": "'",
        "\u00e2\u20ac\u02dc": "'",
        "\u00e2\u20ac\u0153": '"',
        "\u00e2\u20ac\u009d": '"',
        "\u00e2\u20ac\u00a2": "\u2022",
        "\u00e2\u20ac\u00a6": "\u2026",
        "\u00e2\u2020\u2019": "\u2192",
        "\u00e2\u2030\u00a4": "\u2264",
        "\u00e2\u2030\u00a5": "\u2265",
        "\u00c2\u00a0": " ",
        "\u00c2\u00a7": "\u00a7",
        "\u00c2\u00b7": "\u00b7",
        "\u00c3\u2014": "\u00d7",
    }
    for bad, good in replacements.items():
        text = text.replace(bad, good)
    return text
