"""Render the Markdown knowledge base as a static HTML site."""

from __future__ import annotations

import html
import json
import re
import shutil
from html.parser import HTMLParser
from pathlib import Path
from urllib.parse import unquote, urlsplit

from . import SECTIONS

ROOT_PAGES = ("README.md", "CONVENTIONS.md")
ROOT_LABELS = {"README.md": "Overview", "CONVENTIONS.md": "File conventions"}

CODE_LANGUAGES = {
    ".py": "Python",
    ".sh": "Bash",
    ".ps1": "PowerShell",
    ".c": "C",
    ".php": "PHP",
    ".js": "JavaScript",
    ".sql": "SQL",
    ".asp": "ASP",
}
CODE_SUFFIXES = tuple(CODE_LANGUAGES)

SECTION_INFO = {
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

FENCE = re.compile(r"^(\s*)(`{3,}|~{3,})(.*)$")
HEADING = re.compile(r"^(#{1,6})\s+(.+?)\s*$")
TABLE_SEPARATOR = re.compile(r"^\s*\|?[\s:|-]+\|[\s:|-]*$")
HR = re.compile(r"^\s*(?:-{3,}|\*{3,}|_{3,})\s*$")
LIST_ITEM = re.compile(r"^\s*[-*+]\s+(.*)$")
ORDERED_ITEM = re.compile(r"^\s*\d+\.\s+(.*)$")

STYLE = """
:root{
  --ink:#1b2530; --muted:#626f7d; --paper:#f5f4f0; --card:#fffefa;
  --line:#dedbd2; --accent:#355c7d; --accent-dark:#274864;
  --accent-soft:#e8eef4; --sidebar:#0b1420; --sidebar-ink:#c9d4df;
  --sidebar-muted:#6f8092; --code:#0c1521; --code-ink:#e7eef6;
  --steel:#7ba1c4; --shadow:0 18px 45px rgba(15,23,32,.10);
}
*{box-sizing:border-box}
html{scroll-behavior:smooth}
body{margin:0;background:var(--paper);color:var(--ink);
font-family:-apple-system,BlinkMacSystemFont,"Segoe UI",Roboto,
"Helvetica Neue",Arial,sans-serif;line-height:1.65;
-webkit-font-smoothing:antialiased}
a{color:var(--accent-dark);text-decoration:none}
a:hover{text-decoration:underline}
.shell{display:grid;grid-template-columns:292px minmax(0,1fr);
min-height:100vh}
.sidebar{background:var(--sidebar);color:var(--sidebar-ink);
padding:1.7rem 1.15rem 2rem;position:sticky;top:0;height:100vh;
overflow-y:auto;border-right:1px solid #1a2838}
.brand{display:flex;align-items:center;gap:.55rem;color:#fff;
font-family:ui-monospace,SFMono-Regular,Consolas,monospace;
font-size:1.32rem;font-weight:600;letter-spacing:.02em}
.brand:hover{text-decoration:none;color:#fff}
.brand-dot{width:.62rem;height:.62rem;border-radius:50%;
background:var(--steel);box-shadow:0 0 0 4px rgba(123,161,196,.16)}
.tagline{margin:.55rem 0 1.4rem;color:var(--sidebar-muted);
font-size:.78rem;letter-spacing:.02em}
.search input{width:100%;padding:.62rem .75rem;border-radius:8px;
border:1px solid #243345;background:#121e2c;color:#f4f8fb;
font-size:.88rem;font-family:inherit}
.search input::placeholder{color:#71839a}
.search input:focus{outline:none;border-color:#5c89ad;
box-shadow:0 0 0 3px rgba(92,137,173,.16)}
#results{max-height:46vh;overflow-y:auto;margin-top:.55rem}
.hit{display:block;padding:.5rem .55rem;border-radius:7px;
color:var(--sidebar-ink);font-size:.82rem;line-height:1.35}
.hit:hover{background:#142131;text-decoration:none;color:#fff}
.hit small{display:block;margin-top:.15rem;color:var(--sidebar-muted);
text-transform:uppercase;letter-spacing:.08em;font-size:.62rem}
.hit-empty{padding:.55rem;color:var(--sidebar-muted);font-size:.8rem}
.nav-label{margin:1.55rem 0 .45rem;color:var(--sidebar-muted);
font-size:.64rem;font-weight:700;letter-spacing:.14em;
text-transform:uppercase}
.nav a{display:flex;justify-content:space-between;align-items:center;
gap:.5rem;padding:.36rem .55rem;border-radius:7px;
color:var(--sidebar-ink);font-size:.86rem;
transition:background .12s ease,color .12s ease}
.nav a:hover{background:#142131;color:#fff;text-decoration:none}
.nav a.active{background:#16283c;color:#f4f8fc;font-weight:600;
box-shadow:inset 2px 0 0 var(--steel)}
.nav .count{color:var(--sidebar-muted);font-size:.72rem;
font-variant-numeric:tabular-nums}
.nav a.active .count{color:#a9bdd0}
.main{min-width:0}
.wrap{max-width:1000px;margin:0 auto;padding:3rem 2.6rem 5rem}
.eyebrow{margin:0 0 .55rem;color:var(--accent);font-size:.72rem;
font-weight:700;letter-spacing:.14em;text-transform:uppercase}
h1,h2,h3,h4{font-family:"Iowan Old Style","Palatino Linotype",Palatino,
Georgia,serif;line-height:1.18;color:#111820}
h1{font-size:2.9rem;letter-spacing:-.015em;margin:0 0 1rem}
h2{font-size:1.7rem;margin:2.6rem 0 .8rem}
h3{font-size:1.28rem;margin:1.9rem 0 .55rem}
h4{font-size:1.05rem;margin:1.4rem 0 .4rem;
font-family:inherit;font-weight:700}
.lede{max-width:64ch;margin:0 0 1.6rem;color:var(--muted);
font-size:1.1rem}
.hero{padding:.6rem 0 2.4rem;border-bottom:1px solid var(--line);
margin-bottom:2.4rem}
.hero h1{font-size:3.3rem;max-width:18ch}
.hero-stats{display:flex;flex-wrap:wrap;gap:2rem;margin-top:1.8rem}
.hero-stats strong{display:block;font-family:"Iowan Old Style",Georgia,
serif;font-size:1.8rem;line-height:1.1}
.hero-stats span{color:var(--muted);font-size:.75rem;
text-transform:uppercase;letter-spacing:.1em}
.grid-title{margin:0 0 1.1rem;font-size:1.35rem}
.section-grid{display:grid;gap:1rem;
grid-template-columns:repeat(auto-fill,minmax(255px,1fr))}
.section-card{display:flex;flex-direction:column;gap:.4rem;
padding:1.25rem 1.3rem;background:var(--card);border:1px solid var(--line);
border-radius:14px;color:var(--ink);box-shadow:none;
transition:transform .15s ease,box-shadow .15s ease,border-color .15s ease}
.section-card:hover{text-decoration:none;transform:translateY(-2px);
border-color:#b9c8d6;box-shadow:var(--shadow)}
.section-card .kicker{color:var(--accent);font-size:.64rem;
font-weight:700;letter-spacing:.12em;text-transform:uppercase}
.section-card h3{margin:0;font-size:1.22rem}
.section-card p{margin:0;color:var(--muted);font-size:.86rem;
line-height:1.45}
.section-card .count{margin-top:.45rem;color:#667d92;
font-size:.72rem;font-weight:600;letter-spacing:.06em;
text-transform:uppercase}
.references{display:flex;flex-wrap:wrap;gap:.6rem;margin-top:1.5rem}
.references a{padding:.42rem .7rem;border:1px solid var(--line);
border-radius:999px;background:var(--card);font-size:.8rem}
.breadcrumb{margin:0 0 1.4rem;color:var(--muted);font-size:.8rem}
.breadcrumb .sep{margin:0 .35rem;color:#b3aca0}
.breadcrumb a{color:var(--muted)}
.prose{max-width:78ch}
.prose>h1:first-child{margin-top:0;font-size:2.5rem}
.prose p{margin:0 0 1.05rem}
.prose ul,.prose ol{margin:.4rem 0 1.2rem;padding-left:1.4rem}
.prose li{margin:.28rem 0}
.prose hr{border:0;height:1px;background:var(--line);margin:2.4rem 0}
.prose img{max-width:100%;height:auto;border-radius:8px;
border:1px solid var(--line)}
.prose code{font-family:ui-monospace,SFMono-Regular,Consolas,
"Liberation Mono",monospace;font-size:.86em;background:#eceff2;
border:1px solid #dce1e6;border-radius:4px;padding:.08em .32em}
.prose blockquote{margin:1.2rem 0;padding:1rem 1.2rem;
border-left:4px solid var(--accent);background:var(--accent-soft);
border-radius:0 10px 10px 0;color:#2f3c47}
.prose blockquote p{margin:0}
.prose table{width:100%;border-collapse:collapse;margin:1.2rem 0;
font-size:.9rem;background:var(--card)}
.prose th,.prose td{border:1px solid var(--line);padding:.5rem .65rem;
text-align:left;vertical-align:top}
.prose th{background:#ece9e0;font-weight:700}
.prose tbody tr:nth-child(even){background:#faf8f2}
.code-block{position:relative;margin:1.25rem 0;background:var(--code);
border-radius:11px;border:1px solid #1c2a39;overflow:hidden}
.code-lang{position:absolute;top:.55rem;right:4.8rem;color:#7f93a5;
font-family:ui-monospace,Consolas,monospace;font-size:.66rem;
letter-spacing:.09em;text-transform:uppercase}
.copy-btn{position:absolute;top:.4rem;right:.5rem;padding:.28rem .55rem;
border:1px solid #2c3c4b;border-radius:6px;background:#17222d;
color:#9fb2c3;font-size:.68rem;font-family:inherit;cursor:pointer}
.copy-btn:hover{color:#fff;border-color:#3d5265}
.code-block pre{margin:0;padding:1.35rem 1.1rem 1.15rem;overflow:auto;
color:var(--code-ink);font-family:ui-monospace,SFMono-Regular,Consolas,
"Liberation Mono",monospace;font-size:.84rem;line-height:1.55}
.code-block pre code{background:none;border:0;padding:0;color:inherit;
font-size:inherit}
.listing{list-style:none;margin:0;padding:0;display:grid;gap:.45rem;
grid-template-columns:repeat(auto-fill,minmax(250px,1fr))}
.listing a{display:block;padding:.72rem .85rem;background:var(--card);
border:1px solid var(--line);border-radius:9px;color:var(--ink);
font-size:.88rem}
.listing a:hover{border-color:#b9c8d6;text-decoration:none;
box-shadow:0 6px 18px rgba(20,27,34,.06)}
.listing .dir{color:var(--accent-dark);font-weight:600}
.source-meta{display:flex;flex-wrap:wrap;align-items:center;gap:.9rem;
margin:1.1rem 0 1.4rem;color:var(--muted);font-size:.82rem}
.pill{padding:.2rem .6rem;border-radius:999px;background:var(--accent-soft);
color:var(--accent-dark);font-weight:700;letter-spacing:.06em;
text-transform:uppercase;font-size:.68rem}
.source-meta a{margin-left:auto;padding:.35rem .7rem;
border:1px solid var(--line);border-radius:7px;background:var(--card)}
.code-block.numbered pre code{counter-reset:line}
.code-block.numbered .line{display:block;min-height:1em}
.code-block.numbered .line::before{counter-increment:line;
content:counter(line);display:inline-block;width:2.4rem;
margin-right:.9rem;text-align:right;color:#5f7488;
user-select:none}
.foot{margin-top:3.5rem;padding-top:1.2rem;border-top:1px solid var(--line);
color:var(--muted);font-size:.8rem}
.foot a{color:var(--muted)}
@media (max-width:900px){
  .shell{display:block}
  .sidebar{position:relative;height:auto;width:auto;
  padding:1rem 1rem 1.1rem;border-right:0;
  border-bottom:1px solid #1b2a3a}
  .brand{font-size:1.2rem}
  .tagline{margin:.35rem 0 .85rem;font-size:.74rem}
  .search input{padding:.55rem .7rem}
  .nav{display:grid;grid-template-columns:repeat(2,minmax(0,1fr));
  gap:.1rem .35rem}
  .nav a{padding:.3rem .4rem;font-size:.79rem;white-space:nowrap;
  overflow:hidden;text-overflow:ellipsis}
  .nav .count{display:none}
  .nav-label{margin:.7rem 0 .25rem;width:100%}
  .wrap{padding:1.8rem 1.1rem 3.2rem}
  .hero h1{font-size:2.2rem}
  h1{font-size:2.05rem}
  #results{max-height:30vh}
}
"""

SEARCH = """const input = document.getElementById('q');
const results = document.getElementById('results');
const root = document.body.dataset.root || '';
let index = [];

fetch(root + 'search-index.json')
  .then((response) => response.json())
  .then((data) => {
    index = data;
    if (input.value.trim()) render();
  })
  .catch(() => { index = []; });

function terms(query) {
  return query.toLowerCase().split(/\\s+/).filter(Boolean);
}

function render() {
  const query = input.value.trim();
  results.innerHTML = '';
  if (!query) return;
  const words = terms(query);
  const hits = index.map((item) => {
    const haystack = (item.title + ' ' + item.text).toLowerCase();
    if (!words.every((word) => haystack.includes(word))) return null;
    let score = 0;
    const title = item.title.toLowerCase();
    for (const word of words) {
      if (title.includes(word)) score += 6;
      if (item.section.toLowerCase().includes(word)) score += 2;
    }
    if (title.includes(query.toLowerCase())) score += 10;
    return { item, score };
  }).filter(Boolean)
    .sort((a, b) => b.score - a.score ||
      a.item.title.localeCompare(b.item.title))
    .slice(0, 25);
  if (!hits.length) {
    const empty = document.createElement('div');
    empty.className = 'hit-empty';
    empty.textContent = 'No matches.';
    results.appendChild(empty);
    return;
  }
  for (const hit of hits) {
    const link = document.createElement('a');
    link.className = 'hit';
    link.href = root + hit.item.url;
    link.textContent = hit.item.title;
    const meta = document.createElement('small');
    meta.textContent = hit.item.section;
    link.appendChild(meta);
    results.appendChild(link);
  }
}

input.addEventListener('input', render);
document.addEventListener('keydown', (event) => {
  if (event.key === '/' && document.activeElement !== input) {
    event.preventDefault();
    input.focus();
  }
  if (event.key === 'Escape') {
    input.value = '';
    results.innerHTML = '';
    input.blur();
  }
});

document.addEventListener('click', (event) => {
  const button = event.target.closest('.copy-btn');
  if (!button) return;
  const code = button.parentElement.querySelector('code');
  if (!code) return;
  const done = () => {
    button.textContent = 'Copied';
    window.setTimeout(() => { button.textContent = 'Copy'; }, 1400);
  };
  if (navigator.clipboard) {
    navigator.clipboard.writeText(code.innerText).then(done, done);
  } else {
    done();
  }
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
    elif Path(path).suffix.lower() in CODE_LANGUAGES:
        path += ".html"
    return path + (f"#{anchor}" if anchor else "")


def _inline(text: str) -> str:
    """Render inline Markdown and preserve code spans."""
    text = html.escape(text, quote=True)
    codes: list[str] = []

    def keep(match):
        codes.append(match[1])
        return f"\x00{len(codes) - 1}\x00"

    text = re.sub(r"`([^`]+)`", keep, text)
    text = re.sub(
        r"!\[([^\]]*)\]\(([^)\s]+)(?:\s+\"[^\"]*\")?\)",
        lambda match: (
            f'<img src="{match[2]}" alt="{match[1]}" loading="lazy">'
        ),
        text,
    )
    text = re.sub(
        r"\[([^\]]+)\]\(([^)\s]+)(?:\s+\"[^\"]*\")?\)",
        lambda match: (
            f'<a href="{_rewrite_url(match[2])}">{match[1]}</a>'
        ),
        text,
    )
    text = re.sub(r"\*\*([^*]+)\*\*", r"<strong>\1</strong>", text)
    text = re.sub(r"~~([^~]+)~~", r"<del>\1</del>", text)
    text = re.sub(r"(?<!\*)\*([^*]+)\*(?!\*)", r"<em>\1</em>", text)
    for number, code in enumerate(codes):
        text = text.replace(f"\x00{number}\x00", f"<code>{code}</code>")
    return text


def _slug(text: str) -> str:
    """Return a stable heading anchor."""
    plain = re.sub(r"`([^`]+)`", r"\1", text)
    plain = re.sub(r"\[([^\]]+)\]\([^)]*\)", r"\1", plain)
    plain = re.sub(r"[^\w\s-]", "", plain, flags=re.UNICODE)
    plain = re.sub(r"[\s_]+", "-", plain.strip().lower())
    return plain or "section"


def _table(lines: list[str], start: int) -> tuple[str, int]:
    """Render a Markdown table and return the next line."""
    rows: list[list[str]] = []
    index = start
    while index < len(lines) and lines[index].strip() and "|" in lines[index]:
        if not TABLE_SEPARATOR.match(lines[index]):
            row = [
                cell.strip()
                for cell in lines[index].strip().strip("|").split("|")
            ]
            rows.append(row)
        index += 1
    if not rows:
        return "", start
    width = max(len(row) for row in rows)
    rows = [row + [""] * (width - len(row)) for row in rows]
    head = "".join(f"<th>{_inline(cell)}</th>" for cell in rows[0])
    body = "".join(
        "<tr>" + "".join(f"<td>{_inline(cell)}</td>" for cell in row) + "</tr>"
        for row in rows[1:]
    )
    table = (
        f"<table><thead><tr>{head}</tr></thead>"
        f"<tbody>{body}</tbody></table>"
    )
    return table, index


def _starts_block(line: str) -> bool:
    """Return True when a paragraph must stop before this line."""
    return bool(
        HEADING.match(line)
        or FENCE.match(line)
        or HR.match(line)
        or line.lstrip().startswith(("|", ">"))
        or LIST_ITEM.match(line)
        or ORDERED_ITEM.match(line)
    )


def _code_block(
    code: str, language: str = "", numbered: bool = False
) -> str:
    """Render one code block with a language label and copy button."""
    label = html.escape(language) if language else "text"
    if numbered:
        lines = code.splitlines() or [""]
        body = "\n".join(
            f'<span class="line">{html.escape(line)}</span>'
            for line in lines
        )
        css = "code-block numbered"
    else:
        body = html.escape(code)
        css = "code-block"
    return (
        f'<div class="{css}">'
        f'<span class="code-lang">{label}</span>'
        '<button class="copy-btn" type="button">Copy</button>'
        f"<pre><code>{body}</code></pre></div>"
    )


def render_markdown(text: str) -> str:
    """Render the supported Markdown subset to HTML."""
    lines = text.splitlines()
    output: list[str] = []
    used_ids: dict[str, int] = {}
    index = 0
    while index < len(lines):
        line = lines[index]
        fence = FENCE.match(line)
        if fence:
            marker = fence[2]
            info = fence[3].strip()
            language = info.split()[0] if info else ""
            code: list[str] = []
            index += 1
            while index < len(lines):
                closing = FENCE.match(lines[index])
                if (
                    closing
                    and closing[2][0] == marker[0]
                    and len(closing[2]) >= len(marker)
                    and not closing[3].strip()
                ):
                    index += 1
                    break
                code.append(lines[index])
                index += 1
            output.append(_code_block(chr(10).join(code), language))
            continue
        if line.lstrip().startswith("<!--"):
            while index < len(lines) and "-->" not in lines[index]:
                index += 1
            index += 1
            continue
        heading = HEADING.match(line)
        if heading:
            level = len(heading[1])
            raw = heading[2]
            base = _slug(raw)
            count = used_ids.get(base, 0)
            used_ids[base] = count + 1
            anchor = base if not count else f"{base}-{count}"
            output.append(
                f'<h{level} id="{anchor}">{_inline(raw)}</h{level}>'
            )
            index += 1
            continue
        if HR.match(line):
            output.append("<hr>")
            index += 1
            continue
        if (
            line.lstrip().startswith("|")
            and index + 1 < len(lines)
            and TABLE_SEPARATOR.match(lines[index + 1])
        ):
            table, index = _table(lines, index)
            output.append(table)
            continue
        if line.lstrip().startswith(">"):
            quote: list[str] = []
            while index < len(lines) and lines[index].lstrip().startswith(">"):
                quoted = re.sub(r"^\s*>\s?", "", lines[index]).strip()
                if quoted:
                    quote.append(quoted)
                index += 1
            output.append(
                "<blockquote><p>"
                + _inline(" ".join(quote))
                + "</p></blockquote>"
            )
            continue
        unordered = LIST_ITEM.match(line)
        ordered = ORDERED_ITEM.match(line)
        if unordered or ordered:
            pattern = LIST_ITEM if unordered else ORDERED_ITEM
            tag = "ul" if unordered else "ol"
            items: list[str] = []
            entries: list[str] = []
            while index < len(lines):
                item = pattern.match(lines[index])
                if item:
                    entries.append(item[1])
                    index += 1
                    continue
                continuation = lines[index]
                if (
                    entries
                    and continuation.strip()
                    and continuation[:1] in {" ", "\t"}
                    and not _starts_block(continuation.strip())
                ):
                    entries[-1] += " " + continuation.strip()
                    index += 1
                    continue
                break
            for entry in entries:
                items.append(f"<li>{_inline(entry)}</li>")
            output.append(f"<{tag}>" + "".join(items) + f"</{tag}>")
            continue
        if line.strip():
            paragraph = [line.strip()]
            index += 1
            while index < len(lines) and lines[index].strip():
                if _starts_block(lines[index]):
                    break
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
    text = re.sub(r"<!--.*?-->", " ", text, flags=re.DOTALL)
    text = re.sub(r"```.*?```", " ", text, flags=re.DOTALL)
    text = re.sub(r"!\[[^\]]*\]\([^)]*\)", " ", text)
    text = re.sub(r"\[([^\]]+)\]\([^)]*\)", r"\1", text)
    text = re.sub(r"[#>*_`|-]+", " ", text)
    return " ".join(text.split())[:4000]


def _label(part: str) -> str:
    """Return the display label for a section or directory name."""
    if part in SECTION_INFO:
        return SECTION_INFO[part][0]
    return part.replace("-", " ").replace("_", " ")


def _sidebar(prefix: str, active: str, counts: dict[str, int]) -> str:
    """Build the sidebar navigation and search box."""
    links = []
    for section in SECTIONS:
        count = counts.get(section, 0)
        if not count:
            continue
        label = _label(section)
        current = ' class="active"' if section == active else ""
        links.append(
            f'<a href="{prefix}{section}/index.html"{current}>'
            f"<span>{html.escape(label)}</span>"
            f'<span class="count">{count}</span></a>'
        )
    references = [
        f'<a href="{prefix}README.html">Overview</a>',
        f'<a href="{prefix}CONVENTIONS.html">File conventions</a>',
    ]
    return f"""<aside class="sidebar">
<a class="brand" href="{prefix}index.html">
<span class="brand-dot"></span>brain</a>
<p class="tagline">Purple security knowledge base</p>
<div class="search">
<input id="q" type="search" autocomplete="off"
placeholder="Search notes, tools, cases...">
<div id="results" aria-live="polite"></div>
</div>
<p class="nav-label">Sections</p>
<nav class="nav">{"".join(links)}</nav>
<p class="nav-label">Reference</p>
<nav class="nav">{"".join(references)}</nav>
</aside>"""


def _page(
    title: str,
    active: str,
    body: str,
    prefix: str,
    counts: dict[str, int],
) -> str:
    """Wrap page content in the HTML document shell."""
    sidebar = _sidebar(prefix, active, counts)
    suffix = "" if title.casefold() == "brain" else " · brain"
    return f"""<!doctype html>
<html lang="en"><head><meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>{html.escape(title)}{suffix}</title>
<link rel="stylesheet" href="{prefix}assets/style.css"></head>
<body data-root="{html.escape(prefix)}">
<div class="shell">{sidebar}
<main class="main"><div class="wrap">{body}</div></main>
</div>
<script src="{prefix}assets/search.js"></script>
</body></html>
"""


def _breadcrumb(relative: str, prefix: str, title: str) -> str:
    """Build the breadcrumb trail for a page."""
    parts = relative.split("/")
    crumbs = [f'<a href="{prefix}index.html">brain</a>']
    href = prefix
    for part in parts[:-1]:
        href += part + "/"
        crumbs.append(
            f'<a href="{href}index.html">{html.escape(_label(part))}</a>'
        )
    crumbs.append(f"<span>{html.escape(title)}</span>")
    return (
        '<p class="breadcrumb">'
        + ' <span class="sep">/</span> '.join(crumbs)
        + "</p>"
    )


def _article(
    relative: str, title: str, prefix: str, rendered: str
) -> str:
    """Build one Markdown page body."""
    return f"""{_breadcrumb(relative, prefix, title)}
<article class="prose">{rendered}</article>
<footer class="foot">Generated from the repository Markdown by
<strong>brain export</strong>.</footer>"""


def _source_body(relative: str, page: dict, prefix: str) -> str:
    """Build a styled read-only page for one extracted source file."""
    source = page["source"]
    raw_name = source.rsplit("/", 1)[-1]
    lines = page["lines"]
    plural = "line" if lines == 1 else "lines"
    return f"""{_breadcrumb(relative, prefix, page["title"])}
<article class="prose source-page">
<p class="eyebrow">Source extract</p>
<h1>{html.escape(page["title"])}</h1>
<p class="lede">Read-only view of
<code>{html.escape(source)}</code>.</p>
<div class="source-meta">
<span class="pill">{html.escape(page["language"])}</span>
<span>{lines} {plural}</span>
<a href="{html.escape(raw_name, quote=True)}">Download raw file</a>
</div>
{_code_block(page["code"], page["language"], numbered=True)}
</article>
<footer class="foot">Generated from the repository source by
<strong>brain export</strong>.</footer>"""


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
    for child in _directory_children(directory, pages):
        text = child[:-5] if child.endswith(".html") else child
        plain = text.rstrip("/")
        if plain.endswith(CODE_SUFFIXES):
            label = plain
        else:
            label = _label(plain)
        href = child if child.endswith(".html") else child + "index.html"
        css = ' class="dir"' if child.endswith("/") else ""
        items.append(
            f'<li><a{css} href="{href}">{html.escape(label)}</a></li>'
        )
    return '<ul class="listing">' + "".join(items) + "</ul>"


def _shell_eyebrow(text: str) -> str:
    """Return the small section label above a heading."""
    return f'<p class="eyebrow">{html.escape(text)}</p>'


def _index_body(pages: dict[str, dict], counts: dict[str, int]) -> str:
    """Build the site home page."""
    total = len(pages)
    cards = []
    for section in SECTIONS:
        count = counts.get(section, 0)
        if not count:
            continue
        title, description, group = SECTION_INFO[section]
        cards.append(
            f'<a class="section-card" href="{section}/index.html">'
            f'<span class="kicker">{html.escape(group)}</span>'
            f"<h3>{html.escape(title)}</h3>"
            f"<p>{html.escape(description)}</p>"
            f'<span class="count">{count} pages</span></a>'
        )
    references = (
        '<div class="references">'
        '<a href="README.html">Repository overview</a>'
        '<a href="CONVENTIONS.html">File conventions</a>'
        "</div>"
    )
    return f"""<section class="hero">
<p class="eyebrow">Purple security knowledge base</p>
<h1>Find the note before you need it.</h1>
<p class="lede">Offensive technique, tools and lab evidence on one side.
Defensive controls, detection signals and review procedures on the other.
Everything shares one index, so one search covers the whole repository.</p>
<div class="hero-stats">
<div><strong>{total}</strong><span>Pages</span></div>
<div><strong>{len(counts)}</strong><span>Sections</span></div>
<div><strong>{sum(counts.values())}</strong><span>Notes and cases</span></div>
</div>
{references}
</section>
<h2 class="grid-title">Browse the repository</h2>
<div class="section-grid">{"".join(cards)}</div>"""


def clean_site(root: Path, out: Path) -> None:
    """Remove one generated output directory after a safety check."""
    resolved_root = root.resolve()
    resolved_out = out.resolve()
    if resolved_out.parent == resolved_out:
        raise ValueError("refusing to clean a filesystem root")
    if resolved_out == resolved_root or resolved_root.is_relative_to(
        resolved_out
    ):
        raise ValueError("refusing to clean the repository root or its parent")
    if resolved_out.is_relative_to(resolved_root):
        first = resolved_out.relative_to(resolved_root).parts[0]
        if first in SECTIONS or first in {".git", "brain_core", "tests"}:
            raise ValueError(
                "refusing to clean a source directory; choose dist/ or "
                "another output path"
            )
    if resolved_out.exists():
        if not resolved_out.is_dir():
            raise ValueError(f"output is not a directory: {resolved_out}")
        shutil.rmtree(resolved_out)


class _LinkParser(HTMLParser):
    """Collect href and src values from one generated page."""

    def __init__(self) -> None:
        super().__init__(convert_charrefs=True)
        self.links: list[str] = []

    def handle_starttag(self, tag, attrs) -> None:
        for name, value in attrs:
            if name in {"href", "src"} and value:
                self.links.append(value)


def _site_target(
    page: Path, link: str, out: Path
) -> tuple[Path | None, bool]:
    """Resolve one link and report whether it stays inside the site."""
    parts = urlsplit(link.strip())
    if parts.scheme or parts.netloc or not parts.path:
        return None, True
    path = unquote(parts.path)
    target = (page.parent / path).resolve()
    try:
        target.relative_to(out.resolve())
    except ValueError:
        return target, False
    return target, True


def check_site(out: Path) -> list[dict]:
    """Return broken internal links in a generated site."""
    out = out.resolve()
    pages = sorted(out.rglob("*.html"))
    broken: list[dict] = []
    for page in pages:
        parser = _LinkParser()
        try:
            parser.feed(page.read_text(encoding="utf-8", errors="replace"))
        except OSError:
            broken.append(
                {"page": str(page), "target": "unreadable page"}
            )
            continue
        for link in parser.links:
            target, inside = _site_target(page, link, out)
            if target is None:
                continue
            if not inside or not target.exists() or (
                target.is_dir() and not (target / "index.html").is_file()
            ):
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
                if not target.is_file():
                    broken.append({"page": "search-index.json", "target": url})
    return broken


def export_site(root: Path, out: Path) -> dict:
    """Write the static site and return its page and index counts."""
    out.mkdir(parents=True, exist_ok=True)
    assets = out / "assets"
    assets.mkdir(exist_ok=True)
    (assets / "style.css").write_text(STYLE, encoding="utf-8")
    (assets / "search.js").write_text(SEARCH, encoding="utf-8")

    pages: dict[str, dict] = {}
    for section in SECTIONS:
        directory = root / section
        if not directory.is_dir():
            continue
        for source in sorted(directory.rglob("*.md")):
            if not source.is_file():
                continue
            relative = (
                source.relative_to(root).with_suffix(".html").as_posix()
            )
            text = _read(source)
            pages[relative] = {
                "title": _title(text, source.stem),
                "section": section,
                "text": _plain(text),
                "html": render_markdown(text),
            }
        for source in sorted(directory.rglob("*")):
            if not source.is_file():
                continue
            suffix = source.suffix.lower()
            if suffix not in CODE_LANGUAGES:
                continue
            relative = source.relative_to(root).as_posix() + ".html"
            code = _read(source)
            pages[relative] = {
                "title": source.name,
                "section": section,
                "kind": "source",
                "source": source.relative_to(root).as_posix(),
                "language": CODE_LANGUAGES[suffix],
                "lines": len(code.splitlines()),
                "code": code,
                "text": " ".join(code.split())[:4000],
            }

    for name in ROOT_PAGES:
        source = root / name
        if not source.is_file():
            continue
        text = _read(source)
        relative = name[:-3] + ".html"
        pages[relative] = {
            "title": _title(text, source.stem),
            "section": "root",
            "text": _plain(text),
            "html": render_markdown(text),
        }

    counts = {
        section: sum(
            1 for page in pages.values() if page["section"] == section
        )
        for section in SECTIONS
    }

    for relative, page in pages.items():
        depth = relative.count("/")
        prefix = "../" * depth
        if page.get("kind") == "source":
            body = _source_body(relative, page, prefix)
        elif page["section"] == "root":
            source = relative[:-5] + ".md"
            label = ROOT_LABELS.get(source, "Reference")
            body = (
                f'<p class="eyebrow">{html.escape(label)}</p>'
                f'<article class="prose">{page["html"]}</article>'
                '<footer class="foot">Generated from the repository Markdown '
                "by <strong>brain export</strong>.</footer>"
            )
        else:
            body = _article(relative, page["title"], prefix, page["html"])
        target = out / relative
        target.parent.mkdir(parents=True, exist_ok=True)
        target.write_text(
            _page(page["title"], page["section"], body, prefix, counts),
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
        top = directory.split("/")[0]
        if directory in SECTION_INFO:
            title, description, group = SECTION_INFO[directory]
            body = (
                f'{_shell_eyebrow(group)}<h1>{html.escape(title)}</h1>'
                f'<p class="lede">{html.escape(description)}</p>'
                f"{_listing(directory, pages)}"
            )
        else:
            title = _label(directory.rsplit("/", 1)[-1])
            body = (
                f'{_shell_eyebrow(_label(top))}<h1>{html.escape(title)}</h1>'
                f'<p class="lede">Pages under '
                f"<code>{html.escape(directory)}/</code>.</p>"
                f"{_listing(directory, pages)}"
            )
        depth = directory.count("/") + 1
        prefix = "../" * depth
        document = _page(title, top, body, prefix, counts)
        target = out / directory / "index.html"
        target.parent.mkdir(parents=True, exist_ok=True)
        target.write_text(document, encoding="utf-8")

    index_body = _index_body(pages, counts)
    (out / "index.html").write_text(
        _page("brain", "index", index_body, "", counts), encoding="utf-8"
    )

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

    workflow = root / ".github"
    if workflow.is_dir():
        shutil.copytree(workflow, out / ".github", dirs_exist_ok=True)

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

    return {"pages": len(pages), "index": len(index), "out": str(out)}
