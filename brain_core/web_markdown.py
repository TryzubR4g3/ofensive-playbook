"""Render the static edition’s Markdown subset, escaping source HTML."""

import html
import re
from urllib.parse import unquote, urlsplit, urlunsplit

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
FENCE = re.compile(r"^(\s*)(`{3,}|~{3,})(.*)$")
HEADING = re.compile(r"^(#{1,6})\s+(.+?)\s*$")
TABLE_SEPARATOR = re.compile(r"^\s*\|?[\s:|-]+\|[\s:|-]*$")
HR = re.compile(r"^\s*(?:-{3,}|\*{3,}|_{3,})\s*$")
LIST_ITEM = re.compile(r"^\s*[-*+]\s+(.*)$")
ORDERED_ITEM = re.compile(r"^\s*\d+\.\s+(.*)$")


def _rewrite_url(url: str, image: bool = False) -> str | None:
    """Only emit document links, mail addresses and HTTP(S) resources."""
    if any(ord(char) < 32 or char == "\\" for char in url):
        return None
    try:
        parts = urlsplit(url)
    except ValueError:
        return None
    if parts.scheme or parts.netloc:
        allowed = {"https", "http"} if image else {"https", "http", "mailto"}
        return url if parts.scheme in allowed else None
    path = parts.path
    if not image:
        if path.endswith(".md"):
            path = path[:-3] + ".html"
        elif path.endswith("/"):
            path += "index.html"
        elif path.lower().endswith((*CODE_LANGUAGES, ".txt")):
            path += ".html"
    return urlunsplit(("", "", path, parts.query, parts.fragment))


INLINE = re.compile(
    r"(?P<code>\x60[^\x60]+\x60)"
    r'|(?P<link>!?\[(?P<label>[^\]]*)\]\(\s*'
    r'(?:<(?P<angle>[^>\n]+)>|(?P<url>[^\s)]+))'
    r'(?:\s+"[^"]*")?\s*\))'
    r"|<(?P<auto>https?://[^<>\s]+)>"
)
EMPHASIS = re.compile(r"(\*\*|~~|\*)(.+?)\1")


def _emphasis(text: str) -> str:
    tags = {"**": "strong", "~~": "del", "*": "em"}
    return EMPHASIS.sub(
        lambda m: f"<{tags[m[1]]}>{m[2]}</{tags[m[1]]}>", html.escape(text)
    )


def _inline(text: str) -> str:
    """Parse source tokens once so generated attributes stay opaque."""
    chunks = []
    end = 0
    for match in INLINE.finditer(text):
        chunks.append(_emphasis(text[end:match.start()]))
        end = match.end()
        if match["code"]:
            chunks.append(f"<code>{html.escape(match[0][1:-1])}</code>")
            continue
        image = match[0].startswith("!")
        label = match["auto"] or match["label"]
        url = _rewrite_url(
            match["auto"] or match["angle"] or match["url"], image)
        if url is None:
            chunks.append(html.escape(label))
        elif image:
            chunks.append(
                f'<img src="{html.escape(url)}" alt="{html.escape(label)}"'
                ' loading="lazy">'
            )
        else:
            label_html = _emphasis(
                label) if match["auto"] else _label_inline(label)
            chunks.append(f'<a href="{html.escape(url)}">{label_html}</a>')
    chunks.append(_emphasis(text[end:]))
    return "".join(chunks)


def _label_inline(label: str) -> str:
    return "".join(
        f"<code>{html.escape(part[1:-1])}</code>"
        if index % 2 else _emphasis(part)
        for index, part in enumerate(re.split(r"(\x60[^\x60]+\x60)", label))
    )


def _slug(text: str, *, legacy: bool = False) -> str:
    """Return a stable heading anchor."""
    plain = re.sub(r"`([^`]+)`", r"\1", text)
    plain = re.sub(r"\[([^\]]+)\]\([^)]*\)", r"\1", plain)
    plain = re.sub(r"[^\w\s-]", "", plain, flags=re.UNICODE)
    plain = re.sub(r"[\s_]+" if legacy else r"\s", "-", plain.strip().lower())
    return plain or "section"


def _table(lines: list[str], start: int) -> tuple[str, int]:
    """Render a Markdown table and return the next line."""
    rows: list[list[str]] = []
    index = start
    while index < len(lines) and lines[index].strip() and "|" in lines[index]:
        if not TABLE_SEPARATOR.match(lines[index]):
            content = lines[index].strip().strip("|")
            row = [
                cell.strip().replace(r"\|", "|")
                for cell in re.split(r"(?<!\\)\|", content)
            ]
            rows.append(row)
        index += 1
    if not rows:
        return "", index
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
    return f'<div class="table-wrap">{table}</div>', index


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


LEXEMES = re.compile(
    r"""(?P<string>"(?:\\.|[^"\\\n])*"|'(?:\\.|[^'\\\n])*')"""
    r"|\b(?P<number>\d+(?:\.\d+)?)\b"
    r"|\b(?P<key>if|else|for|while|return|def|import|from|class|function"
    r"|const|let|true|false|null|select|where|and|or)\b",
    re.IGNORECASE,
)
HIGHLIGHT = {"python", "py", "js", "javascript", "json",
             "sql", "c", "php", "powershell", "bash", "sh"}


def _highlight(code: str, language: str) -> str:
    if language.lower() not in HIGHLIGHT:
        return html.escape(code)
    parts = []
    end = 0
    for match in LEXEMES.finditer(code):
        parts.append(html.escape(code[end:match.start()]))
        parts.append(
            f'<span class="tok-{match.lastgroup}">'
            f'{html.escape(match[0])}</span>'
        )
        end = match.end()
    parts.append(html.escape(code[end:]))
    return "".join(parts)


def render_code_block(
    code: str, language: str = "", numbered: bool = False
) -> str:
    """Keep literal newlines in the DOM for selection and clipboard access."""
    label = html.escape(language or "text")
    if numbered:
        body = "\n".join(
            f'<span class="line">{_highlight(line, language)}</span>'
            for line in code.splitlines()
        )
        if code.endswith("\n"):
            body += "\n"
    else:
        body = _highlight(code, language)
    css = "code-block numbered" if numbered else "code-block"
    return (
        f'<div class="{css}"><div class="code-bar">'
        f'<span class="code-lang">{label}</span>'
        '<button class="copy-btn" type="button" aria-live="polite">'
        'Copy</button></div>'
        f'<pre tabindex="0"><code>{body}</code></pre></div>'
    )


def _section_links(body: str, headings: list[str], ids: set[str]) -> str:
    """Reconnect old contents links after numbering or subtitles changed.

    Only reconnect a unique matching heading. A missing section stays
    identifiable in the contents without sending readers to a dead anchor.
    """
    def key(anchor):
        return re.sub(r"-+", "-", re.sub(r"^\d+-", "", anchor))

    def resolve(match):
        fragment = unquote(html.unescape(match[1]))
        if fragment in ids:
            return match[0]
        wanted = key(fragment)
        candidates = [
            anchor for anchor in headings
            if key(anchor) == wanted or key(anchor).startswith(wanted + "-")
        ]
        if len(candidates) == 1:
            return f'<a href="#{candidates[0]}">{match[2]}</a>'
        # Old case templates used these two names in their contents.
        # Link to a labelled overview when the exact section is absent.
        overview = {
            "initial-access": "attack-chain-overview",
            "key-takeaways": "defensive-takeaways",
        }.get(fragment)
        if (not candidates and overview in headings
                and "table-of-contents" in headings):
            return f'<a href="#{overview}">{match[2]} (overview)</a>'
        return (
            f'<span data-unresolved="#{match[1]}">{match[2]} '
            '<small>(section unavailable)</small></span>'
        )

    return re.sub(r'<a href="#([^"]+)">(.*?)</a>', resolve, body)


def render_markdown(text: str) -> str:
    """Render the supported Markdown subset to HTML."""
    lines = text.splitlines()
    output: list[str] = []
    headings = []
    reserved = {
        "main-content", "q", "results", "matches", "menu-button", "navigation",
        "theme", "scope", "kind", "more", "library", "library-title", "scale",
        "focus-mode", "annotation", "bookmarks", "recent", "backup", "restore",
        "backup-file", "clear-history",
    }
    used_ids = reserved.copy()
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
            output.append(render_code_block(chr(10).join(code), language))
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
            anchor = base
            count = 0
            while anchor in used_ids:
                count += 1
                anchor = f"{base}-{count}"
            used_ids.add(anchor)
            headings.append(anchor)
            legacy = _slug(raw, legacy=True)
            if legacy not in used_ids:
                output.append(f'<span id="{legacy}"></span>')
                used_ids.add(legacy)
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
    return _section_links("\n".join(output), headings, used_ids - reserved)


def page_title(text: str, fallback: str) -> str:
    """Return the first H1 or a fallback title."""
    match = re.search(r"^#\s+(.+)$", text, re.MULTILINE)
    return match[1].strip() if match else fallback


def plain_text(text: str) -> str:
    """Return plain text for the search index."""
    text = re.sub(r"<!--.*?-->", " ", text, flags=re.DOTALL)
    text = re.sub(r"!\[[^\]]*\]\([^)]*\)", " ", text)
    text = re.sub(r"\[([^\]]+)\]\([^)]*\)", r"\1", text)
    return " ".join(text.split())
