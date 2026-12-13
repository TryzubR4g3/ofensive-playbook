"""Render the Markdown knowledge base as a static HTML site."""

from __future__ import annotations

import hashlib
import json
import os
import shutil
from functools import lru_cache
from html.parser import HTMLParser
from pathlib import Path
from urllib.parse import unquote, urlsplit

from . import CONTENT_PARTS, SECTIONS, section_path
from . import web_rules
from .detections import ENGINES, load_detections
from .library import connect_documents, describe
from .web_markdown import (
    CODE_LANGUAGES, page_title, plain_text, render_markdown,
)
from .web_pages import (
    ROOT_LABELS,
    ROOT_PAGES,
    directory_index,
    directory_page,
    document_body,
    render_page,
    workspace,
)

WEB = Path(__file__).with_name("web")


def _read(path: Path) -> str:
    """Read a Markdown file as UTF-8."""
    return path.read_text(encoding="utf-8-sig", errors="replace")


def _validate_output(root: Path, out: Path) -> None:
    """Keep generated files outside repository sources and their parents."""
    resolved_root = root.resolve()
    resolved_out = out.resolve()
    if resolved_out != Path(os.path.abspath(out)):
        raise ValueError("choose a direct output path without symbolic links")
    if resolved_out.parent == resolved_out:
        raise ValueError("a filesystem root cannot be an output directory")
    if resolved_out == resolved_root or resolved_root.is_relative_to(
        resolved_out
    ):
        raise ValueError(
            "the repository and its parents cannot be output directories")
    if resolved_out.is_relative_to(resolved_root):
        first = resolved_out.relative_to(resolved_root).parts[0]
        if first.startswith(".") or first in CONTENT_PARTS or first in {
            "docs",
            "brain_core",
            "tests",
        }:
            raise ValueError(
                "a source directory cannot hold build output. Choose dist/ or "
                "another output path"
            )


def clean_site(root: Path, out: Path) -> None:
    """Remove the validated output before a clean rebuild."""
    _validate_output(root, out)
    resolved_out = out.resolve()
    if resolved_out.exists():
        if not resolved_out.is_dir():
            raise ValueError(f"output is not a directory: {resolved_out}")
        shutil.rmtree(resolved_out)


class _LinkParser(HTMLParser):
    """Collect href and src values from one generated page."""

    def __init__(self) -> None:
        super().__init__(convert_charrefs=True)
        self.links: list[str] = []
        self.ids: set[str] = set()

    def handle_starttag(self, tag, attrs) -> None:
        for name, value in attrs:
            if name in {"href", "src", "data-unresolved"} and value:
                self.links.append(value)
            elif name == "id" and value:
                self.ids.add(value)


def check_site(out: Path) -> list[dict]:
    """Return broken internal links in a generated site."""
    out = out.resolve()
    pages = sorted(out.rglob("*.html"))
    broken: list[dict] = []
    documents = {}

    @lru_cache(maxsize=None)
    def target_for(parent: Path, path: str) -> Path:
        if path.startswith("/"):
            target = out / path.lstrip("/")
        else:
            target = parent / path
        target = target.resolve()
        return target / "index.html" if target.is_dir() else target

    def valid(page: Path, link: str) -> bool:
        try:
            parts = urlsplit(link.strip())
            if parts.scheme or parts.netloc:
                return True
            path = unquote(parts.path)
            target = target_for(page.parent, path) if path else page
            if not target.is_relative_to(out):
                return False
            if target in documents:
                fragment = unquote(parts.fragment)
                return not fragment or fragment in documents[target].ids
            return target.is_file()
        except (ValueError, OSError):
            return False

    for page in pages:
        parser = _LinkParser()
        try:
            parser.feed(page.read_text(encoding="utf-8", errors="replace"))
        except OSError:
            broken.append(
                {"page": str(page), "target": "unreadable page"}
            )
            continue
        documents[page] = parser

    # Collect every heading before checking links into later documents.
    for page, document in documents.items():
        for link in document.links:
            if not valid(page, link):
                broken.append(
                    {
                        "page": page.relative_to(out).as_posix(),
                        "target": link,
                    }
                )
    index = out / "search-index.json"
    try:
        entries = json.loads(index.read_text(encoding="utf-8"))
    except (OSError, ValueError):
        broken.append(
            {
                "page": "search-index.json",
                "target": "missing or invalid",
            }
        )
    else:
        if not isinstance(entries, list):
            broken.append(
                {"page": "search-index.json", "target": "not a list"}
            )
        else:
            for entry in entries:
                if not isinstance(entry, dict):
                    broken.append(
                        {
                            "page": "search-index.json",
                            "target": "bad entry",
                        }
                    )
                    continue
                url = str(entry.get("url", ""))
                target = (out / url).resolve()
                if not target.is_relative_to(out) or not target.is_file():
                    broken.append({"page": "search-index.json", "target": url})
    return broken


PUBLIC_ASSETS = set(CODE_LANGUAGES) | {
    ".txt", ".png", ".jpg", ".jpeg", ".gif", ".webp", ".pdf"}


def _public_files(directory: Path):
    """Skip private files, caches and links outside a published collection."""
    if directory.is_symlink() or directory.resolve() != directory.absolute():
        return
    for source in sorted(directory.rglob("*")):
        parts = source.relative_to(directory).parts
        if any(p.startswith(".") or p == "__pycache__" for p in parts):
            continue
        if source.is_file() and source.resolve() == source.absolute():
            yield source


def _markdown_page(source: Path, section: str, root: Path) -> dict:
    text = _read(source)
    return {
        "title": page_title(text, source.stem),
        "section": section,
        "text": plain_text(text),
        **describe(source.relative_to(root).as_posix(), section, text),
        "html": render_markdown(text),
    }


def _collect_documents(root: Path) -> tuple[dict, list[Path]]:
    """Read each published document once for the reader and search index."""
    pages: dict[str, dict] = {}
    copies = []
    for section in SECTIONS:
        directory = section_path(root, section)
        if not directory.is_dir():
            continue
        for source in _public_files(directory):
            suffix = source.suffix.lower()
            if suffix == ".md":
                path = source.relative_to(root).with_suffix(".html")
                pages[path.as_posix()] = _markdown_page(source, section, root)
                continue
            if suffix in PUBLIC_ASSETS:
                copies.append(source)
            if suffix not in CODE_LANGUAGES and suffix != ".txt":
                continue
            relative = source.relative_to(root).as_posix() + ".html"
            code = _read(source)
            pages[relative] = {
                "title": source.name,
                "section": section,
                "kind": "source",
                "type": "source",
                "source": source.relative_to(root).as_posix(),
                "language": CODE_LANGUAGES.get(suffix, "Text"),
                "lines": len(code.splitlines()),
                "code": code,
                "text": " ".join(code.split()),
            }

    for name in ROOT_PAGES:
        source = root / name
        if not source.is_file() or source.is_symlink():
            continue
        relative = source.with_suffix(".html").name
        pages[relative] = _markdown_page(source, "root", root)
    connect_documents(pages)
    # One policy may contain several rules. Keep a single raw download
    # and a stable, individually searchable page for each native ID.
    for rule in load_detections(root):
        source = root / rule.source
        if source not in copies:
            copies.append(source)
        url = f"defensive/rules/{rule.engine}/{rule.identifier}.html"
        if url in pages:
            raise ValueError(f"duplicate output page: {url}")
        label = ENGINES[rule.engine][0]
        pages[url] = {
            **rule.metadata(), "section": "defense", "type": "rule",
            "platform": label, "status": rule.mode, "code": rule.code,
            "tags": f"{rule.engine}, {rule.mode}" + (
                ", elk" if rule.engine == "elastic" else ""
            ),
            "text": f"{label} {rule.identifier} {rule.code}",
            "guide": web_rules.GUIDE in pages,
            "application_guide": web_rules.APPLICATION_GUIDE in pages
            and "bb.schema" in rule.code,
            "host_guide": web_rules.has_host_case(rule.identifier, pages),
        }
    return pages, copies


def _write_assets(out: Path, index_text: str) -> str:
    """Keep local asset URLs in sync with their contents and search index."""
    sources = {
        name: _read(WEB / name)
        for name in ("style.css", "reader.js", "search.js", "library.js",
                     "ranking.js")
    }
    content = "\0".join([*sources.values(), index_text])
    version = hashlib.sha1(content.encode("utf-8")).hexdigest()[:10]
    assets = out / "assets"
    assets.mkdir(exist_ok=True)
    for name, source in sources.items():
        (assets / name).write_text(
            source.replace("__VERSION__", version), encoding="utf-8"
        )
    return version


def export_site(root: Path, out: Path) -> dict:
    """Write the static site and return its page and index counts."""
    _validate_output(root, out)
    if out.exists() and any(
        path.is_symlink() or getattr(path, "is_junction", lambda: False)()
        for path in out.rglob("*")
    ):
        raise ValueError("the output directory contains filesystem links")
    out.mkdir(parents=True, exist_ok=True)
    pages, copies = _collect_documents(root)
    refs = {name[:-3] + ".html": label for name, label in ROOT_LABELS.items()
            if name[:-3] + ".html" in pages}
    counts = {
        section: sum(
            1 for page in pages.values() if page["section"] == section
        )
        for section in SECTIONS
    }
    index = [
        {
            "title": page["title"],
            "section": page["section"],
            "url": relative,
            "tags": page.get("tags", ""),
            "type": page["type"],
            "platform": page.get("platform", ""),
            "status": page.get("status", ""),
            "engine": page.get("engine", ""),
            "text": page["text"],
        }
        for relative, page in sorted(pages.items())
    ]
    index_text = json.dumps(index, ensure_ascii=False)
    version = _write_assets(out, index_text)

    for relative, page in pages.items():
        depth = relative.count("/")
        prefix = "../" * depth
        body = document_body(relative, page, prefix)
        target = out / relative
        target.parent.mkdir(parents=True, exist_ok=True)
        target.write_text(
            render_page(
                page["title"],
                relative if page["section"] == "root" else page["section"],
                body,
                prefix,
                counts,
                version,
                refs,
                viewer=page.get("kind") == "source",
            ),
            encoding="utf-8",
        )

    directories = {""}
    for relative in pages:
        parts = relative.split("/")[:-1]
        for depth in range(1, len(parts) + 1):
            directories.add("/".join(parts[:depth]))

    for directory in sorted(directories):
        if not directory:
            continue
        document = directory_page(directory, pages, counts, version, refs)
        target = out / directory / "index.html"
        target.parent.mkdir(parents=True, exist_ok=True)
        target.write_text(document, encoding="utf-8")

    index_body = workspace(pages, counts, refs)
    (out / "index.html").write_text(
        render_page("Workspace", "index", index_body,
                    "", counts, version, refs),
        encoding="utf-8",
    )
    (out / "directory.html").write_text(
        render_page("A–Z", "directory", directory_index(pages), "", counts,
                    version, refs),
        encoding="utf-8",
    )
    missing = (
        '<h1>Page not found</h1><p>This path does not exist in this export.'
        '</p><a href="/index.html">Return to workspace</a>'
    )
    (out / "404.html").write_text(
        render_page("Page not found", "", missing, "/", counts, version, refs),
        encoding="utf-8",
    )

    workflows = root / ".github" / "workflows"
    copies.extend(source for source in _public_files(
        workflows) if source.suffix in {".yml", ".yaml"})
    for source in copies:
        target = out / source.relative_to(root)
        target.parent.mkdir(parents=True, exist_ok=True)
        shutil.copy2(source, target)

    (out / "search-index.json").write_text(index_text, encoding="utf-8")

    return {"pages": len(pages), "index": len(index), "out": str(out)}
