"""Curated study routes assembled from existing repository notes."""

from __future__ import annotations

from dataclasses import dataclass
from pathlib import Path

from .aliases import suggestions


@dataclass(frozen=True)
class Step:
    path: str
    title: str
    why: str

    def metadata(self) -> dict:
        """Return a JSON-ready step."""
        return {"path": self.path, "title": self.title, "why": self.why}


@dataclass(frozen=True)
class Route:
    name: str
    title: str
    summary: str
    steps: tuple[Step, ...]

    def metadata(self) -> dict:
        """Return a JSON-ready route."""
        return {
            "name": self.name,
            "title": self.title,
            "summary": self.summary,
            "steps": [step.metadata() for step in self.steps],
        }


ROUTES: dict[str, Route] = {
    "oscp": Route(
        "oscp",
        "OSCP: enumeration to local privilege escalation",
        (
            "A single-host path from scanning to a stable shell "
            "and root or SYSTEM."
        ),
        (
            Step(
                "offensive/playbooks/recon/infrastructure-discovery.md",
                "Map the surface",
                (
                    "Start with service discovery and a written "
                    "inventory of reachable ports."
                ),
            ),
            Step(
                "offensive/playbooks/enumeration/linux.md",
                "Enumerate the foothold",
                (
                    "Collect users, services, mounts and writable paths "
                    "before choosing an exploit."
                ),
            ),
            Step(
                "offensive/playbooks/recon/web-discovery.md",
                "Review the web surface",
                (
                    "Cover directories, parameters and default content "
                    "on every HTTP service."
                ),
            ),
            Step(
                "offensive/playbooks/post-exploitation/"
                "linux-privilege-escalation.md",
                "Escalate locally",
                (
                    "Work from sudo and SUID through cron, services "
                    "and capabilities."
                ),
            ),
            Step(
                "offensive/playbooks/network/pivoting-and-tunneling.md",
                "Reach the next network",
                "Pivot only after the local host is stable and documented.",
            ),
        ),
    ),
    "cpts": Route(
        "cpts",
        "CPTS: Active Directory attack chain",
        "Domain enumeration through credential access and path abuse.",
        (
            Step(
                "offensive/playbooks/enumeration/ad-enumeration.md",
                "Enumerate the domain",
                (
                    "Build the user, group, computer and trust picture "
                    "before touching credentials."
                ),
            ),
            Step(
                "offensive/exploits/ad/asreproast.md",
                "Request AS-REP hashes",
                "Target accounts without Kerberos pre-authentication.",
            ),
            Step(
                "offensive/exploits/ad/kerberos-roasting.md",
                "Request service tickets",
                "Find SPNs and crack the returned TGS-REP hashes offline.",
            ),
            Step(
                "offensive/exploits/ad/ntlm-capture-crack.md",
                "Capture and relay NTLM",
                (
                    "Use coercion and poisoning only where the "
                    "authentication boundary allows it."
                ),
            ),
            Step(
                "offensive/exploits/ad/password-spraying.md",
                "Test credentials carefully",
                (
                    "Spray with lockout thresholds in mind and record "
                    "every attempt."
                ),
            ),
            Step(
                "offensive/playbooks/exploitation/"
                "active-directory-exploitation.md",
                "Chain the access",
                (
                    "Turn the collected credentials into sessions, "
                    "shares and delegated rights."
                ),
            ),
            Step(
                "offensive/exploits/ad/adidns-poisoning.md",
                "Abuse name resolution",
                "Escalate from a writable DNS record to credential capture.",
            ),
        ),
    ),
    "web": Route(
        "web",
        "Web: discovery to code execution",
        (
            "A focused route across the web notes: content discovery, "
            "injection, file paths and payloads."
        ),
        (
            Step(
                "offensive/playbooks/recon/web-discovery.md",
                "Discover content",
                (
                    "Map vhosts, directories and parameters before "
                    "testing a single payload."
                ),
            ),
            Step(
                "offensive/techniques/sqli/boolean-based-blind-sqli.md",
                "Test injection",
                (
                    "Use a blind boolean signal when errors and unions "
                    "are filtered."
                ),
            ),
            Step(
                "offensive/exploits/web-rce/apache-path-traversal-rce.md",
                "Read outside the root",
                (
                    "Confirm traversal, then locate logs, keys and "
                    "writable paths."
                ),
            ),
            Step(
                "offensive/exploits/web-rce/werkzeug-debug-rce.md",
                "Turn debug access into code",
                (
                    "Use the debugger console only when it is exposed "
                    "and reachable."
                ),
            ),
            Step(
                "offensive/payloads/webshells/jsp-war-reverse-shell.md",
                "Deploy a shell",
                (
                    "Keep the payload aligned with the application "
                    "server and its extensions."
                ),
            ),
            Step(
                "defensive/techniques/input-boundaries.md",
                "Review the boundary",
                (
                    "Close the route by checking the control that "
                    "should have stopped it."
                ),
            ),
        ),
    ),
    "ad": Route(
        "ad",
        "Active Directory: SMB and credential paths",
        (
            "A shorter SMB-first route for domains where Kerberos "
            "is not the first signal."
        ),
        (
            Step(
                "offensive/playbooks/enumeration/smb.md",
                "Enumerate SMB",
                (
                    "Start with shares, sessions and signing before "
                    "authenticated attacks."
                ),
            ),
            Step(
                "offensive/playbooks/enumeration/rid-brute.md",
                "Enumerate users",
                (
                    "Recover account names when LDAP is closed but RID "
                    "lookups are allowed."
                ),
            ),
            Step(
                "offensive/exploits/ad/ntlm-capture-crack.md",
                "Capture authentication",
                "Collect NetNTLM responses and crack them offline.",
            ),
            Step(
                "offensive/exploits/ad/password-spraying.md",
                "Reuse passwords",
                "Spray only inside the lockout policy and log each candidate.",
            ),
            Step(
                "offensive/exploits/ad/shadow-credentials.md",
                "Escalate with PKINIT",
                (
                    "Use shadow credentials when write access to an "
                    "account object is available."
                ),
            ),
        ),
    ),
}

ALIASES = {
    "oscp": "oscp",
    "cpts": "cpts",
    "htb": "cpts",
    "web": "web",
    "ad": "ad",
    "active-directory": "ad",
    "smb": "ad",
}


def names() -> list[str]:
    """Return route names in display order."""
    return list(ROUTES)


def route(name: str) -> Route | None:
    """Resolve a route name or alias."""
    return ROUTES.get(ALIASES.get(name.casefold(), name.casefold()))


def route_report(root: Path, name: str) -> dict:
    """Return a route and whether each step exists."""
    selected = route(name)
    if selected is None:
        return {
            "found": False,
            "name": name,
            "suggestions": suggestions(name, names()),
            "steps": [],
        }
    steps = []
    for step in selected.steps:
        steps.append(
            {
                **step.metadata(),
                "exists": (root / step.path).is_file(),
            }
        )
    return {
        "found": True,
        "name": selected.name,
        "title": selected.title,
        "summary": selected.summary,
        "steps": steps,
    }


def validate(root: Path) -> list[str]:
    """List route steps that point to missing files."""
    missing = []
    for selected in ROUTES.values():
        for step in selected.steps:
            if not (root / step.path).is_file():
                missing.append(f"{selected.name}: {step.path}")
    return missing
