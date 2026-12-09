"""Core modules behind the brain command."""

from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent

# Every directory the CLI reads, lists or exports, in display order.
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
