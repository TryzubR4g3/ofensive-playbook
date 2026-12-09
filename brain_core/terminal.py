"""Terminal encoding and ANSI formatting for the CLI."""

import os
import sys

# Force UTF-8 stdout on Windows consoles. The default cp1252 code page fails
# when a note or command output contains a non-ASCII character.
if sys.platform == "win32":
    try:
        sys.stdout.reconfigure(
            encoding="utf-8", errors="replace"
        )  # type: ignore[attr-defined]
        sys.stderr.reconfigure(
            encoding="utf-8", errors="replace"
        )  # type: ignore[attr-defined]
    except Exception:
        pass

_COLOR_MODE = os.environ.get("BRAIN_COLOR", "auto").lower()
_USE_COLOR = (
    os.environ.get("NO_COLOR") is None
    and _COLOR_MODE != "never"
    and (_COLOR_MODE == "always" or sys.stdout.isatty())
)

if sys.platform == "win32" and _USE_COLOR:
    # Enable ANSI escape processing in the Windows console.
    os.system("")


def configure_color(argv: list[str]) -> list[str]:
    """Remove color flags from argv and update the global color mode."""
    global _USE_COLOR, _COLOR_MODE
    cleaned: list[str] = []
    for arg in argv:
        if arg == "--color":
            _COLOR_MODE = "always"
        elif arg == "--no-color":
            _COLOR_MODE = "never"
        elif arg.startswith("--color="):
            _COLOR_MODE = arg.split("=", 1)[1].lower()
        else:
            cleaned.append(arg)
            continue

        if _COLOR_MODE not in {"auto", "always", "never"}:
            print(
                "usage: brain [--color=auto|always|never] <command> [args]",
                file=sys.stderr,
            )
            sys.exit(2)

        _USE_COLOR = (
            os.environ.get("NO_COLOR") is None
            and _COLOR_MODE != "never"
            and (_COLOR_MODE == "always" or sys.stdout.isatty())
        )
    return cleaned


def _c(text: str, code: str) -> str:
    """Wrap text in one ANSI SGR code when color is enabled."""
    return f"\x1b[{code}m{text}\x1b[0m" if _USE_COLOR else text


def bold(text: str) -> str:
    """Return text in bold."""
    return _c(text, "1")


def dim(text: str) -> str:
    """Return text in a dim style."""
    return _c(text, "2")


def green(text: str) -> str:
    """Return text in green."""
    return _c(text, "32")


def yellow(text: str) -> str:
    """Return text in yellow."""
    return _c(text, "33")


def cyan(text: str) -> str:
    """Return text in cyan."""
    return _c(text, "36")


def red(text: str) -> str:
    """Return text in red."""
    return _c(text, "31")


def blue(text: str) -> str:
    """Return text in blue."""
    return _c(text, "34")


def magenta(text: str) -> str:
    """Return text in magenta."""
    return _c(text, "35")


def bright_blue(text: str) -> str:
    """Return text in bright blue."""
    return _c(text, "94")


def bright_green(text: str) -> str:
    """Return text in bright green."""
    return _c(text, "92")


def bright_magenta(text: str) -> str:
    """Return text in bright magenta."""
    return _c(text, "95")


def bright_cyan(text: str) -> str:
    """Return text in bright cyan."""
    return _c(text, "96")
