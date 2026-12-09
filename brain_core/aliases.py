"""Common abbreviations that resolve to note names and search hints."""

from __future__ import annotations

import re

# Keys are compared after `key()` (case, spaces, hyphens and underscores are
# ignored). Values are canonical note names or search phrases already used in
# the repository.
ALIASES = {
    "ad": "active-directory",
    "ads": "active-directory",
    "xss": "cross-site-scripting",
    "sqli": "sql-injection",
    "sql": "sql-injection",
    "rce": "remote-code-execution",
    "lfi": "local-file-inclusion",
    "rfi": "remote-file-inclusion",
    "ssrf": "server-side-request-forgery",
    "csrf": "cross-site-request-forgery",
    "idor": "insecure-direct-object-reference",
    "ssti": "server-side-template-injection",
    "xxe": "xml-external-entity",
    "privesc": "privilege-escalation",
    "pe": "privilege-escalation",
    "enum": "enumeration",
    "creds": "credentials",
    "pth": "pass-the-hash",
    "pivot": "pivoting",
    "revshell": "reverse-shell",
    "shell": "reverse-shell",
    "av": "antivirus",
    "edr": "endpoint-detection",
    "c2": "command-and-control",
}


def key(text: str) -> str:
    """Normalize a name so spaces, hyphens and case do not matter."""
    return re.sub(r"[^a-z0-9]", "", text.casefold())


def canonical(text: str) -> str:
    """Return the canonical name for an abbreviation, or the cleaned input."""
    cleaned = re.sub(r"[\s_]+", "-", text.strip().casefold())
    return ALIASES.get(key(text), cleaned)


def suggestions(text: str, names, limit: int = 3) -> list[str]:
    """Close names for a typo, ignoring case and separators."""
    import difflib

    wanted = key(text)
    lookup = {key(name): name for name in names}
    matches = difflib.get_close_matches(
        wanted, list(lookup), n=limit, cutoff=0.6
    )
    return [lookup[match] for match in matches]
