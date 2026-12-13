"""Core modules behind the brain command."""

from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent

# Every logical section the CLI reads, lists or exports, in display order.
SECTIONS = (
    "tools",
    "techniques",
    "exploits",
    "payloads",
    "privesc",
    "playbooks",
    "scripts",
    "defense",
    "docs",
    "writeups",
)

# Physical location of every section after the offensive/defensive split.
SECTION_PATHS = {
    "tools": ("offensive", "tools"),
    "techniques": ("offensive", "techniques"),
    "exploits": ("offensive", "exploits"),
    "payloads": ("offensive", "payloads"),
    "privesc": ("offensive", "privesc"),
    "playbooks": ("offensive", "playbooks"),
    "scripts": ("offensive", "scripts"),
    "defense": ("defensive",),
    "docs": ("docs",),
    "writeups": ("offensive", "writeups"),
}
CONTENT_PARTS = ("offensive", "defensive")


def section_path(root: Path, section: str) -> Path:
    """Return the physical directory of one logical section."""
    return root.joinpath(*SECTION_PATHS[section])
