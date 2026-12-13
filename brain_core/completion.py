"""Shell completion scripts for bash, zsh and PowerShell."""

from __future__ import annotations

import re
from pathlib import Path

from . import SECTIONS
from .detections import ENGINES
from .legacy_topics import TOPICS
from .inventory import section_files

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
    "path",
    "export",
    "serve",
    "new",
    "lint",
    "used-on",
    "backrefs",
    "orphans",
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
    "completion",
    "scripts",
    "defense",
    "help",
)

SHELLS = ("bash", "zsh", "powershell")


def _stems(root: Path) -> list[str]:
    """Collect note stems for completion."""
    return sorted({
        path.stem
        for section in SECTIONS
        for path in section_files(root, section)
        if path.name.casefold() != "readme.md"
        and re.fullmatch(r"[\w.-]+", path.stem)
    })


def _words(root: Path) -> str:
    """Return one space-separated completion word list."""
    words = sorted(
        set(COMMANDS) | set(SECTIONS) | set(TOPICS) | set(_stems(root))
    )
    return " ".join(words)


def script(shell: str, root: Path) -> str:
    """Return a completion script for one shell."""
    shell = shell.casefold()
    if shell not in SHELLS:
        raise ValueError(
            f"unsupported shell '{shell}' (choose {', '.join(SHELLS)})"
        )
    words = _words(root)
    defense = "search show audit check advisory rules"
    policies = "--engine --id --json elk " + " ".join(ENGINES)
    filters = "--type --tag --limit --json"
    if shell == "bash":
        return f"""# Add to ~/.bashrc:  eval "$(brain completion bash)"
_brain_complete() {{
    local cur candidates
    cur="${{COMP_WORDS[COMP_CWORD]}}"
    candidates="{words}"
    if [[ ${{COMP_WORDS[1]}} == defense ]]; then
        if [[ $COMP_CWORD == 2 ]]; then candidates="{defense}"
        elif [[ ${{COMP_WORDS[2]}} == search ]]; then candidates="{filters}"
        elif [[ ${{COMP_WORDS[2]}} == rules ]]; then candidates="{policies}"
        fi
    fi
    COMPREPLY=( $(compgen -W "$candidates" -- "$cur") )
}}
complete -F _brain_complete brain
"""
    if shell == "zsh":
        return f"""# Add to ~/.zshrc:  eval "$(brain completion zsh)"
_brain() {{
    local -a candidates
    candidates=({words})
    if [[ $words[2] == defense && $CURRENT == 3 ]]; then
        candidates=({defense})
    elif [[ $words[2] == defense && $words[3] == search ]]; then
        candidates=({filters})
    elif [[ $words[2] == defense && $words[3] == rules ]]; then
        candidates=({policies})
    fi
    compadd -- $candidates
}}
compdef _brain brain
"""
    return rf"""# Add to $PROFILE:
#   brain completion powershell | Out-String | Invoke-Expression
Register-ArgumentCompleter -Native -CommandName brain -ScriptBlock {{
    param($wordToComplete, $commandAst, $cursorPosition)
    $candidates = '{words}'
    if ($commandAst.ToString() -match '^\s*brain\s+defense\s+search\s') {{
        $candidates = '{filters}'
    }} elseif ($commandAst.ToString() -match '^\s*brain\s+defense\s+rules ') {{
        $candidates = '{policies}'
    }} elseif ($commandAst.ToString() -match '^\s*brain\s+defense\s+\S*$') {{
        $candidates = '{defense}'
    }}
    $candidates.Split(' ') | Where-Object {{ $_ -like "$wordToComplete*" }} |
        ForEach-Object {{ [System.Management.Automation.CompletionResult]::new(
            $_, $_, 'ParameterValue', $_) }}
}}
"""
