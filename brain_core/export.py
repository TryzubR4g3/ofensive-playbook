"""Render the Markdown knowledge base as a static HTML site."""

from __future__ import annotations

import html
import json
import re
import shutil
from pathlib import Path

from . import SECTIONS

ROOT_PAGES = ("README.md", "CONVENTIONS.md")
FENCE = re.compile(r"^```(.*)$")
HEADING = re.compile(r"^(#{1,6})\s+(.+?)\s*$")
TABLE_SEPARATOR = re.compile(r"^\s*\|?[\s:|-]+\|[\s:|-]*$")

STYLE = """body{font-family:system-ui,sans-serif;max-width:900px;
margin:2rem auto;padding:0 1rem;line-height:1.55;color:#1d232a;
background:#fbfbf8}
a{color:#1b5e9e}
code{background:#eef1f4;padding:.1rem .25rem;border-radius:3px}
pre{background:#1d232a;color:#f5f7fa;padding:1rem;overflow:auto;
border-radius:6px}
pre code{background:none;color:inherit;padding:0}
table{border-collapse:collapse;width:100%}
th,td{border:1px solid #cfd6dd;padding:.35rem .5rem;text-align:left}
blockquote{border-left:4px solid #c8d0d8;margin:0;padding-left:1rem;
color:#4a5560}
.badge{font-size:.75rem;text-transform:uppercase;letter-spacing:.05em;
color:#5b6b7a}
nav{font-size:.9rem;margin-bottom:1.5rem}
#q{width:100%;padding:.6rem;font-size:1rem;border:1px solid #b9c2cb;
border-radius:6px}
#results li{margin:.35rem 0}
"""

SEARCH = """const input = document.getElementById('q');
const list = document.getElementById('results');
let index = [];
fetch('search-index.json').then(r => r.json()).then(data => { index = data; });
function terms(q) { return q.toLowerCase().split(/\\s+/).filter(Boolean); }
input.addEventListener('input', () => {
  const words = terms(input.value);
  list.innerHTML = '';
  if (!words.length) return;
  index.filter(item =>
    words.every(w =>
      (item.title + ' ' + item.text).toLowerCase().includes(w)))
    .slice(0, 50).forEach(item => {
      const li = document.createElement('li');
      const a = document.createElement('a');
      a.href = item.url;
      a.textContent = item.title + ' (' + item.section + ')';
      li.appendChild(a); list.appendChild(li);
    });
});
"""


def _read(path: Path) -> str:
    """Read a Markdown file as UTF-8."""
    return path.read_text(encoding="utf-8-sig", errors="replace")


def _rewrite_url(url: str) -> str:
    """Translate a Markdown link to its static HTML target."""
    if url.startswith(("http://", "https://", "mailto:", "#")):
        return url
    path, _, anchor = url.partition("#")
    if path.endswith(".md"):
        path = path[:-3] + ".html"
    elif path.endswith("/"):
        path += "index.html"
    return path + (f"#{anchor}" if anchor else "")


def _inline(text: str) -> str:
    """Render inline Markdown and preserve code spans."""
    text = html.escape(text, quote=False)
    codes: list[str] = []

    def keep(match):
        codes.append(match[1])
        return f"\x00{len(codes) - 1}\x00"

    text = re.sub(r"`([^`]+)`", keep, text)
    text = re.sub(
        r"!\[([^\]]*)\]\(([^)]+)\)",
        lambda match: f'<img src="{_rewrite_url(match[2])}" alt="{match[1]}">',
        text,
    )
    text = re.sub(
        r"\[([^\]]+)\]\(([^)]+)\)",
        lambda match: f'<a href="{_rewrite_url(match[2])}">{match[1]}</a>',
        text,
    )
    text = re.sub(r"\*\*([^*]+)\*\*", r"<strong>\1</strong>", text)
    text = re.sub(r"(?<!\*)\*([^*]+)\*(?!\*)", r"<em>\1</em>", text)
    for number, code in enumerate(codes):
        text = text.replace(f"\x00{number}\x00", f"<code>{code}</code>")
    return text


def _table(lines: list[str], start: int) -> tuple[str, int]:
    """Render a Markdown table and return the next line."""
    rows = []
    index = start
    while index < len(lines) and "|" in lines[index] and lines[index].strip():
        row = [
            cell.strip() for cell in lines[index].strip().strip("|").split("|")
        ]
        if not TABLE_SEPARATOR.match(lines[index]):
            rows.append(row)
        index += 1
    if not rows:
        return "", start
    head = "".join(f"<th>{html.escape(cell)}</th>" for cell in rows[0])
    body = "".join(
        "<tr>"
        + "".join(f"<td>{html.escape(cell)}</td>" for cell in row)
        + "</tr>"
        for row in rows[1:]
    )
    return (
        f"<table><thead><tr>{head}</tr></thead><tbody>{body}</tbody></table>",
        index,
    )


def render_markdown(text: str) -> str:
    """Render the supported Markdown subset to HTML."""
    lines = text.splitlines()
    output: list[str] = []
    index = 0
    while index < len(lines):
        line = lines[index]
        fence = FENCE.match(line.strip())
        if fence:
            language = fence[1].strip().split()[0] if fence[1].strip() else ""
            code = []
            index += 1
            while index < len(lines) and not lines[index].strip().startswith(
                "```"
            ):
                code.append(lines[index])
                index += 1
            index += 1
            css = (
                f' class="language-{html.escape(language)}"'
                if language
                else ""
            )
            output.append(
                f"<pre><code{css}>"
                f"{html.escape(chr(10).join(code))}"
                "</code></pre>"
            )
            continue
        heading = HEADING.match(line)
        if heading:
            level = min(len(heading[1]), 3)
            output.append(f"<h{level}>{_inline(heading[2])}</h{level}>")
            index += 1
            continue
        if (
            line.strip().startswith("|")
            and index + 1 < len(lines)
            and TABLE_SEPARATOR.match(lines[index + 1])
        ):
            table, index = _table(lines, index)
            output.append(table)
            continue
        if re.match(r"^\s*[-*]\s+", line):
            items = []
            while index < len(lines) and re.match(
                r"^\s*[-*]\s+", lines[index]
            ):
                item = re.sub(r"^\s*[-*]\s+", "", lines[index])
                items.append(f"<li>{_inline(item)}</li>")
                index += 1
            output.append("<ul>" + "".join(items) + "</ul>")
            continue
        if re.match(r"^\s*\d+\.\s+", line):
            items = []
            while index < len(lines) and re.match(
                r"^\s*\d+\.\s+", lines[index]
            ):
                item = re.sub(r"^\s*\d+\.\s+", "", lines[index])
                items.append(f"<li>{_inline(item)}</li>")
                index += 1
            output.append("<ol>" + "".join(items) + "</ol>")
            continue
        if line.startswith(">"):
            output.append(
                f"<blockquote>{_inline(line.lstrip('> '))}</blockquote>"
            )
            index += 1
            continue
        if line.strip():
            paragraph = [line.strip()]
            index += 1
            while (
                index < len(lines)
                and lines[index].strip()
                and not HEADING.match(lines[index])
                and not FENCE.match(lines[index].strip())
                and not lines[index].lstrip().startswith(("|", "-", "*", ">"))
                and not re.match(r"^\s*\d+\.\s+", lines[index])
            ):
                paragraph.append(lines[index].strip())
                index += 1
            output.append(f"<p>{_inline(' '.join(paragraph))}</p>")
            continue
        index += 1
    return "\n".join(output)


def _title(text: str, fallback: str) -> str:
    """Return the first H1 or a fallback title."""
    match = re.search(r"^#\s+(.+)$", text, re.MULTILINE)
    return match[1].strip() if match else fallback


def _plain(text: str) -> str:
    """Return plain text for the search index."""
    text = re.sub(r"```.*?```", " ", text, flags=re.DOTALL)
    text = re.sub(r"!\[[^\]]*\]\([^)]*\)", " ", text)
    text = re.sub(r"\[([^\]]+)\]\([^)]*\)", r"\1", text)
    text = re.sub(r"[#>*_`|-]+", " ", text)
    return " ".join(text.split())[:4000]


def _page(title: str, section: str, body: str) -> str:
    """Wrap page content in the HTML document shell."""
    return f"""<!doctype html>
<html lang="en"><head><meta charset="utf-8">
<title>{html.escape(title)}</title>
<link rel="stylesheet" href="{{root}}assets/style.css"></head>
<body>
<nav><a href="{{root}}index.html">brain</a> ·
<span class="badge">{html.escape(section)}</span></nav>
<h1>{html.escape(title)}</h1>{body}</body></html>
"""


def export_site(root: Path, out: Path) -> dict:
    """Write the static site and return its page and index counts."""
    out.mkdir(parents=True, exist_ok=True)
    (out / "assets").mkdir(exist_ok=True)
    (out / "assets" / "style.css").write_text(STYLE, encoding="utf-8")
    (out / "assets" / "search.js").write_text(SEARCH, encoding="utf-8")

    pages: dict[str, dict] = {}
    for section in SECTIONS:
        directory = root / section
        if not directory.is_dir():
            continue
        for source in sorted(directory.rglob("*.md")):
            if not source.is_file():
                continue
            relative = source.relative_to(root).with_suffix(".html").as_posix()
            text = _read(source)
            pages[relative] = {
                "title": _title(text, source.stem),
                "section": section,
                "text": _plain(text),
                "html": render_markdown(text),
            }

    for name in ROOT_PAGES:
        source = root / name
        if not source.is_file():
            continue
        text = _read(source)
        pages[name[:-3] + ".html"] = {
            "title": _title(text, source.stem),
            "section": "root",
            "text": _plain(text),
            "html": render_markdown(text),
        }

    for relative, page in pages.items():
        depth = relative.count("/")
        body = page["html"].replace("{root}", "../" * depth)
        target = out / relative
        target.parent.mkdir(parents=True, exist_ok=True)
        document = _page(page["title"], page["section"], body).replace(
            "{root}", "../" * depth
        )
        target.write_text(document, encoding="utf-8")

    for section in SECTIONS:
        directory = root / section
        if not directory.is_dir():
            continue
        for source in sorted(directory.rglob("*")):
            if not source.is_file() or source.suffix == ".md":
                continue
            target = out / source.relative_to(root)
            target.parent.mkdir(parents=True, exist_ok=True)
            shutil.copy2(source, target)

    index = [
        {
            "title": page["title"],
            "section": page["section"],
            "url": relative,
            "text": page["text"],
        }
        for relative, page in sorted(pages.items())
    ]
    (out / "search-index.json").write_text(
        json.dumps(index, ensure_ascii=False), encoding="utf-8"
    )

    directories = {""}
    for relative in pages:
        parts = relative.split("/")[:-1]
        for depth in range(1, len(parts) + 1):
            directories.add("/".join(parts[:depth]))
    for directory in sorted(directories):
        prefix = f"{directory}/" if directory else ""
        children = sorted(
            {
                relative[len(prefix):].split("/")[0]
                for relative in pages
                if relative.startswith(prefix) and relative != prefix
            }
        )
        links = []
        for child in children:
            label = child[:-5] if child.endswith(".html") else child + "/"
            href = child if child.endswith(".html") else f"{child}/index.html"
            links.append(f'<li><a href="{href}">{html.escape(label)}</a></li>')
        title = directory.rsplit("/", 1)[-1] if directory else "brain"
        listing = f'<ul>{"".join(links)}</ul>' if links else "<p>No pages.</p>"
        if directory:
            body = listing
        else:
            body = (
                '<input id="q" placeholder="Search every page...">'
                '<ul id="results"></ul><h2>Sections</h2>' + listing
            )
        depth = directory.count("/") + (1 if directory else 0)
        document = _page(
            title, directory.split("/")[0] if directory else "index", body
        )
        document = document.replace("{root}", "../" * depth)
        if not directory:
            document = document.replace(
                "</body>", '<script src="assets/search.js"></script></body>'
            )
        target = out / directory / "index.html"
        target.parent.mkdir(parents=True, exist_ok=True)
        target.write_text(document, encoding="utf-8")

    return {"pages": len(pages), "index": len(index), "out": str(out)}
