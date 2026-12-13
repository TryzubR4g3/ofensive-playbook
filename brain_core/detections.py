"""Index the repository's detection formats without loading sensor software.

Only the conventions used by these policies are supported. These readers
check the inventory, leaving engine-specific validation to the test suite.
"""

from __future__ import annotations

import json
import re
from dataclasses import dataclass
from pathlib import Path
from xml.etree import ElementTree

ENGINES = {
    "elastic": ("Elastic Security", ".ndjson"),
    "sigma": ("Sigma", ".yml"),
    "snort": ("Snort 3", ".rules"),
    "suricata": ("Suricata", ".rules"),
    "wazuh": ("Wazuh", ".xml"),
    "yara": ("YARA", ".yar"),
}


@dataclass(frozen=True)
class Detection:
    """One named detection and the policy file that contains it."""

    engine: str
    identifier: str
    title: str
    mode: str
    source: str
    code: str

    def metadata(self) -> dict:
        """Return the public fields for CLI output and the reader."""
        return {
            "engine": self.engine, "id": self.identifier,
            "title": self.title, "mode": self.mode, "source": self.source,
        }

    def matches(self, terms: list[str]) -> bool:
        """Search names, identifiers and policy text with AND semantics."""
        fields = " ".join(self.metadata().values()) + " " + self.code
        if self.engine == "elastic":
            fields += " ELK"
        folded = fields.casefold()
        return all(term.casefold() in folded for term in terms)


def _field(pattern: str, text: str) -> str:
    match = re.search(pattern, text, re.MULTILINE)
    if not match:
        raise ValueError(f"missing policy field matching {pattern}")
    return match[1].strip()


def _records(engine: str, text: str):
    """Extract IDs and titles while keeping each declaration readable."""
    lines = [line for line in text.splitlines()
             if line.strip() and not line.lstrip().startswith("#")]
    if engine in {"snort", "suricata"}:
        for line in lines:
            mode = line.split()[0]
            if mode not in {"alert", "drop"} or not line.endswith(")"):
                raise ValueError("expected a single-line alert or drop rule")
            yield (_field(r"\bsid:\s*(\d+);", line),
                   _field(r'msg:"([^"]+)";', line), mode, line)
    elif engine == "elastic":
        for line in lines:
            row = json.loads(line)
            if not isinstance(row, dict) or row.get("enabled") is not False:
                raise ValueError("Elastic rules must be disabled")
            if not row.get("query") or not row.get("index"):
                raise ValueError("missing Elastic query or index")
            yield row.get("rule_id"), row.get("name"), "disabled", line
    elif engine == "wazuh":
        group = ElementTree.fromstring(text)
        if group.tag != "group":
            raise ValueError("expected a Wazuh group")
        for rule in group.findall("rule"):
            # This preview shows the child. Download the entire group to
            # preserve the enclosing metadata and all sibling rules.
            code = ElementTree.tostring(rule, encoding="unicode").strip()
            yield (rule.get("id"), rule.findtext("description"), "alert", code)
    elif engine == "sigma":
        if len(re.findall(r"^id:", text, re.MULTILINE)) != 1:
            raise ValueError("expected a single Sigma rule")
        yield (_field(r"^id: (.+)$", text), _field(r"^title: (.+)$", text),
               "query", text)
    elif engine == "yara":
        for block in re.split(r"(?=^rule )", text, flags=re.MULTILINE):
            if block.strip():
                yield (_field(r"^rule (\w+) \{", block),
                       _field(r'description\s*=\s*"([^"]+)"', block),
                       "scan", block.strip())


def load_detections(root: Path) -> list[Detection]:
    """Read local policies and reject ambiguous IDs and indirect paths."""
    rules = root / "defensive" / "rules"
    seen = set()
    result = []
    for engine, (_, suffix) in ENGINES.items():
        directory = rules / engine
        if directory.resolve() != directory.absolute():
            raise ValueError(f"indirect policy directory: {directory}")
        for path in sorted(directory.glob("*" + suffix)):
            source = path.relative_to(root).as_posix()
            if path.name.startswith("."):
                continue
            if path.resolve() != path.absolute() or not path.is_file():
                raise ValueError(f"invalid policy path: {source}")
            try:
                raw = path.read_text(encoding="utf-8-sig")
                records = list(_records(engine, raw))
                if not records:
                    raise ValueError("no rules found")
                for key, title, mode, code in records:
                    if not isinstance(key, str) or not re.fullmatch(
                            r"[A-Za-z0-9_-]+", key):
                        raise ValueError("invalid rule ID")
                    if not isinstance(title, str) or not title.strip():
                        raise ValueError("missing rule name")
                    if key.casefold() in seen:
                        raise ValueError(f"duplicate rule ID {key}")
                    seen.add(key.casefold())
                    result.append(Detection(
                        engine, key, title, mode, source, code,
                    ))
            except (ValueError, ElementTree.ParseError) as error:
                raise ValueError(f"{source}: {error}") from error
    return result
