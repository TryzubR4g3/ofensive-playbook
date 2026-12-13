"""Load, validate and rank the curated defensive Markdown collection."""

from __future__ import annotations

import re
import unicodedata
from dataclasses import dataclass
from pathlib import Path

from . import section_path
from .markdown import relative_links

NOTE_TYPES = {
    "technique": "techniques",
    "tool": "tools",
    "playbook": "playbooks",
}
TAGS = re.compile(r"<!-- tags: (.+) -->")
SLUG = re.compile(r"[a-z0-9]+(?:-[a-z0-9]+)*")
# Spaces also accept the folded form used by existing ranking callers.
IDENTIFIER = re.compile(
    r"\b(?:cwe[- ]\d+|cve[- ]\d{4}[- ]\d{4,}|api\d+[: -]\d{4})\b",
    re.IGNORECASE,
)


@dataclass(frozen=True)
class Note:
    id: str
    type: str
    title: str
    summary: str
    tags: tuple[str, ...]
    path: str
    body: str

    def metadata(self) -> dict:
        """Return a JSON-ready copy of the note metadata."""
        return {
            "id": self.id,
            "type": self.type,
            "title": self.title,
            "summary": self.summary,
            "tags": self.tags,
            "path": self.path,
        }


def load_notes(root: Path) -> dict[str, Note]:
    """Load and validate every curated defensive note."""
    notes = {}
    for kind, folder in NOTE_TYPES.items():
        directory = section_path(root, "defense") / folder
        for path in sorted(directory.glob("*.md")):
            if not path.is_file() or path.resolve().parent != directory:
                continue
            relative_path = path.relative_to(root).as_posix()
            parts = (
                path.read_text(encoding="utf-8-sig").strip().split("\n\n", 2)
            )
            tag_line = TAGS.fullmatch(parts[1]) if len(parts) == 3 else None
            if not tag_line or not re.fullmatch(r"# \S[^\n]*", parts[0]):
                raise ValueError(
                    f"{relative_path} must start with a title, "
                    "tags and summary"
                )
            if not SLUG.fullmatch(path.stem) or path.stem in notes:
                raise ValueError(
                    f"Invalid or duplicate note ID in {relative_path}"
                )
            title, _, body = parts
            tags = tuple(tag.strip() for tag in tag_line[1].split(","))
            summary = " ".join(body.split("\n\n", 1)[0].split())
            if not all(tags) or not summary or summary.startswith("#"):
                raise ValueError(f"Missing tags or summary in {relative_path}")
            notes[path.stem] = Note(
                path.stem, kind, title[2:], summary, tags, relative_path, body
            )
    return notes


def normalize(text: str) -> str:
    """Fold case, accents and punctuation for search matching."""
    decomposed = unicodedata.normalize("NFKD", text.casefold())
    folded = "".join(
        char for char in decomposed if not unicodedata.combining(char)
    )
    return " ".join(re.findall(r"[^\W_]+", folded))


def rank_notes(notes, query: str, kind: str | None = None) -> list[Note]:
    """Return all matching notes, preferring exact IDs, titles and tags."""
    candidates = [note for note in notes if not kind or note.type == kind]
    query = normalize(query)
    if not query:
        return sorted(candidates, key=lambda note: note.id)
    terms = set(query.split())
    identifiers = set(IDENTIFIER.findall(query))
    ranked = []
    for note in candidates:
        title = normalize(note.title)
        slug = normalize(note.id)
        aliases = {normalize(tag) for tag in note.tags}
        titles = set((title + " " + slug).split())
        tags = set(" ".join(aliases).split())
        body = note.body.partition("\n## References")[0]
        content = set(normalize(body).split())
        if not terms <= titles | tags | content:
            continue
        if identifiers:
            # Inspect each original field before punctuation folding can
            # join parts of unrelated identifiers or adjoining lines.
            found = {
                normalize(match)
                for field in (note.title, note.id, *note.tags, body)
                for match in IDENTIFIER.findall(field)
            }
            if not identifiers <= found:
                continue
        score = (
            6 * len(terms & titles)
            + 4 * len(terms & tags)
            + len(terms & content)
        )
        # Match quality precedes token frequency, even for long queries.
        priority = 2
        if query in (slug, title):
            priority = 0
        elif query in aliases:
            priority = 1
        ranked.append((priority, -score, note.id, note))
    ranked.sort(key=lambda hit: hit[:3])
    return [hit[3] for hit in ranked]


def match_reason(note: Note, query: str) -> str:
    """Explain the highest-priority field in a ranked catalog result."""
    query = normalize(query)
    if not query:
        return "Catalog listing"
    if query in (normalize(note.id), normalize(note.title)):
        return "Exact title or ID"
    if query in {normalize(tag) for tag in note.tags}:
        return "Exact tag"
    if IDENTIFIER.search(query):
        return "Complete identifier"
    return "Matching terms in title, tags or text"


def check_notes(root: Path, notes) -> list[str]:
    """Return link and structure errors in the catalog."""
    known_paths = {root / note.path for note in notes.values()}
    errors = []
    for note in notes.values():
        path = root / note.path
        if "\n## References\n" not in note.body:
            errors.append(f"{note.path} is missing the References section")
        for _, link in relative_links(note.body):
            if (path.parent / link).resolve() not in known_paths:
                errors.append(f"{note.path} links to an unknown note ({link})")
    return errors
