"""Describe the library using source metadata and explicit Markdown links."""

import posixpath
import re
from collections import defaultdict
from pathlib import PurePosixPath

from .audit import END, REPORT_STATUS, START
from .catalog import TAGS
from .markdown import relative_links

TYPES = {
    "techniques": "technique",
    "tools": "tool",
    "playbooks": "playbook",
    "writeups": "case",
    "scripts": "source",
    "docs": "guide",
}
PLATFORM = re.compile(r"^- \*\*Platform\*\* (.+)$", re.MULTILINE)


def describe(source: str, section: str, text: str) -> dict:
    """Extract only metadata declared by the document, excluding examples."""
    path = PurePosixPath(source)
    kind = path.parent.name if section == "defense" else section
    report = text.partition(START)[2].partition(END)[0]
    if section != "writeups":
        report = ""
    status = REPORT_STATUS.search(report)
    platform = PLATFORM.search(report)
    header = text.strip().split("\n\n", 2)
    tags = TAGS.fullmatch(header[1]) if len(header) > 1 else None
    if path.name.casefold() == "readme.md":
        kind = "index"
    return {
        "source": source,
        "type": TYPES.get(kind, kind),
        "status": status[1] if status else "",
        "platform": platform[1] if platform else "",
        "tags": tags[1] if tags else "",
        "links": [url for _, url in relative_links(text)],
    }


def connect_documents(pages: dict[str, dict]) -> None:
    """Collect backlinks from explicitly linked documents in this export."""
    by_path = {page["source"]: url for url, page in pages.items()}
    incoming = defaultdict(set)
    for url, page in pages.items():
        parent = posixpath.dirname(page["source"])
        for link in page.pop("links", []):
            target = by_path.get(posixpath.normpath(posixpath.join(
                parent, link
            )))
            if target and target != url and page.get("type") != "index":
                incoming[target].add(url)
    for url, sources in incoming.items():
        pages[url]["incoming"] = sorted(
            ((pages[key]["title"], key) for key in sources),
            key=lambda row: (row[0].casefold(), row[1]),
        )
