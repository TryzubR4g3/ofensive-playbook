#!/usr/bin/env python3
"""
brain - CLI index for the Writeups second-brain.

Zero-dependency Python 3. Works on Linux and Git Bash on Windows.

Usage
-----
  brain guide                    Beginner examples and search recipes.
  brain <topic> [keyword]        Search inside a curated topic scope.
                                 `brain enumeration find` -> every `find`
                                 command in enumeration tools/exploits,
                                 with file:line.
  brain topics                   List every topic and what it covers.
  brain defense --help           Browse defensive techniques,
                                 tools and advisories.

  brain find <query>             Beginner-friendly alias for `search`.
  brain search <query>           Case-insensitive search across every note,
                                 script and writeup. Every word must appear
                                 on the line: `kerberos asrep` is an AND.
  brain search <cat> <query>     Scope to one section: tools, techniques,
                                 exploits, payloads, privesc, playbooks,
                                 scripts, defense, docs, writeups.
  brain search --json <query>    Machine-readable results
                                 (section, path, matches).
  brain cmd    <query>           Grep inside fenced ``` code blocks only.
                                 Lines below `Command:`, `CLI:` or
                                 `<!-- brain:command -->` also count.

  brain tool      [name]                Show a tool note (or list all).
  brain tool      <name> search <kw>    Search keyword inside one
                                         tool note.
  brain exploit   [name]                Show an exploit note (or list all).
  brain exploit   <name> search <kw>    Search keyword inside one
                                         exploit note.
  brain technique <name> search <kw>    Search keyword inside a technique note.
  brain writeup   <name> search <kw>    Search keyword inside a writeup.
  brain payload   [name]                Show a payload/snippet note
                                         (or list all).
  brain tool      <name> --json        All matching note paths as JSON.
  brain script    [name]                Show a script extract (or list all).
  brain list    [tools|exploits|payloads|scripts|defense|docs|writeups|all]

  brain used-on <Machine>        Every note tagged "Used on: <Machine>".
  brain backrefs <note>          Every writeup that links to <note>.
  brain open    <path>           Open in $EDITOR (falls back to cat).

  brain check                    Validate Markdown links, notes and reports.
  brain orphans [--json]         Notes with no inbound link.
  brain completion <shell>       Print bash, zsh or PowerShell completion.
  brain machine <name>           Notes and writeup for one machine.
  brain coverage                 Offensive families against controls.
  brain cve <CVE-ID>             Notes and writeups that cite a CVE.
  brain cwe <CWE-ID>             Notes that cite a CWE.
  brain path [name]              Curated study routes.
  brain code <language> <term>  Search native script extracts.
  brain export [--out DIR]       Build the HTML edition; --clean and --check
                                 manage stale output and generated links.
  brain new writeup <path>       Scaffold a lab or web writeup.
  brain lint <file|--all>        Validate writeup report blocks.
  brain scripts check            Syntax-check extracted scripts.

  brain --color=always <cmd>      Force ANSI color output.
  brain --color=never <cmd>       Disable ANSI color output.

Tool notes do not store writeup backlink lists. Writeups link to notes, and
`brain backrefs <note>` derives backlinks from those writeup links when you
need to see where a technique was used.

Examples
--------
  brain enumeration find                      # find enum commands
  brain fuzz ffuf                             # every ffuf invocation tagged
  brain privesc sudo                          # privesc-scoped "sudo" hits
  brain creds grep                            # credential-hunting greps
  brain shells                                # all reverse-shell one-liners
  brain web curl                              # curl usage in web exploits
  brain ad kerberos                           # AD/Kerberos-specific commands
  brain find "nc -lvnp"                       # broad search when unsure
  brain find "kerberos asrep"                 # both words on the same line
  brain find scripts "reverse shell"          # one section only
  brain find --json kerberos | jq .           # structured results
  brain cmd "find /"                          # command-block-only search
  brain tool metasploit search route          # search 'route' in its note
  brain exploit eternalblue search nmap       # search inside one note
  brain writeup Billing search meterpreter    # search inside one writeup
"""

from __future__ import annotations

import json
import os
import re
import subprocess
from pathlib import Path
from typing import Iterable, NamedTuple

from . import ROOT
from .aliases import (
    canonical as canonical_alias,
    key as name_key,
    suggestions as name_suggestions,
)
from .legacy_topics import TOPIC_ALIASES, TOPICS
from .terminal import (
    blue,
    bold,
    bright_blue,
    bright_cyan,
    bright_green,
    bright_magenta,
    cyan,
    dim,
    green,
    magenta,
    red,
    yellow,
)

DIRS = {
    "tools": [ROOT / "tools"],
    "exploits": [ROOT / "exploits"],
    "privesc": [ROOT / "privesc"],
    "playbooks": [ROOT / "playbooks"],
    "techniques": [ROOT / "techniques"],
    "payloads": [ROOT / "payloads"],
    "scripts": [ROOT / "scripts"],
    "defense": [ROOT / "defense"],
    "docs": [ROOT / "docs"],
    "writeups": [ROOT / "writeups"],
}

SEARCH_PREVIEW_LIMIT = 8

# Each section keeps one colour everywhere it appears: badges, lists and stats.
SECTION_STYLES = {
    "tools": cyan,
    "techniques": blue,
    "exploits": red,
    "payloads": magenta,
    "privesc": yellow,
    "playbooks": green,
    "scripts": bright_magenta,
    "defense": bright_green,
    "docs": bright_cyan,
    "writeups": bright_blue,
}

CATEGORY_ORDER = {cat: i for i, cat in enumerate(SECTION_STYLES)}


def _section_badge(cat: str) -> str:
    """Return a colored section badge."""
    return SECTION_STYLES.get(cat, cyan)(f"[{cat}]")


class Terms:
    """Query matcher where every whitespace-separated term must appear.

    Multi-word queries behave like a search box: `kerberos asrep` returns lines
    that mention both terms, in any order and any case. The pattern highlights
    every term, longest first so `nc -lvnp` highlights the whole flag.
    """

    def __init__(self, query: str):
        self.query = query.strip()
        self.terms = [t for t in self.query.split() if t] or [self.query]
        self.pattern = re.compile(
            "|".join(
                re.escape(t) for t in sorted(self.terms, key=len, reverse=True)
            ),
            re.IGNORECASE,
        )

    def matches(self, line: str) -> bool:
        low = line.lower()
        return all(term.lower() in low for term in self.terms)

    def is_phrase(self, line: str) -> bool:
        return bool(self.query) and self.query.lower() in line.lower()


def _line_matches(line: str, matcher: "Terms | re.Pattern") -> bool:
    if isinstance(matcher, Terms):
        return matcher.matches(line)
    return bool(matcher.search(line))


def _pattern_of(matcher: "Terms | re.Pattern") -> re.Pattern:
    return matcher.pattern if isinstance(matcher, Terms) else matcher


def _shorten(text: str, width: int = 140) -> str:
    return text if len(text) <= width else text[: width - 1] + "..."


def _separator(label: str = "") -> str:
    width = 78
    if not label:
        return dim("-" * width)
    raw = f" {label} "
    return dim("-" * 2) + bold(raw) + dim("-" * max(2, width - len(raw) - 2))


def _highlight(line: str, pat: re.Pattern) -> str:
    return pat.sub(lambda m: yellow(bold(m.group(0))), line)


def _strip_command_wrappers(line: str) -> str:
    """Remove prompts, wrappers and env assignments."""
    stripped = line.strip()
    for prompt in ("$ ", "# ", "> ", "PS> "):
        if stripped.startswith(prompt):
            stripped = stripped[len(prompt):].lstrip()

    wrappers = {
        "sudo",
        "proxychains",
        "proxychains4",
        "rlwrap",
        "winpty",
        "xargs",
        "env",
    }
    parts = stripped.split()
    while parts and parts[0].lower() in wrappers:
        parts = parts[1:]
    while parts and re.match(r"^[A-Za-z_][A-Za-z0-9_]*=", parts[0]):
        parts = parts[1:]
    return " ".join(parts)


def _command_token(line: str) -> str | None:
    stripped = _strip_command_wrappers(line)
    if not stripped or stripped.startswith(
        ("#", "//", "/*", "*", "|", "}", "]", ")")
    ):
        return None
    token = stripped.split(None, 1)[0].strip("\"'`")
    token = Path(token).name if "/" in token or "\\" in token else token
    token = token.lower()
    if not re.match(r"^[a-z0-9_.+-]{2,}$", token):
        return None
    if "." in token and not token.endswith(
        (".py", ".ps1", ".sh", ".exe", ".php", ".rb", ".pl")
    ):
        return None
    return token


def command_prefixes() -> set[str]:
    """Build command tokens from tool notes, not a manual list."""
    global _COMMAND_PREFIXES
    if _COMMAND_PREFIXES is not None:
        return _COMMAND_PREFIXES

    prefixes: set[str] = set()
    for p in iter_category("tools"):
        prefixes.add(p.stem.lower())

        in_code = False
        for line in read_text(p).splitlines():
            if line.lstrip().startswith("```"):
                in_code = not in_code
                continue
            if not in_code:
                continue
            token = _command_token(line)
            if token:
                prefixes.add(token)

    prefixes.update(
        {"bash", "sh", "python", "python3", "powershell", "cmd", "pwsh"}
    )
    _COMMAND_PREFIXES = prefixes
    return prefixes


def _looks_like_command_line(line: str) -> bool:
    stripped = _strip_command_wrappers(line)
    if not stripped:
        return False
    if stripped.startswith(("./", "../", "/")):
        return True
    token = _command_token(stripped)
    return bool(token and token in command_prefixes())


def _format_hit_line(
    lineno: int,
    line: str,
    pat: re.Pattern,
    *,
    command_hint: bool = False,
    platform: str | None = None,
) -> str:
    shortened = _shorten(line.rstrip())
    rendered = _highlight(shortened, pat)

    # Color a command by platform.
    if platform:
        platform_color_map = {
            "linux": cyan,
            "windows": red,
            "cross-platform": green,
            "docker": blue,
            "sql": yellow,
            "http": green,
            "python": yellow,
        }
        color_func = platform_color_map.get(platform, cyan)
        badge = f"[{platform}]"
        rendered = f"{color_func(badge)} {color_func(rendered)}"
    elif command_hint or _looks_like_command_line(line):
        rendered = cyan(rendered)

    return f"  {dim(str(lineno)).rjust(5)}  {rendered}"


def print_note(p: Path) -> None:
    """Print a note with simple terminal styling."""
    in_code = False
    for line in read_text(p).splitlines():
        stripped = line.lstrip()
        if stripped.startswith("```"):
            in_code = not in_code
            print(dim(line))
        elif in_code:
            print(cyan(line))
        elif stripped.startswith("#"):
            print(bold(line))
        elif "Used on:" in line:
            print(green(line))
        else:
            print(line)


def _is_within_root(path: Path) -> bool:
    try:
        path.resolve().relative_to(ROOT)
        return True
    except ValueError:
        return False


_BACKREF_INDEX: dict[str, list[tuple[Path, int, str]]] | None = None
_COMMAND_PREFIXES: set[str] | None = None


COMMAND_HINT_MARKERS = (
    "<!-- brain:command -->",
    "<!-- brain:commands -->",
    "[COMMAND]",
    "[COMMANDS]",
    "Command:",
    "Commands:",
    "CLI:",
)

CATEGORY_COMMANDS = {
    "tool": "tools",
    "tools": "tools",
    "exploit": "exploits",
    "exploits": "exploits",
    "payload": "payloads",
    "payloads": "payloads",
    "playbook": "playbooks",
    "playbooks": "playbooks",
    "technique": "techniques",
    "techniques": "techniques",
    "privesc": "privesc",
    "script": "scripts",
    "scripts": "scripts",
    "defense": "defense",
    "defensive": "defense",
    "doc": "docs",
    "docs": "docs",
    "documentation": "docs",
    "writeup": "writeups",
    "writeups": "writeups",
}

SEARCH_CATEGORY_ALIASES = {
    **CATEGORY_COMMANDS,
    "escalation": "privesc",
}

COMMAND_SEARCH_ALIASES = {"commands", "command", "cmd"}

# Standalone extracts keep their native extension, so the scripts category is
# indexed by suffix instead of only Markdown.
CODE_SUFFIXES = (".py", ".sh", ".ps1", ".c", ".php", ".js", ".sql", ".asp")


# ---- File walkers ----


def iter_category(cat: str) -> Iterable[Path]:
    """Yield files in one section."""
    for d in DIRS[cat]:
        if not d.is_dir():
            continue
        if cat == "payloads":
            patterns = ["*.md", "*.txt"]
        elif cat == "scripts":
            patterns = ["*.md", *(f"*{suffix}" for suffix in CODE_SUFFIXES)]
        else:
            patterns = ["*.md"]
        seen: set[Path] = set()
        for pattern in patterns:
            for p in sorted(d.rglob(pattern)):
                if p in seen:
                    continue
                # Scripts keeps its inventory indexes next to the code.
                if cat == "scripts" and p.name == "README.md":
                    continue
                seen.add(p)
                yield p


def iter_all() -> Iterable[tuple[str, Path]]:
    """Yield every section and file."""
    for cat in (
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
    ):
        for p in iter_category(cat):
            yield cat, p


def relpath(p: Path) -> str:
    try:
        return str(p.relative_to(ROOT))
    except ValueError:
        return str(p)


def read_text(p: Path) -> str:
    """Read a file with the repository encoding fallbacks."""
    encodings = ("utf-8", "utf-8-sig", "cp1252", "latin-1")
    for enc in encodings:
        try:
            return _repair_text(p.read_text(encoding=enc))
        except UnicodeDecodeError:
            continue
        except OSError:
            return ""
    try:
        return _repair_text(p.read_text(encoding="utf-8", errors="replace"))
    except OSError:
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


class LineHit(NamedTuple):
    lineno: int
    text: str
    in_code: bool
    # Values: linux, windows, cross-platform, docker, sql, http, python.
    platform: str | None = None


def scan_markdown(p: Path) -> list[LineHit]:
    """Scan Markdown and tag code or command lines."""
    text = read_text(p)
    if not text:
        return []
    lines: list[LineHit] = []
    in_code = False
    command_hint_lines = 0
    current_platform = None
    platform_pattern = re.compile(
        r"<!--\s*cmd:\s*"
        r"(linux|windows|cross-platform|docker|sql|http|python)\s*-->"
    )

    for i, line in enumerate(text.splitlines(), 1):
        stripped = line.strip()

        # Detect the platform marker.
        platform_match = platform_pattern.search(stripped)
        if platform_match:
            current_platform = platform_match.group(1)
            lines.append(
                LineHit(i, line.rstrip(), False, platform=current_platform)
            )
            continue

        if stripped.startswith("```"):
            in_code = not in_code
            command_hint_lines = 0
            # Clear the platform when the code block ends.
            if not in_code:
                current_platform = None
            continue
        if any(
            marker.lower() in stripped.lower()
            for marker in COMMAND_HINT_MARKERS
        ):
            command_hint_lines = 2
            lines.append(
                LineHit(
                    i,
                    line.rstrip(),
                    in_code,
                    platform=current_platform if in_code else None,
                )
            )
            continue
        is_command_hint = command_hint_lines > 0 and bool(stripped)
        lines.append(
            LineHit(
                i,
                line.rstrip(),
                in_code or is_command_hint,
                platform=(
                    current_platform if (in_code or is_command_hint) else None
                ),
            )
        )
        if command_hint_lines > 0 and stripped:
            command_hint_lines -= 1
    return lines


# ---- Topic resolution ----


def topic_files(name: str) -> list[Path]:
    """Resolve a topic to its files."""
    key = TOPIC_ALIASES.get(name, name)
    spec = TOPICS.get(key)
    if not spec:
        return []
    files: list[Path] = []
    # tools by exact stem
    tool_stems = {s.lower() for s in spec.get("tools", [])}
    for p in iter_category("tools"):
        if p.stem.lower() in tool_stems:
            files.append(p)
    # exploits
    if spec.get("all_exploits"):
        for cat in ("exploits", "privesc", "playbooks", "techniques"):
            files.extend(iter_category(cat))
    else:
        substrs = [s.lower() for s in spec.get("exploits", [])]
        if substrs:
            for cat in ("exploits", "privesc", "playbooks", "techniques"):
                for p in iter_category(cat):
                    stem = p.stem.lower()
                    if any(s in stem for s in substrs):
                        files.append(p)
    if spec.get("all_payloads"):
        files.extend(iter_category("payloads"))
    else:
        payload_substrs = [s.lower() for s in spec.get("payloads", [])]
        if payload_substrs:
            for p in iter_category("payloads"):
                stem = p.stem.lower()
                if any(s in stem for s in payload_substrs):
                    files.append(p)
    # dedupe, preserve order
    seen, out = set(), []
    for p in files:
        if p not in seen:
            seen.add(p)
            out.append(p)
    return out


# ---- Back-references ----

_LINK_TOKEN = re.compile(
    r"[\w./\\-]+\.(?:md|py|sh|ps1|c|php|js|sql|asp|txt)\b", re.IGNORECASE
)


def _build_backref_index() -> dict[str, list[tuple[Path, int, str]]]:
    """Map reusable note file names to the writeup lines that link to them.

    One regex pass per writeup line keeps this linear; the previous version
    compared every note name against every line.
    """
    note_names = {
        p.name
        for cat in (
            "tools",
            "exploits",
            "privesc",
            "playbooks",
            "techniques",
            "payloads",
            "scripts",
        )
        for p in iter_category(cat)
    }
    index: dict[str, list[tuple[Path, int, str]]] = {
        name: [] for name in note_names
    }
    for p in iter_category("writeups"):
        for i, line in enumerate(read_text(p).splitlines(), 1):
            linked = {
                m.group(0).replace("\\", "/").rsplit("/", 1)[-1]
                for m in _LINK_TOKEN.finditer(line)
            }
            for name in linked & note_names:
                index[name].append((p, i, line.strip()))
    return index


def backrefs(target: Path) -> list[tuple[Path, int, str]]:
    """Return writeup references to a note."""
    global _BACKREF_INDEX
    if _BACKREF_INDEX is None:
        _BACKREF_INDEX = _build_backref_index()
    return _BACKREF_INDEX.get(target.name, [])


# ---- Search primitives ----


def _grep_file(
    p: Path, matcher: "Terms | re.Pattern", code_only: bool = False
) -> list[tuple[int, str, bool, str | None]]:
    """Return matching lines and their code metadata."""
    # Plain-text payload lists and standalone scripts: every line is code.
    if p.suffix != ".md":
        hits = []
        for i, line in enumerate(read_text(p).splitlines(), 1):
            line = line.rstrip()
            if line and _line_matches(line, matcher):
                hits.append((i, line, True, None))
        return hits
    hits: list[tuple[int, str, bool, str | None]] = []
    for hit in scan_markdown(p):
        if code_only and not hit.in_code:
            continue
        if _line_matches(hit.text, matcher):
            hits.append((hit.lineno, hit.text, hit.in_code, hit.platform))
    hits.sort(key=lambda x: (not x[2], x[0]))
    return hits


def _looks_command_like(query: str) -> bool:
    q = query.lower()
    if any(
        marker in q
        for marker in (
            " -",
            "--",
            "/",
            "\\",
            "$",
            "|",
            ">",
            "<",
            "=",
            "http://",
            "https://",
        )
    ):
        return True
    token = _command_token(q)
    return bool(token and token in command_prefixes())


def _topic_hits(
    p: Path, matcher: "Terms | re.Pattern", query: str
) -> list[tuple[int, str, str | None]]:
    """Return code and prose hits for a topic query."""
    scanned = scan_markdown(p)
    if not scanned:
        return []

    code_hits = [
        (h.lineno, h.text, h.platform)
        for h in scanned
        if h.in_code and _line_matches(h.text, matcher)
    ]
    prose_hits = [
        (h.lineno, h.text, None)
        for h in scanned
        if not h.in_code and _line_matches(h.text, matcher)
    ]

    if _looks_command_like(query):
        return code_hits

    return code_hits + prose_hits


# ---- Commands ----


def cmd_stats(argv: list[str]) -> int:
    """Print section and topic counts."""
    from .machines import machine_listing

    counts = {cat: sum(1 for _ in iter_category(cat)) for cat in DIRS}
    topics_count = len(TOPICS)
    machines = machine_listing(ROOT)
    parts = (
        ("tools", "tools"),
        ("exploits", "exploits"),
        ("privesc", "privesc"),
        ("techniques", "techniques"),
        ("playbooks", "playbooks"),
        ("payloads", "payloads"),
        ("scripts", "scripts"),
        ("defense", "defensive notes"),
        ("writeups", "writeups"),
    )
    print(
        " · ".join(
            f"{SECTION_STYLES[cat](str(counts.get(cat, 0)))} {dim(label)}"
            for cat, label in parts
        )
    )
    print(
        f"{bold(str(topics_count))} {dim('topics')} · "
        f"{bold(str(len(machines)))} {dim('machines tracked')}"
    )
    return 0


def cmd_topics(_: list[str]) -> int:
    """List every topic scope."""
    print(bold("Topics (usage: brain <topic> [keyword])\n"))
    for name, spec in TOPICS.items():
        desc = spec.get("desc", "")
        print(f"  {cyan(name):<18}  {desc}")
    print()
    print(
        dim(
            "Aliases: "
            + ", ".join(f"{a}->{t}" for a, t in TOPIC_ALIASES.items())
        )
    )
    return 0


def cmd_guide(_: list[str]) -> int:
    """Show worked search examples."""
    print(bold("Brain quick guide — offensive and defensive in one place\n"))
    print(
        "Search everything at once "
        "(notes, commands, payloads, scripts, writeups):"
    )
    print(
        f"  {cyan('brain search kerberos'):<42} "
        "every section, best match first"
    )
    print(
        f"  {cyan('brain search kerberos asrep'):<42} "
        "every word on the same line"
    )
    print(
        f"  {cyan('brain search scripts reverse'):<42} "
        "scope a search to one section"
    )
    print(
        f"  {cyan('brain search tools exploits kerberos'):<42} "
        "several sections at once"
    )
    print(
        f"  {cyan('brain search --json kerberos'):<42} "
        "structured output for scripts"
    )
    command_hint = cyan('brain cmd "nc -lvnp"')
    print(f"  {command_hint:<42} fenced command blocks only")
    print()
    print("Offensive material:")
    print(f"  {cyan('brain tool nmap'):<42} tool notes and their flags")
    print(f"  {cyan('brain exploit shadow'):<42} exploit notes")
    print(f"  {cyan('brain payload reverse-shell'):<42} payload snippets")
    print(
        f"  {cyan('brain script broken-brute'):<42} extracted scripts, by case"
    )
    print(
        f"  {cyan('brain writeup Billing search meterpreter'):<42} "
        "grep inside one writeup"
    )
    print()
    print("Defensive material:")
    print(
        f"  {cyan('brain defense search api'):<42} "
        "ranked techniques, tools, playbooks"
    )
    print(
        f"  {cyan('brain defense show api-mass-assignment'):<42} "
        "read a defensive note"
    )
    print(
        f"  {cyan('brain defense advisory CVE-2021-44228'):<42} "
        "remediation details"
    )
    print(f"  {cyan('brain defense audit'):<42} coverage and link issues")
    print()
    print("If you know the phase:")
    print(f"  {cyan('brain recon nmap'):<42} port scans and service discovery")
    print(
        f"  {cyan('brain enum find'):<42} Linux/Windows enumeration commands"
    )
    print(
        f"  {cyan('brain privesc sudo'):<42} local privilege escalation notes"
    )
    print(
        f"  {cyan('brain creds password'):<42} credential hunting and cracking"
    )
    print(f"  {cyan('brain web curl'):<42} HTTP payloads and web exploitation")
    print()
    print("If you remember one word:")
    search_hint = cyan('brain search "nc -lvnp"')
    print(f"  {search_hint:<42} broad search when unsure")
    print(
        f"  {cyan('brain used-on Overwatch'):<42} "
        "every note tagged with one machine"
    )
    print(
        f"  {cyan('brain backrefs nmap'):<42} "
        "writeups that link to that note"
    )
    print(f"  {cyan('brain stats'):<42} counts for every section")
    print()
    print(
        dim(
            "Sections: tools, techniques, exploits, payloads, privesc, "
            "playbooks, scripts, defense, docs, writeups."
        )
    )
    print(
        dim(
            "Topic aliases work too: enum, docker, db, "
            "credenciales, privilegios."
        )
    )
    return 0


def cmd_topic(topic: str, argv: list[str]) -> int:
    """Search one curated topic scope."""
    files = topic_files(topic)
    if not files:
        print(red(f"No files in topic '{topic}'."))
        print(
            dim(
                "Try `brain topics`, `brain guide`, or `brain find <keyword>`."
            )
        )
        return 1
    # No keyword - list scope
    if not argv:
        spec = TOPICS.get(TOPIC_ALIASES.get(topic, topic), {})
        keywords = spec.get("keywords", [])
        if keywords:
            pat = re.compile(
                "|".join(re.escape(k) for k in keywords), re.IGNORECASE
            )
            total = 0
            print(bold(f"Topic: {topic}  ({len(files)} files, keyword hints)"))
            for p in files:
                hits = _grep_file(p, pat, code_only=True)
                if not hits:
                    continue
                total += len(hits)
                print(f"\n{bold(green(relpath(p)))}")
                shown = 0
                for hit in hits:
                    if len(hit) == 4:
                        i, line, _, platform = hit
                    elif len(hit) == 3:
                        i, line, platform = hit
                    else:
                        i, line = hit[:2]
                        platform = None

                    if shown >= 5:
                        print(
                            dim(
                                f"  ... (+{len(hits) - 5} more - "
                                f"run: brain open {relpath(p)})"
                            )
                        )
                        break
                    line = line if len(line) <= 120 else line[:119] + "..."
                    highlight = pat.sub(lambda m: yellow(m.group(0)), line)
                    print(f"  :{i}  {highlight}")
                    shown += 1
            if total:
                print(
                    dim(
                        f"\n{total} topic hint(s). Add a keyword "
                        "for a narrower search."
                    )
                )
                return 0
        print(bold(f"Topic: {topic}  ({len(files)} files)"))
        for p in files:
            print(f"  {cyan(relpath(p))}")
        print(
            dim(
                "\nAdd a keyword to grep inside this scope, e.g. "
                f"`brain {topic} <keyword>`."
            )
        )
        return 0
    # Keyword grep within topic
    query = " ".join(argv)
    terms = Terms(query)
    pat = terms.pattern
    total = 0
    for p in files:
        hits = _topic_hits(p, terms, query)
        if not hits:
            continue
        total += len(hits)
        print(f"\n{bold(green(relpath(p)))}")
        shown = 0
        for i, line, platform in hits:
            if shown >= 5:
                print(
                    dim(
                        f"  ... (+{len(hits) - 5} more - "
                        f"run: brain open {relpath(p)})"
                    )
                )
                break
            line = line if len(line) <= 120 else line[:119] + "..."
            highlight = pat.sub(lambda m: yellow(m.group(0)), line)
            if platform:
                platform_color_map = {
                    "linux": cyan,
                    "windows": red,
                    "cross-platform": green,
                    "docker": blue,
                    "sql": yellow,
                    "http": green,
                    "python": yellow,
                }
                color_func = platform_color_map.get(platform, cyan)
                badge = f"[{platform}]"
                highlight = f"{color_func(badge)} {highlight}"
            print(f"  :{i}  {highlight}")
            shown += 1
        # Back-references
        refs = backrefs(p)
        if refs:
            print(dim("  used by:"))
            for rp, rl, rline in refs:
                short = (rline[:90] + "...") if len(rline) > 90 else rline
                print(f"    {blue(relpath(rp))}:{rl}  {dim(short)}")
    if total == 0:
        print(dim(f"(no '{query}' matches in topic '{topic}')"))
        print(
            dim(
                f"Try broader search: `brain find {query}` or "
                f"command-only search: `brain cmd {query}`"
            )
        )
    else:
        print(dim(f"\n{total} match(es) in {topic}"))
    return 0 if total else 1


def cmd_list(argv: list[str]) -> int:
    """List files in one section or all sections."""
    which = argv[0] if argv else "all"
    cats = tuple(CATEGORY_ORDER) if which == "all" else (which,)
    for cat in cats:
        if cat not in DIRS:
            print(red(f"Unknown category: {cat}"))
            return 2
        files = list(iter_category(cat))
        print(
            "\n"
            + bold("==")
            + " "
            + SECTION_STYLES.get(cat, cyan)(cat)
            + dim(f" ({len(files)})")
            + " "
            + bold("==")
        )
        for p in files:
            print(f"  {cyan(p.stem)}  {dim('(' + relpath(p) + ')')}")
    return 0


def _result_header(cat: str, path: str, count: int) -> str:
    """Rule with a coloured section badge, the path and the match count."""
    plural = "match" if count == 1 else "matches"
    plain = f" [{cat}] {path}  ({count} {plural}) "
    styled = (
        f" {_section_badge(cat)} {bold(path)}  {dim(f'({count} {plural})')} "
    )
    return dim("--") + styled + dim("-" * max(2, 78 - len(plain) - 2))


def _result_score(cat: str, p: Path, hits: list, terms: Terms) -> int:
    """Best matches first: file name, then exact phrase, then density."""
    score = min(len(hits), 25)
    if any(term.lower() in p.stem.lower() for term in terms.terms):
        score += 100
    if any(terms.is_phrase(line) for _, line, *_ in hits):
        score += 40
    return score


def _context_option(argv: list[str]) -> tuple[list[str], int, int]:
    """Strip -A/-B/-C from argv and return the remaining words and context."""
    cleaned: list[str] = []
    before = after = 0
    index = 0
    while index < len(argv):
        arg = argv[index]
        value = None
        if arg in {
            "-A",
            "--after-context",
            "-B",
            "--before-context",
            "-C",
            "--context",
        }:
            if index + 1 >= len(argv) or not argv[index + 1].isdigit():
                raise ValueError(f"{arg} expects a line count")
            value = int(argv[index + 1])
            index += 2
        elif arg.startswith("--context=") and arg.split("=", 1)[1].isdigit():
            value = int(arg.split("=", 1)[1])
            index += 1
        elif (
            len(arg) == 3
            and arg[:2] in {"-A", "-B", "-C"}
            and arg[2].isdigit()
        ):
            value = int(arg[2])
            index += 1
        else:
            cleaned.append(arg)
            index += 1
            continue
        if arg.startswith(("-A", "--after")):
            after = value
        elif arg.startswith(("-B", "--before")):
            before = value
        else:
            before = after = value
    return cleaned, before, after


def _print_hits_with_context(
    p: Path, hits: list, terms: Terms, code_only: bool, before: int, after: int
) -> None:
    """Print each hit with its surrounding lines, without repeating a line."""
    lines = read_text(p).splitlines()
    preview = hits[:SEARCH_PREVIEW_LIMIT]
    hit_by_line = {hit[0]: hit for hit in preview}
    window: dict[int, bool] = {}
    for number, *_ in preview:
        start = max(1, number - before)
        end = min(len(lines), number + after)
        for context_line in range(start, end + 1):
            window.setdefault(context_line, context_line in hit_by_line)
    for number in sorted(window):
        if window[number]:
            _, line, in_code, platform = hit_by_line[number]
            print(
                _format_hit_line(
                    number,
                    line,
                    terms.pattern,
                    command_hint=code_only,
                    platform=platform,
                )
            )
        else:
            print(
                dim(
                    f"  {str(number).rjust(5)}  "
                    f"{_shorten(lines[number - 1].rstrip())}"
                )
            )


def cmd_search(argv: list[str], code_only: bool = False) -> int:
    """Search every section, with optional context."""
    argv = list(argv)
    json_out = "--json" in argv
    if json_out:
        argv = [a for a in argv if a != "--json"]
    try:
        argv, before, after = _context_option(argv)
    except ValueError as error:
        print(red(f"error: {error}"))
        return 2
    if not argv:
        print(
            red(
                "usage: brain search [category|commands] [--json] "
                "[-C N] <query>"
            )
        )
        return 2

    target_cats: set[str] = set()

    while argv and len(argv) > 1:
        first = argv[0].lower()
        if first in COMMAND_SEARCH_ALIASES:
            code_only = True
            argv = argv[1:]
        elif first in SEARCH_CATEGORY_ALIASES:
            target_cats.add(SEARCH_CATEGORY_ALIASES[first])
            argv = argv[1:]
        else:
            break

    query = " ".join(argv).strip()
    if not query:
        print(
            red(
                "usage: brain search [category|commands] [--json] "
                "[-C N] <query>"
            )
        )
        return 2

    terms = Terms(query)
    results: list[tuple[str, Path, list]] = []
    total = 0
    for cat, p in iter_all():
        if target_cats and cat not in target_cats:
            continue
        hits = _grep_file(p, terms, code_only=code_only)
        if hits:
            results.append((cat, p, hits))
            total += len(hits)

    ranked = sorted(
        results,
        key=lambda r: (
            -_result_score(r[0], r[1], r[2], terms),
            CATEGORY_ORDER.get(r[0], 99),
            relpath(r[1]),
        ),
    )

    if json_out:

        def match_record(path: Path, number, line, in_code, platform):
            record = {
                "line": number,
                "text": line,
                "code": in_code,
                "platform": platform,
            }
            if before or after:
                lines = read_text(path).splitlines()
                record["before"] = [
                    lines[i - 1]
                    for i in range(max(1, number - before), number)
                ]
                record["after"] = [
                    lines[i - 1]
                    for i in range(
                        number + 1, min(len(lines), number + after) + 1
                    )
                ]
            return record

        payload = {
            "query": query,
            "terms": terms.terms,
            "scope": sorted(target_cats) or "all",
            "code_only": code_only,
            "context": {"before": before, "after": after},
            "total": total,
            "files": [
                {
                    "section": cat,
                    "path": relpath(p).replace("\\", "/"),
                    "matches": [match_record(p, *hit) for hit in hits],
                }
                for cat, p, hits in ranked
            ],
        }
        print(json.dumps(payload, indent=2, ensure_ascii=False))
        return 0 if total else 1

    if not results:
        scope = (
            "sections " + ", ".join(sorted(target_cats))
            if target_cats
            else "any section"
        )
        kind = "command lines" if code_only else "text"
        print(dim(f"(no {kind} matches for '{query}' in {scope})"))
        if len(terms.terms) > 1:
            print(
                dim(
                    f"  every term must appear on one line - try: "
                    f"brain search {terms.terms[0]}"
                )
            )
        hints = name_suggestions(query, (p.stem for _, p in iter_all()))
        if hints:
            print(
                dim(
                    "  quizá: "
                    + " · ".join(f"brain search {hint}" for hint in hints)
                )
            )
        print(
            dim(
                "  sections: brain list all  ·  phases: brain topics  ·  "
                "examples: brain guide"
            )
        )
        return 1

    for cat, p, hits in ranked:
        print()
        print(_result_header(cat, relpath(p), len(hits)))
        if before or after:
            _print_hits_with_context(p, hits, terms, code_only, before, after)
        else:
            for i, line, in_code, platform in hits[:SEARCH_PREVIEW_LIMIT]:
                print(
                    _format_hit_line(
                        i,
                        line,
                        terms.pattern,
                        command_hint=code_only,
                        platform=platform,
                    )
                )
        if len(hits) > SEARCH_PREVIEW_LIMIT:
            print(
                dim(
                    f"  ... (+{len(hits) - SEARCH_PREVIEW_LIMIT} more - "
                    f"run: brain open {relpath(p)})"
                )
            )
        if cat in (
            "tools",
            "exploits",
            "privesc",
            "playbooks",
            "techniques",
            "payloads",
            "scripts",
        ):
            refs = backrefs(p)
            if refs:
                print(dim("  referenced by:"))
                for rp, rl, rline in refs[:5]:
                    print(
                        f"    {blue(relpath(rp))}:{rl}  "
                        f"{dim(_shorten(rline, 100))}"
                    )
                if len(refs) > 5:
                    print(
                        dim(
                            f"    ... (+{len(refs) - 5} more - "
                            f"run: brain backrefs {p.stem})"
                        )
                    )
    print(dim(f"\n{total} match(es) across {len(ranked)} file(s)"))
    return 0


def _lookup(files: list[Path], wanted: str) -> tuple[list[Path], list[Path]]:
    """Return exact and token or long-prefix partial matches."""
    exact, partials = [], []
    for p in files:
        stem = name_key(p.stem)
        if stem == wanted or name_key(p.name) == wanted:
            exact.append(p)
            continue
        tokens = re.split(r"[^a-z0-9]+", p.stem.casefold())
        # Short prefixes collide with unrelated words
        # (sqli/sqlite3, ad/cadaver).
        prefix = len(wanted) >= 5 and stem.startswith(wanted)
        if wanted and (wanted in tokens or prefix):
            partials.append(p)
    return exact, partials


def _note_title(path: Path) -> str:
    """Return the first H1 title, or the file stem."""
    for line in read_text(path).splitlines():
        if line.startswith("# "):
            return line[2:].strip()
    return path.stem


def _match_record(cat: str, path: Path) -> dict:
    """Describe one lookup candidate for JSON output."""
    return {
        "section": cat,
        "path": relpath(path).replace("\\", "/"),
        "title": _note_title(path),
    }


def _lookup_candidates(cat: str, name: str) -> list[Path]:
    """Return every exact or alias match, else all partial matches."""
    wanted = name_key(name)
    files = list(iter_category(cat))
    exact, partials = _lookup(files, wanted)
    if exact:
        return exact
    alias = canonical_alias(name)
    if name_key(alias) != wanted:
        alias_exact, alias_partials = _lookup(files, name_key(alias))
        if alias_exact:
            return alias_exact
        if alias_partials:
            return alias_partials
    return partials


def _print_candidates(cat: str, name: str, matches: list[Path]) -> None:
    """List every note that matches a lookup name."""
    print(yellow(f"Ambiguous '{name}'. Candidates:"))
    for path in matches:
        print(f"  [{cat}] {relpath(path)}  {_note_title(path)}")
    print(dim("  use: brain open <path>"))


def _lookup_payload(
    cat: str, name: str, matches: list[Path], suggestions=()
) -> dict:
    """Build a stable JSON lookup result."""
    payload = {
        "query": name,
        "section": cat,
        "ambiguous": len(matches) > 1,
        "matches": [_match_record(cat, path) for path in matches],
    }
    if suggestions:
        payload["suggestions"] = list(suggestions)
    return payload


def _direct_lookup(
    cat: str, name: str, json_out: bool, query: str | None = None
) -> int | None:
    """Show one note, or list every ambiguous match.

    Return None when a plain lookup has no match so the caller can fall back
    to a scoped text search, matching the previous CLI behaviour.
    """
    matches = _lookup_candidates(cat, name)
    if not matches:
        hints = name_suggestions(
            name, (path.stem for path in iter_category(cat))
        )
        if json_out:
            print(
                json.dumps(
                    _lookup_payload(cat, name, [], hints),
                    indent=2,
                    ensure_ascii=False,
                )
            )
            return 1
        return None
    if json_out:
        payload = _lookup_payload(cat, name, matches)
        if query is not None:
            payload["search"] = query
        print(json.dumps(payload, indent=2, ensure_ascii=False))
        return 0
    if len(matches) > 1:
        _print_candidates(cat, name, matches)
        return 1
    if query is not None:
        return _cmd_file_search(matches[0], query)
    return cmd_show(cat, [name])


def _resolve_file(
    cat: str, name: str, quiet: bool = False
) -> Path | None:
    """Resolve exactly one note; list every ambiguous match."""
    matches = _lookup_candidates(cat, name)
    if len(matches) == 1:
        return matches[0]
    if matches:
        if not quiet:
            _print_candidates(cat, name, matches)
        return None
    if not quiet:
        print(red(f"No {cat[:-1]} matching '{name}'."))
        hints = name_suggestions(name, (p.stem for p in iter_category(cat)))
        if hints:
            print(dim("  quizá: " + " · ".join(hints)))
    return None


def _cmd_file_search(p: Path, query: str) -> int:
    """Grep a single file for query with colored highlights."""
    query = query.strip()
    if not query:
        print(red("usage: brain <category> <name> search <query>"))
        return 2
    terms = Terms(query)
    pat = terms.pattern
    hits = _grep_file(p, terms, code_only=False)
    if not hits:
        print(dim(f"(no matches for '{query}' in {relpath(p)})"))
        print(dim(f"Try broader: brain search {query}"))
        return 1
    print(
        _separator(
            f"{relpath(p)}  ({len(hits)} "
            f"match{'es' if len(hits) != 1 else ''} for {query})"
        )
    )
    for lineno, line, in_code, platform in hits:
        print(_format_hit_line(lineno, line, pat, platform=platform))
    return 0


def cmd_category_search(cat: str, argv: list[str]) -> int:
    if not argv:
        return cmd_list([cat])
    return cmd_search([cat, *argv])


def cmd_show(cat: str, argv: list[str]) -> int:
    """Show one note or search inside it."""
    if not argv:
        return cmd_list([cat])
    # Inline search: `brain tool metasploit search route`
    # Works for every category: tools, exploits, techniques,
    # writeups, privesc, and so on.
    if len(argv) >= 3 and argv[1].lower() == "search":
        p = _resolve_file(cat, argv[0])
        if not p:
            return 1
        query = " ".join(argv[2:])
        return _cmd_file_search(p, query)
    p = _resolve_file(cat, argv[0])
    if not p:
        return 1
    print_note(p)
    # Plus back-references at the bottom for reusable notes
    if cat in ("tools", "exploits", "payloads"):
        refs = backrefs(p)
        if refs:
            print(bold(f"\n== Referenced by =="))
            for rp, rl, _ in refs:
                print(f"  {blue(relpath(rp))}:{rl}")
    return 0


def cmd_used_on(argv: list[str]) -> int:
    """List notes tagged for one machine."""
    if not argv:
        print(red("usage: brain used-on <Machine>"))
        return 2
    machine = " ".join(argv)
    pat = re.compile(r"Used on:.*" + re.escape(machine), re.IGNORECASE)
    hits = 0
    for cat, p in iter_all():
        text = read_text(p)
        if pat.search(text):
            hits += 1
            print(f"  {cyan(relpath(p))}")
    if not hits:
        print(dim(f"(no notes tagged '{machine}')"))
        return 1
    return 0


def cmd_orphans(argv: list[str]) -> int:
    """List reference notes that no Markdown file links to."""
    from .links import NOTE_SECTIONS, orphan_counts, orphan_notes

    argv = list(argv)
    json_out = "--json" in argv
    argv = [a for a in argv if a != "--json"]
    section = None
    if argv:
        if argv[0] == "--section" and len(argv) > 1:
            section = argv[1]
        elif argv[0].startswith("--section="):
            section = argv[0].split("=", 1)[1]
        else:
            print(
                red(
                    "usage: brain orphans [--json] "
                    "[--section tools|techniques|...]"
                )
            )
            return 2
    if section and section not in NOTE_SECTIONS:
        print(red(f"Unknown section: {section}"))
        return 2

    items = orphan_notes(ROOT, section)
    counts = orphan_counts(items)
    if json_out:
        print(
            json.dumps(
                {"counts": counts, "orphans": items},
                indent=2,
                ensure_ascii=False,
            )
        )
        return 0
    if not items:
        print(dim("(every note has an inbound link)"))
        return 0
    for name in NOTE_SECTIONS:
        group = [item for item in items if item["section"] == name]
        if not group:
            continue
        print("\n" + _section_badge(name) + dim(f"  {len(group)} orphan(s)"))
        for item in group:
            print(f"  {cyan(item['path'])}  {dim(item['title'])}")
    print(
        dim(
            f"\n{len(items)} note(s) with no inbound link. "
            "Add them to a writeup or a Related section."
        )
    )
    return 0


def cmd_backrefs(argv: list[str]) -> int:
    """List writeups that link to a note."""
    if not argv:
        print(red("usage: brain backrefs <note-name-or-path>"))
        return 2
    target = argv[0]
    # Try to resolve by stem across reusable notes
    p: Path | None = None
    for cat in (
        "tools",
        "exploits",
        "privesc",
        "playbooks",
        "techniques",
        "payloads",
        "scripts",
    ):
        p = _resolve_file(cat, target, quiet=True)
        if p:
            break
    if not p:
        cand = Path(target)
        if not cand.is_absolute():
            cand = ROOT / cand
        cand = cand.resolve()
        if cand.exists() and cand.is_file() and _is_within_root(cand):
            p = cand
    if not p:
        print(red(f"Cannot resolve '{target}'."))
        return 1
    refs = backrefs(p)
    print(bold(f"Back-references to {relpath(p)}"))
    if not refs:
        print(dim("  (none)"))
        return 0
    for rp, rl, line in refs:
        short = (line[:100] + "...") if len(line) > 100 else line
        print(f"  {blue(relpath(rp))}:{rl}  {dim(short)}")
    return 0


def cmd_machine(argv: list[str]) -> int:
    """Show the notes, writeup and scripts recorded for one machine."""
    from .machines import machine_listing, machine_report

    argv = list(argv)
    json_out = "--json" in argv
    argv = [a for a in argv if a != "--json"]
    listing = "--list" in argv
    argv = [a for a in argv if a != "--list"]

    if listing:
        rows = machine_listing(ROOT)
        if json_out:
            print(json.dumps(rows, indent=2, ensure_ascii=False))
        else:
            for row in rows:
                counts = dim(
                    f"{row['notes']} notes, {row['writeups']} writeup(s)"
                )
                print(f"  {cyan(row['machine'])}  {counts}")
            print(dim(f"\n{len(rows)} machine(s). Run: brain machine <name>"))
        return 0

    if not argv:
        print(
            red("usage: brain machine <name> [--json] | brain machine --list")
        )
        return 2
    name = " ".join(argv)
    report = machine_report(ROOT, name)
    if json_out:
        print(json.dumps(report, indent=2, ensure_ascii=False))
        return 0 if report["found"] else 1
    if not report["found"]:
        print(red(f"No machine tagged '{name}'."))
        if report["suggestions"]:
            print(dim("  quizá: " + " · ".join(report["suggestions"])))
        return 1

    print(
        bold(f"Machine: {report['machine']}")
        + dim(f"  ({len(report['entries'])} note(s))")
    )
    if report["writeups"]:
        print("  writeup: " + blue(", ".join(report["writeups"])))
    current = None
    for entry in report["entries"]:
        if entry["section"] != current:
            current = entry["section"]
            print("\n" + _section_badge(current))
        heading = f"  {entry['heading']}" if entry["heading"] else ""
        print(f"  {cyan(entry['path'])}:{entry['line']}{dim(heading)}")
    return 0


def cmd_coverage(argv: list[str]) -> int:
    """Show which offensive families have a defensive counterpart."""
    from .coverage import coverage_report

    argv = list(argv)
    json_out = "--json" in argv
    argv = [a for a in argv if a != "--json"]
    missing_only = "--missing" in argv
    argv = [a for a in argv if a != "--missing"]
    if argv:
        print(red("usage: brain coverage [--json] [--missing]"))
        return 2

    rows = coverage_report(ROOT)
    if missing_only:
        rows = [row for row in rows if row.status == "missing"]
    if json_out:
        print(
            json.dumps(
                [row.metadata() for row in rows], indent=2, ensure_ascii=False
            )
        )
        return 0

    print(f"  {'family':32} {'notes':>5}  {'control':28} status")
    print(dim("  " + "-" * 78))
    colours = {"covered": green, "inferred": yellow, "missing": red}
    for row in rows:
        control = row.control or "-"
        print(
            f"  {row.family:32} {row.notes:>5}  {control:28} "
            f"{colours[row.status](row.status)}"
        )
    counts = {
        status: sum(1 for row in rows if row.status == status)
        for status in ("covered", "inferred", "missing")
    }
    print(
        dim(
            f"\n{counts['covered']} covered · "
            f"{counts['inferred']} inferred · "
            f"{counts['missing']} missing"
        )
    )
    return 0


def cmd_identifier(argv: list[str], kind: str) -> int:
    """Look up CVE or CWE identifiers across every section."""
    from .identifiers import collect

    argv = list(argv)
    json_out = "--json" in argv
    argv = [a for a in argv if a != "--json"]
    if not argv:
        print(red(f"usage: brain {kind} <{kind.upper()}-...>"))
        return 2
    identifier = argv[0].upper()
    if kind == "cve" and not re.fullmatch(r"CVE-\d{4}-\d{4,}", identifier):
        print(red("expected CVE-YYYY-NNNN"))
        return 2
    if kind == "cwe":
        if identifier.isdigit():
            identifier = f"CWE-{identifier}"
        if not re.fullmatch(r"CWE-\d+", identifier):
            print(red("expected CWE-NNN"))
            return 2

    matches = collect(ROOT, identifier)
    if json_out:
        print(json.dumps(matches, indent=2, ensure_ascii=False))
        return 0 if matches else 1
    if not matches:
        print(red(f"No references to {identifier}."))
        return 1
    print(bold(f"{identifier}") + dim(f"  {len(matches)} reference(s)"))
    for match in matches:
        badge = _section_badge(match["section"])
        path = cyan(match["path"])
        text = dim(_shorten(match["text"], 110))
        print(f"  {badge} {path}:{match['line']}  {text}")
    return 0


def cmd_code(argv: list[str]) -> int:
    """Search the extracted scripts of one language."""
    languages = {
        "python": (".py",),
        "py": (".py",),
        "bash": (".sh",),
        "sh": (".sh",),
        "shell": (".sh",),
        "javascript": (".js",),
        "js": (".js",),
        "node": (".js",),
        "php": (".php",),
        "powershell": (".ps1",),
        "ps1": (".ps1",),
        "c": (".c",),
        "sql": (".sql",),
        "asp": (".asp",),
    }
    if len(argv) < 2:
        print(red("usage: brain code <language> <terms>"))
        return 2
    language = argv[0].lower()
    extensions = languages.get(language)
    if not extensions:
        print(red(f"Unknown language: {language}"))
        return 2
    query = " ".join(argv[1:]).strip()
    terms = Terms(query)
    results = []
    total = 0
    for path in iter_category("scripts"):
        if path.suffix not in extensions:
            continue
        hits = _grep_file(path, terms)
        if hits:
            results.append((path, hits))
            total += len(hits)
    if not results:
        print(dim(f"(no {language} script matches for '{query}')"))
        return 1
    for path, hits in results:
        print()
        print(_result_header("scripts", relpath(path), len(hits)))
        for number, line, in_code, platform in hits[:SEARCH_PREVIEW_LIMIT]:
            print(
                _format_hit_line(
                    number,
                    line,
                    terms.pattern,
                    command_hint=True,
                    platform=platform,
                )
            )
        if len(hits) > SEARCH_PREVIEW_LIMIT:
            print(
                dim(
                    f"  ... (+{len(hits) - SEARCH_PREVIEW_LIMIT} more - "
                    f"run: brain open {relpath(path)})"
                )
            )
    print(dim(f"\n{total} match(es) in {len(results)} {language} file(s)"))
    return 0


def cmd_path(argv: list[str]) -> int:
    """Show the curated study routes."""
    from .paths import ROUTES, names, route_report

    argv = list(argv)
    json_out = "--json" in argv
    argv = [a for a in argv if a != "--json"]
    if not argv:
        if json_out:
            print(
                json.dumps(
                    [route.metadata() for route in ROUTES.values()],
                    indent=2,
                    ensure_ascii=False,
                )
            )
            return 0
        for name, route in ROUTES.items():
            print(
                f"  {cyan(name):10}  {route.title}  "
                f"{dim(f'({len(route.steps)} steps)')}"
            )
            print(f"              {dim(route.summary)}")
        print(dim("\nRun: brain path <name> [--json]"))
        return 0
    if len(argv) > 1:
        print(red("usage: brain path [name] [--json]"))
        return 2

    report = route_report(ROOT, argv[0])
    if json_out:
        print(json.dumps(report, indent=2, ensure_ascii=False))
        return 0 if report["found"] else 1
    if not report["found"]:
        print(red(f"Unknown path '{argv[0]}'."))
        if report["suggestions"]:
            print(dim("  quizá: " + " · ".join(report["suggestions"])))
        print(dim("  available: " + ", ".join(names())))
        return 1

    print(bold(report["title"]))
    print(dim(report["summary"]))
    for number, step in enumerate(report["steps"], 1):
        print(f"\n  {number}. {bold(step['title'])}")
        print(f"     {cyan(step['path'])}")
        print(f"     {step['why']}")
    return 0


def cmd_open(argv: list[str]) -> int:
    """Open one repository file in the editor."""
    if not argv:
        print(red("usage: brain open <path>"))
        return 2
    p = Path(argv[0])
    if not p.is_absolute():
        p = ROOT / p
    p = p.resolve()
    if not _is_within_root(p):
        print(red("refusing to open a path outside this repository"))
        return 1
    if not p.exists():
        print(red(f"not found: {p}"))
        return 1
    if not p.is_file():
        print(red(f"not a file: {p}"))
        return 1
    editor = os.environ.get("EDITOR") or os.environ.get("VISUAL")
    if editor:
        return subprocess.call([editor, str(p)])
    print_note(p)
    return 0


# ---- Dispatch ----

FIXED_COMMANDS = {
    "stats": cmd_stats,
    "topics": cmd_topics,
    "temas": cmd_topics,
    "guide": cmd_guide,
    "guia": cmd_guide,
    "ayuda": cmd_guide,
    "find": lambda a: cmd_search(a, code_only=False),
    "buscar": lambda a: cmd_search(a, code_only=False),
    "search": lambda a: cmd_search(a, code_only=False),
    "machine": cmd_machine,
    "path": cmd_path,
    "coverage": cmd_coverage,
    "cve": lambda a: cmd_identifier(a, "cve"),
    "cwe": lambda a: cmd_identifier(a, "cwe"),
    "code": cmd_code,
    "cmd": lambda a: cmd_search(a, code_only=True),
    "list": cmd_list,
    "used-on": cmd_used_on,
    "orphans": cmd_orphans,
    "backrefs": cmd_backrefs,
    "open": cmd_open,
    "help": lambda a: (print(__doc__) or 0),
}


def main(argv: list[str]) -> int:
    """Dispatch legacy commands and topics."""
    if not argv:
        print(__doc__)
        return 0
    cmd, rest = argv[0], argv[1:]

    if rest and rest[0] in {"--help", "-h"}:
        print(__doc__)
        return 0

    key = TOPIC_ALIASES.get(cmd, cmd)

    # Category commands (tool, exploit, technique, writeup ...) take
    # priority when followed by a known or partial file name, including
    # an inline `search` sub-command.
    if cmd in CATEGORY_COMMANDS:
        cat = CATEGORY_COMMANDS[cmd]
        json_out = "--json" in rest
        if json_out:
            rest = [arg for arg in rest if arg != "--json"]
        if not rest:
            return cmd_list([cat])
        # `brain tool blood hound search auth` -> search inside that note.
        # Find the separator after the name so note names with spaces work.
        search_at = next(
            (
                index
                for index, arg in enumerate(rest)
                if index and arg.lower() == "search"
            ),
            None,
        )
        if search_at is not None:
            name = " ".join(rest[:search_at])
            query = " ".join(rest[search_at + 1:])
            if not query:
                print(
                    red("usage: brain <category> <name> search <query>")
                )
                return 2
            result = _direct_lookup(cat, name, json_out, query=query)
            if result is None:
                _resolve_file(cat, name)
                return 1
            return result
        # `brain tool blood hound`  ->  join a multi-word note name
        name = " ".join(rest)
        result = _direct_lookup(cat, name, json_out)
        if result is not None:
            return result
        return cmd_search([cat, *rest])

    # Topic dispatch: `brain web curl`, `brain privesc sudo`, ...
    if key in TOPICS:
        return cmd_topic(key, rest)

    # Fixed top-level commands: search, find, cmd, list, used-on, ...
    if cmd in FIXED_COMMANDS:
        return FIXED_COMMANDS[cmd](rest) or 0

    print(red(f"Unknown command or topic: {cmd}\n"))
    print(
        dim(
            "Try `brain guide` for beginner examples, `brain topics` "
            "for scopes, or `brain find <keyword>` for broad search.\n"
        )
    )
    print(__doc__)
    return 2
