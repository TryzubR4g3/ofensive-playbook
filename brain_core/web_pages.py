"""Build navigation and page bodies from the indexed documents.

Paths passed to this module are relative to the export root. Escape display
text and attributes here so the filesystem layer only writes finished pages.
"""

import html
from pathlib import Path

from . import SECTION_PATHS
from . import web_rules
from .detections import ENGINES
from .web_markdown import render_code_block

ROOT_LABELS = {
    "README.md": "Overview",
    "CONVENTIONS.md": "File conventions",
    "CONTRIBUTING.md": "Contributing",
    "SECURITY.md": "Security",
    "CHANGELOG.md": "Changelog",
}
ROOT_PAGES = tuple(ROOT_LABELS)
SITE_NAME = html.escape("Breach & Bastion")
PAGE_TEMPLATE = (Path(__file__).with_name("web") / "page.html").read_text(
    encoding="utf-8"
)

SECTION_URLS = {
    section: "/".join(parts) for section, parts in SECTION_PATHS.items()
}
DEFENSIVE_CATEGORIES = {
    "rules": "Review network, endpoint and file detections.",
    "playbooks": "Follow a review from the first check through remediation.",
    "techniques": "Find controls that detect a weakness or limit its impact.",
    "tools": "Inspect logs, network traffic and API specifications.",
}
SECTION_INFO = {
    "offensive": (
        "Offensive",
        "Tools, techniques, payloads, cases and extracted scripts.",
        "Part",
    ),
    "defensive": (
        "Defensive",
        "Controls, detection signals and repeatable review procedures.",
        "Part",
    ),
    "tools": (
        "Tools",
        "Command references, flags and the machines where each one ran.",
        "Offensive",
    ),
    "techniques": (
        "Techniques",
        "How an attack works, when to use it and what a defender checks.",
        "Offensive",
    ),
    "exploits": (
        "Exploits",
        "Walkthroughs for a vulnerability class, with signals and variants.",
        "Offensive",
    ),
    "payloads": (
        "Payloads",
        "Reusable payloads and snippets grouped by type.",
        "Offensive",
    ),
    "privesc": (
        "Privilege escalation",
        "Linux and Windows escalation paths from the recorded cases.",
        "Offensive",
    ),
    "playbooks": (
        "Playbooks",
        "Phase-by-phase workflows for an engagement.",
        "Offensive",
    ),
    "scripts": (
        "Scripts",
        "Standalone programs extracted from the writeups.",
        "Offensive",
    ),
    "defense": (
        "Defensive catalog",
        "Controls, detection signals and repeatable review procedures.",
        "Defensive",
    ),
    "docs": (
        "Documentation",
        "Maintenance notes, coverage and CLI architecture.",
        "Reference",
    ),
    "writeups": (
        "Writeups",
        "Lab cases with commands, captures and recorded outcomes.",
        "Offensive",
    ),
}


def _label(part: str) -> str:
    """Return the display label for a section or directory name."""
    if part in ENGINES:
        return ENGINES[part][0]
    if part == "rules":
        return "Detection rules"
    if part in SECTION_INFO:
        return SECTION_INFO[part][0]
    return part.replace("-", " ").replace("_", " ")


def _nav_link(
    url: str, label: str, current: bool, count: int | None = None
) -> str:
    state = ' aria-current="location"' if current else ""
    badge = "" if count is None else f'<span class="count">{count}</span>'
    return (
        f'<a class="nav-link" href="{html.escape(url)}"{state}>'
        f'<span>{html.escape(label)}</span>{badge}</a>'
    )


def _sidebar(
    prefix: str, active: str, counts: dict[str, int], refs: dict
) -> str:
    groups = []
    for group in ("Offensive", "Defensive", "Reference"):
        links = [
            _nav_link(
                prefix + SECTION_URLS[key] + "/index.html",
                _label(key), active == key, count,
            )
            for key, count in counts.items()
            if count and SECTION_INFO[key][2] == group
        ]
        if group == "Reference":
            links.extend(_nav_link(prefix + url, label, active == url)
                         for url, label in refs.items())
        if links:
            groups.append(
                f'<details class="nav-group" open><summary>{group}</summary>'
                f'{"".join(links)}</details>'
            )
    home = _nav_link(prefix + "index.html", "Library", active == "index")
    home += _nav_link(prefix + "directory.html", "A–Z index",
                      active == "directory")
    return f"""<aside class="sidebar">
<div class="sidebar-head">
<a class="brand" href="{prefix}index.html">
Breach <span>&amp;</span> Bastion</a>
<button id="menu-button" class="menu-button" aria-expanded="false"
 aria-controls="navigation">Menu</button></div>
<nav id="navigation" aria-label="Repository">{home}{"".join(groups)}</nav>
</aside>"""


def render_page(
    title: str, active: str, body: str, prefix: str, counts: dict[str, int],
    version: str, refs: dict, viewer: bool = False,
) -> str:
    """Apply the saved theme before the first stylesheet can paint."""
    sidebar = _sidebar(prefix, active, counts, refs)
    css = ' class="viewer"' if viewer else ""
    return PAGE_TEMPLATE.format(
        title=html.escape(title),
        site_name=SITE_NAME,
        css=css,
        prefix=prefix,
        version=version,
        sidebar=sidebar,
        body=body,
    )


def _breadcrumb(relative: str, prefix: str, title: str) -> str:
    """Build the breadcrumb trail for a page."""
    parts = relative.split("/")
    crumbs = [f'<a href="{prefix}index.html">Workspace</a>']
    href = prefix
    for part in parts[:-1]:
        href += html.escape(part) + "/"
        crumbs.append(
            f'<a href="{href}index.html">{html.escape(_label(part))}</a>'
        )
    crumbs.append(f'<span aria-current="page">{html.escape(title)}</span>')
    return (
        '<nav class="breadcrumb" aria-label="Breadcrumb">'
        + ' <span class="sep" aria-hidden="true">/</span> '.join(crumbs)
        + "</nav>"
    )


def _references(page: dict, prefix: str) -> str:
    """Show explicit citations, excluding index pages and guessed matches."""
    sources = page.get("incoming", [])
    if not sources:
        return ""
    items = "".join(
        f'<li><a href="{prefix}{html.escape(url)}">{html.escape(title)}</a>'
        '</li>' for title, url in sources
    )
    return (
        f'<details class="citations"><summary>Referenced by '
        f'({len(sources)})</summary><ul>{items}</ul></details>'
    )


def _article(relative: str, page: dict, prefix: str) -> str:
    """Expose the source and declared metadata beside the original article."""
    parts = [page["type"].capitalize(), page["platform"], page["status"]]
    info = " · ".join(html.escape(part) for part in parts if part)
    return f"""{_breadcrumb(relative, prefix, page["title"])}
<div class="doc-meta">{info}</div>
<article class="prose" data-url="{html.escape(relative)}">
{page["html"]}</article>
{_references(page, prefix)}
{_footer(page["source"])}"""


def _source_body(relative: str, page: dict, prefix: str) -> str:
    """Build a styled read-only page for one extracted source file."""
    source = page["source"]
    raw_name = source.rsplit("/", 1)[-1]
    lines = page["lines"]
    plural = "line" if lines == 1 else "lines"
    return f"""{_breadcrumb(relative, prefix, page["title"])}
<article class="prose source-page" data-url="{html.escape(relative)}">
{_eyebrow("Plain text" if page["language"] == "Text" else "Source extract")}
<h1>{html.escape(page["title"])}</h1>
<p class="lede">Read-only view of
<code>{html.escape(source)}</code>.</p>
<div class="source-meta">
<span class="pill">{html.escape(page["language"])}</span>
<span>{lines} {plural}</span>
<a download href="{html.escape(raw_name, quote=True)}">Download raw file</a>
</div>
{render_code_block(page["code"], page["language"], numbered=True)}
</article>
{_references(page, prefix)}
{_footer(source)}"""


def _directory_children(directory: str, pages: dict[str, dict]) -> list[str]:
    """Return the immediate children of one output directory."""
    prefix = f"{directory}/" if directory else ""
    children = set()
    for relative in pages:
        if not relative.startswith(prefix) or relative == prefix:
            continue
        remainder = relative[len(prefix):]
        if "/" in remainder:
            children.add(remainder.split("/")[0] + "/")
        else:
            children.add(remainder)
    return sorted(children)


def _listing(directory: str, pages: dict[str, dict]) -> str:
    """Build the link list for a directory page."""
    items = []
    cards = []
    for child in _directory_children(directory, pages):
        is_file = child.endswith(".html")
        name = child[:-5] if is_file else child.rstrip("/")
        href = child if is_file else "./" + child + "index.html"
        if (directory == SECTION_URLS["defense"] and not is_file
                and name in DEFENSIVE_CATEGORIES):
            prefix = f"{directory}/{child}"
            count = sum(path.startswith(prefix) for path in pages)
            unit = "document" if count == 1 else "documents"
            cards.append(
                f'<li><a href="{html.escape(href)}">'
                f'<strong>{html.escape(_label(name))}</strong>'
                f'<span>{DEFENSIVE_CATEGORIES[name]}</span>'
                f'<small>{count} {unit}</small></a></li>'
            )
            continue
        css = "" if is_file else ' class="dir"'
        title = _label(name)
        if is_file:
            title = pages[f"{directory}/{child}"]["title"]
        items.append(
            f'<li><a{css} href="{html.escape(href)}">'
            f'{html.escape(title)}</a></li>'
        )
    groups = []
    if cards:
        groups.append('<ul class="catalog-cards">' + "".join(cards) + "</ul>")
    if items:
        groups.append('<ul class="listing">' + "".join(items) + "</ul>")
    return "".join(groups)


def _eyebrow(text: str) -> str:
    """Return the small label above a heading."""
    return f'<p class="eyebrow">{html.escape(text)}</p>'


def _footer(source: str) -> str:
    """Identify the exact source file for corrections and citations."""
    path = html.escape(source)
    return f'<footer class="foot">Source <code>{path}</code></footer>'


def directory_index(pages: dict[str, dict]) -> str:
    """Build a stable alphabetical directory, including namesakes."""
    groups = {}
    for url, page in pages.items():
        name = page["title"].strip() or url
        initial = name[0].upper()
        letter = initial if initial.isalpha() else "0–9"
        groups.setdefault(letter, []).append((name, url))
    links = []
    sections = []
    for letter, rows in sorted(groups.items()):
        anchor = "letter-" + letter
        links.append(f'<a href="#{anchor}">{letter}</a>')
        items = "".join(
            f'<li><a href="{html.escape(url)}">{html.escape(name)}'
            f'<small>{html.escape(url.rpartition("/")[0])}</small></a></li>'
            for name, url in sorted(rows, key=lambda row: row[0].casefold())
        )
        sections.append(
            f'<h2 id="{anchor}">{letter}</h2><ul class="listing">{items}</ul>'
        )
    return (
        '<h1>Library index</h1><nav class="letters" aria-label="Letters">'
        + "".join(links) + "</nav>" + "".join(sections)
    )


def workspace(
    pages: dict[str, dict], counts: dict[str, int], refs: dict
) -> str:
    """Derive every collection, platform and total from this export."""
    def row(url, name, count=None, description=""):
        detail = ""
        if description:
            detail = f"<small>{html.escape(description)}</small>"
        badge = "" if count is None else f'<span class="count">{count}</span>'
        return (
            f'<li><a href="{html.escape(url)}">'
            f'<strong>{html.escape(name)}</strong>{badge}{detail}</a></li>'
        )

    sections = [
        row(SECTION_URLS[key] + "/index.html",
            _label(key), count, SECTION_INFO[key][1])
        for key, count in counts.items() if count
    ]
    platforms = {}
    for url, page in pages.items():
        parts = url.split("/")
        if page["section"] == "writeups" and len(parts) >= 4:
            platforms[parts[2]] = platforms.get(parts[2], 0) + 1
    platform_rows = [
        row(f"offensive/writeups/{key}/index.html", key, count)
        for key, count in sorted(platforms.items())
    ]
    ref_rows = [row(url, name) for url, name in refs.items()]

    def panel(title, rows, css=""):
        if not rows:
            return ""
        return (f'<section class="panel"><h2>{title}</h2>'
                f'<ul class="collection {css}">{"".join(rows)}</ul></section>')

    stats = (("Documents", len(pages)), ("Collections", len(sections)),
             ("Lab reports", counts.get("writeups", 0)))
    metrics = "".join(
        f"<div><dt>{name}</dt><dd>{value}</dd></div>" for name, value in stats)
    has_rules = any(page["type"] == "rule" for page in pages.values())
    catalog = "defensive/rules/index.html" if has_rules else web_rules.GUIDE
    featured = [
        ("defensive/playbooks/api-security-review.html", "Review API access"),
        (catalog, "Browse detection rules"),
        ("docs/glossary.html", "Look up a term"),
    ]
    quick = "".join(
        f'<a href="{url}">{label}<span aria-hidden="true"> ↗</span></a>'
        for url, label in featured
        if url in pages or (url == catalog and has_rules)
    )
    return f"""<div class="library-head">
<h1>Technical library</h1>
<a href="directory.html">Browse A–Z →</a></div>
<nav class="quick" aria-label="Quick links">{quick}</nav>
<dl class="stats">{metrics}</dl>
<div class="workspace">{panel("Collections", sections, "directory")}
<div>{panel("Writeups by platform", platform_rows)}
{panel("Reference", ref_rows)}</div></div>"""


def document_body(relative: str, page: dict, prefix: str) -> str:
    """Choose the file viewer or Markdown reader for a document."""
    if page.get("kind") == "source":
        return _source_body(relative, page, prefix)
    if page["type"] == "rule":
        return (
            _breadcrumb(relative, prefix, page["title"])
            + f'<article class="prose" data-url="{html.escape(relative)}">'
            + web_rules.preview(page) + "</article>" + _footer(page["source"])
        )
    return _article(relative, page, prefix)


def directory_page(directory, pages, counts, version, refs):
    """Render a listing with the enclosing collection selected."""
    top = directory.split("/")[0]
    active = next(
        (key for key, path in SECTION_URLS.items()
         if directory == path or directory.startswith(path + "/")),
        top,
    )
    section = active if directory == SECTION_URLS.get(active) else directory
    if section in SECTION_INFO:
        title, description, group = SECTION_INFO[section]
        body = (
            f'{_eyebrow(group)}<h1>{html.escape(title)}</h1>'
            f'<p class="lede">{html.escape(description)}</p>'
            f"{_listing(directory, pages)}"
        )
    else:
        title = _label(directory.rsplit("/", 1)[-1])
        body = (
            f'{_eyebrow(_label(top))}<h1>{html.escape(title)}</h1>'
            f'<p class="lede">Pages under '
            f"<code>{html.escape(directory)}/</code>.</p>"
            f"{_listing(directory, pages)}"
        )
    depth = directory.count("/") + 1
    prefix = "../" * depth
    if (directory == web_rules.BASE or
            directory in {f"{web_rules.BASE}/{key}" for key in ENGINES}):
        if any(page["type"] == "rule" for page in pages.values()):
            title = _label(directory.rsplit("/", 1)[-1])
            body = web_rules.directory(directory, pages, prefix)
    body = _breadcrumb(directory, prefix, title) + body
    return render_page(title, active, body, prefix, counts, version, refs)
