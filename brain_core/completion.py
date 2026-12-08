"""Shell completion scripts for bash, zsh and PowerShell."""

from __future__ import annotations

from pathlib import Path

from .legacy_topics import TOPICS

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

COMMANDS = (
    "search",
    "find",
    "cmd",
    "code",
    "list",
    "stats",
    "topics",
    "guide",
    "machine",
    "coverage",
    "cve",
    "cwe",
    "code",
    "path",
    "export",
    "new",
    "lint",
    "used-on",
    "backrefs",
    "orphans",
    "coverage",
    "cve",
    "cwe",
    "path",
    "tool",
    "exploit",
    "technique",
    "payload",
    "privesc",
    "playbook",
    "script",
    "writeup",
    "open",
    "check",
    "lint",
    "export",
    "completion",
    "new",
    "scripts",
    "defense",
    "help",
)

SHELLS = ("bash", "zsh", "powershell")


def _stems(root: Path) -> list[str]:
    names: set[str] = set()
    for section in SECTIONS:
        directory = root / section
        if not directory.is_dir():
            continue
        for path in directory.rglob("*"):
            if not path.is_file():
                continue
            if path.name.casefold() == "readme.md":
                continue
            if path.suffix in {".md", ".txt", ".py", ".sh", ".ps1", ".c", ".php", ".js", ".sql", ".asp"}:
                names.add(path.stem)
    return sorted(names)


def _words(root: Path) -> str:
    words = sorted(set(COMMANDS) | set(SECTIONS) | set(TOPICS) | set(_stems(root)))
    return " ".join(words)


def script(shell: str, root: Path) -> str:
    shell = shell.casefold()
    if shell not in SHELLS:
        raise ValueError(f"unsupported shell '{shell}' (choose {', '.join(SHELLS)})")
    words = _words(root)
    if shell == "bash":
        return f"""# Add to ~/.bashrc:  eval "$(brain completion bash)"
_brain_complete() {{
    local cur
    cur="${{COMP_WORDS[COMP_CWORD]}}"
    COMPREPLY=( $(compgen -W "{words}" -- "$cur") )
}}
complete -F _brain_complete brain
"""
    if shell == "zsh":
        return f"""# Add to ~/.zshrc:  eval "$(brain completion zsh)"
_brain() {{
    local -a words
    words=({words})
    compadd -- $words
}}
compdef _brain brain
"""
    return f"""# Add to $PROFILE:  brain completion powershell | Out-String | Invoke-Expression
Register-ArgumentCompleter -Native -CommandName brain -ScriptBlock {{
    param($wordToComplete, $commandAst, $cursorPosition)
    '{words}'.Split(' ') | Where-Object {{ $_ -like "$wordToComplete*" }} |
        ForEach-Object {{ [System.Management.Automation.CompletionResult]::new($_, $_, 'ParameterValue', $_) }}
}}
"""
