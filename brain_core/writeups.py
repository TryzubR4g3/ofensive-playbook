"""Scaffold writeup reports and lint their structure."""

from __future__ import annotations

import os
import re
from pathlib import Path

from . import section_path
from .audit import END, REPORT_STATUS, SECTIONS, START
from .markdown import relative_links

USED_ON = re.compile(r"^\s*Used on:\s*(.+?)\s*$")
USED_ON_VALID = re.compile(r"^(\*\*[^*]+\*\*)(,\s*\*\*[^*]+\*\*)*$")
FENCE = re.compile(r"^ {0,3}(`{3,}|~{3,})(.*)$")


TEMPLATES = ("auto", "lab", "web")
WEB_PLATFORMS = ("portswigger", "web security academy")


def _report_block(
    platform: str, difficulty: str, status: str, reference: str, label: str
) -> str:
    """Build the required report block."""
    return f"""<!-- brain:report -->
- **Platform** {platform}
- **Difficulty** {difficulty}
- **Source status** {status}

## Report overview

Describe the case context and the controls under review.

## Defensive takeaways

- Identify a control or evidence to verify.

## Defensive references

- [{label}]({reference})

<!-- /brain:report -->"""


def _lab_template(
    title: str, platform: str, difficulty: str, report: str
) -> str:
    """Build the Ra-style network lab skeleton."""
    return f"""# {title}

{report}

---

**IP:** `<target-ip>`
**Domain:** `<domain>`
**OS:** `<operating system>`
**Platform:** {platform} - {difficulty}
**Tech Stack:** `<services>`

---

## Attack Chain Overview

```text
Initial access -> enumeration -> exploitation -> privilege escalation
-> objective
```

---

## Table of Contents

1. [Reconnaissance](#1-reconnaissance)
2. [Enumeration](#2-enumeration)
3. [Initial Access](#3-initial-access)
4. [Privilege Escalation](#4-privilege-escalation)
5. [Objective](#5-objective)
6. [Key Takeaways](#6-key-takeaways)
7. [Related Notes](#7-related-notes)

---

## 1. Reconnaissance

Record the initial scan and the services that shape the next step.

```bash
nmap -sVC -p- $TARGET
```

**Output**
```text
<captured output>
```

## 2. Enumeration

Record the service checks and the evidence that points to an entry point.

```bash
<enumeration command>
```

**Output**
```text
<captured output>
```

## 3. Initial Access

Record the exploit or credential path, the request, and the observed result.

## 4. Privilege Escalation

Record the local checks, the escalation path and the new privilege proof.

## 5. Objective

Record the flag or objective value and the command that produced it.

## 6. Key Takeaways

- Identify the control that failed and the evidence that supports it.
- State the lesson that applies beyond this lab.

## 7. Related Notes

- Link the offensive technique note for the primary vulnerability.
"""


def _web_template(title: str, report: str) -> str:
    """Build the PortSwigger web lab skeleton."""
    return f"""# {title}

{report}

---

> **Lab objective:** Record the goal from the lab description.

## Table of Contents

1. [Application mapping](#application-mapping)
2. [Request and response observations](#request-and-response-observations)
3. [Exploitation](#exploitation)
4. [Lab completion](#lab-completion)
5. [Key Takeaways](#key-takeaways)
6. [Related Notes](#related-notes)

---

## Application mapping

Map the pages, requests and responses that define the attack surface.
Use browser developer tools or Burp Suite. Most Web Security Academy labs
need no port scan or content-discovery sweep.

## Request and response observations

Record the requests, responses and payloads that expose the behavior.
Keep captures verbatim.

## Exploitation

Record the exploit request and the observed result.

## Lab completion

State the completed objective directly.

## Key Takeaways

- Identify the control that failed and the evidence that supports it.
- State the lesson that applies beyond this lab.

## Related Notes

- Link the offensive technique note for the primary vulnerability.
"""


def create_writeup(
    root: Path,
    target: str,
    platform: str | None = None,
    difficulty: str = "Medium",
    status: str = "Documented",
    title: str | None = None,
    template: str = "auto",
) -> Path:
    """Create a Ra-style lab skeleton or a web-lab skeleton."""
    target = target.replace("\\", "/").strip("/")
    if target.endswith(".md"):
        target = target[:-3]
    if not target or ".." in target.split("/"):
        raise ValueError("writeup path must stay inside offensive/writeups/")
    if status not in {"Documented", "Limited detail"}:
        raise ValueError("status must be Documented or Limited detail")
    if template not in TEMPLATES:
        raise ValueError("template must be auto, lab or web")
    destination = section_path(root, "writeups") / f"{target}.md"
    if destination.exists():
        raise FileExistsError(
            f"{destination.relative_to(root).as_posix()} already exists"
        )
    platform = platform or target.split("/")[0]
    title = title or target.rsplit("/", 1)[-1].replace("-", " ").replace(
        "_", " "
    )
    kind = template
    if kind == "auto":
        web = any(name in platform.casefold() for name in WEB_PLATFORMS)
        web = web or target.casefold().startswith("portswigger/")
        kind = "web" if web else "lab"
    note = "web-access-control.md" if kind == "web" else "input-boundaries.md"
    reference = os.path.relpath(
        section_path(root, "defense") / "techniques" / note,
        destination.parent,
    ).replace("\\", "/")
    label = (
        "Web authorization and account recovery"
        if kind == "web"
        else "Input and interpreter boundaries"
    )
    report = _report_block(platform, difficulty, status, reference, label)
    content = (
        _web_template(title, report)
        if kind == "web"
        else _lab_template(title, platform, difficulty, report)
    )
    destination.parent.mkdir(parents=True, exist_ok=True)
    destination.write_text(content, encoding="utf-8")
    return destination


def lint_text(root: Path, path: Path, text: str) -> list[dict]:
    """Return errors and warnings for one writeup."""
    issues: list[dict] = []

    def add(severity: str, line: int, message: str) -> None:
        issues.append({"severity": severity, "line": line, "message": message})

    _, start, rest = text.partition(START)
    report, end, original = rest.partition(END)
    if not start:
        add("error", 1, "missing brain:report block")
    elif not end:
        add("error", 1, "report block has no closing marker")
    else:
        if not REPORT_STATUS.search(report):
            add(
                "error",
                1,
                "report block needs Source status Documented or "
                "Limited detail",
            )
        if not re.search(r"^- \*\*Platform\*\* \S", report, re.MULTILINE):
            add("error", 1, "report block needs a Platform line")
        for section in SECTIONS:
            if f"\n{section}\n" not in report:
                add("error", 1, f"report block is missing {section}")
        links = list(relative_links(report))
        if not links:
            add(
                "error",
                1,
                "report block needs at least one defensive reference",
            )
        for number, link in links:
            target = (path.parent / link).resolve()
            try:
                target.relative_to(section_path(root, "defense").resolve())
            except ValueError:
                add(
                    "error",
                    number,
                    f"reference is outside defensive/: {link}",
                )
                continue
            if not target.is_file():
                add("error", number, f"missing defensive reference: {link}")
        if not original.strip():
            add(
                "warning",
                1,
                "original writeup is empty after the report block",
            )

    for number, link in relative_links(text):
        if (path.parent / link).resolve().exists():
            continue
        add("error", number, f"missing relative link: {link}")

    fence = ""
    for number, line in enumerate(text.splitlines(), 1):
        match = FENCE.match(line)
        if fence:
            # A fence closes only on the same marker and at least the
            # opening length.
            if (
                match
                and match[1][0] == fence[0]
                and len(match[1]) >= len(fence)
                and not match[2].strip()
            ):
                fence = ""
            continue
        if match:
            fence = match[1]
            if not match[2].strip():
                add("warning", number, "fenced block has no language label")
            continue
        match = USED_ON.match(line)
        if match and not USED_ON_VALID.fullmatch(match[1].strip()):
            add(
                "warning",
                number,
                "Used on: must contain bold machine names only",
            )

    return issues


def lint_file(root: Path, path: Path) -> list[dict]:
    """Lint one writeup file."""
    return lint_text(
        root, path, path.read_text(encoding="utf-8-sig", errors="replace")
    )


def lint_all(root: Path) -> list[dict]:
    """Lint every writeup and add its path."""
    results = []
    for path in sorted(section_path(root, "writeups").rglob("*.md")):
        if not path.is_file():
            continue
        for issue in lint_file(root, path):
            results.append(
                {"path": path.relative_to(root).as_posix(), **issue}
            )
    return results
