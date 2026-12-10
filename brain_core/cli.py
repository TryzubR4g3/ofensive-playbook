"""Register commands and render human-readable or JSON results."""

from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

from . import ROOT
from .terminal import configure_color

HELP = """Usage: brain [--color=auto|always|never] <command> [args]

  search <terms>            Search every note, command, payload,
                            script and writeup
                            (every word on the same line)
  search <section> <terms>  Scope to tools, techniques, exploits,
                            payloads, privesc, playbooks, scripts,
                            defense, docs or writeups
  search --json <terms>     Structured results: section, path, matches
  search <terms> -C N       Show N context lines (-A/-B for one side)
  cmd <terms>               Search fenced command blocks only
  tool|exploit|technique|payload|script|writeup <name> [--json]
                            Read a note; JSON lists every matching path
  <topic> [keyword]         Search one phase scope (recon, privesc, web, ...)
  topics                    List every topic scope
  stats                     Count the notes in every section
  check [--json]            Validate links, catalog notes and reports
  completion <shell>        Print completion for bash, zsh or powershell
  orphans [--json] [--section X]
                            Notes that no Markdown file links to
  machine <name> [--json]   Notes, writeup and scripts used on one machine
  machine --list [--json]   List every machine with its note count
  coverage [--json] [--missing]
                            Offensive families against defensive notes
  path [name] [--json]      Curated study routes: oscp, cpts, web, ad
  cve <CVE-ID> [--json]     Every note and writeup that cites a CVE
  cwe <CWE-ID> [--json]     Every note that cites a CWE
  code <language> <terms>   Search extracted scripts by language
  scripts check [--json]    Syntax-check the extracted scripts
  export [--out DIR]        Build the HTML edition; --clean removes old
                            output and --check verifies generated links
  new writeup <path>        Scaffold a Ra-style lab or web writeup
  lint <file|--all> [--json]
                            Validate report blocks, fences, links and Used on
  used-on <machine>         Notes tagged with one machine
  backrefs <note>           Writeups that link to a note
  list <section|all>        List the files in a section
                            (docs is searchable too)
  open <path>               Print or open a note with $EDITOR
  defense search [terms]    Ranked search over defensive techniques,
                            tools and playbooks
  defense show <id>         Read a catalog note
  defense advisory <CVE>    Show references and cached remediation data
  defense audit             Report writeup coverage and link issues
  defense check             Validate catalog notes and writeup reports
  guide                     Show worked examples for both halves

Use brain guide for examples and open the README for the full map."""


def positive_int(value: str) -> int:
    """Parse a positive integer for argparse."""
    number = int(value)
    if number < 1:
        raise argparse.ArgumentTypeError("expected a positive integer")
    return number


def print_json(value) -> None:
    """Print stable, readable JSON."""
    print(json.dumps(value, ensure_ascii=False, indent=2))


def defense(root: Path, argv: list[str]) -> int:
    """Dispatch the defense subcommands."""
    from .advisories import CVE_ID, format_advisory, get_advisory
    from .audit import audit_writeups
    from .catalog import (
        NOTE_TYPES,
        check_notes,
        load_notes,
        normalize,
        rank_notes,
    )

    parser = argparse.ArgumentParser(
        prog="brain defense",
        description="Search defensive techniques, tools and playbooks.",
    )
    commands = parser.add_subparsers(dest="action")
    search = commands.add_parser("search", help="search the curated catalog")
    search.add_argument("query", nargs="*", help="search terms")
    search.add_argument(
        "--type", choices=NOTE_TYPES, help="filter by note type"
    )
    search.add_argument(
        "--limit", type=positive_int, default=20, help="maximum results"
    )
    search.add_argument(
        "--json", action="store_true", help="print results as JSON"
    )
    show = commands.add_parser("show", help="read a catalog note")
    show.add_argument("id", help="note ID returned by search")
    advisory = commands.add_parser(
        "advisory", help="show sources and remediation details for a CVE"
    )
    advisory.add_argument("cve", metavar="CVE-YYYY-NNNN")
    advisory.add_argument(
        "--refresh",
        action="store_true",
        help="update data from public advisory services",
    )
    advisory.add_argument(
        "--json", action="store_true", help="print structured advisory data"
    )
    audit = commands.add_parser(
        "audit", help="report writeup coverage and link issues"
    )
    audit.add_argument(
        "--json", action="store_true", help="print a structured audit"
    )
    commands.add_parser(
        "check", help="validate catalog notes and writeup reports"
    )
    args = parser.parse_args(argv)

    if args.action is None:
        parser.print_help()
        return 0
    if args.action == "advisory":
        if not CVE_ID.fullmatch(args.cve):
            advisory.error("expected a CVE identifier in CVE-YYYY-NNNN format")
        record = get_advisory(args.cve.upper(), args.refresh)
        if args.json:
            print_json(record)
        else:
            print(format_advisory(record))
            from .identifiers import collect

            matches = collect(root, args.cve.upper())
            if matches:
                print(f"\nRepository notes for {args.cve.upper()}:")
                for match in matches:
                    print(
                        f"  {match['path']}:{match['line']}  "
                        f"{match['text'][:100]}"
                    )
            for warning in record["warnings"]:
                print(warning, file=sys.stderr)
        return int(args.refresh and not record["data"])

    try:
        notes = load_notes(root)
        if not notes:
            raise ValueError("The defensive catalog is empty")
        if args.action in {"audit", "check"}:
            report = audit_writeups(root, notes)
            if args.action == "check":
                issues = check_notes(root, notes) + report["errors"]
                issues += [
                    f"{name} has no report header"
                    for name in report["missing_reports"]
                ]
                for issue in issues:
                    print(issue, file=sys.stderr)
                if not issues:
                    print(
                        f"Validated {len(notes)} catalog notes and "
                        f"{report['reports']} writeup reports."
                    )
                return int(bool(issues))
            elif args.json:
                print_json(report)
            else:
                print_audit(report)
            return 0
    except (OSError, ValueError) as error:
        print(
            f"Could not read the catalog or writeups ({error})",
            file=sys.stderr,
        )
        return 2

    if args.action == "show":
        note = notes.get(args.id.casefold())
        if note:
            print(f"# {note.title}\n\n{note.body}")
            return 0
        print(
            f"Unknown note {args.id}. Use brain defense search.",
            file=sys.stderr,
        )
        return 1

    query = normalize(" ".join(args.query))
    if args.query and not query:
        search.error("enter a term containing letters or numbers")
    results = rank_notes(notes.values(), query, args.type)[: args.limit]
    if args.json:
        print_json([note.metadata() for note in results])
    elif results:
        for note in results:
            print(f"[{note.type}] {note.title} ({note.id})\n  {note.summary}")
        print("\nRead a full note with brain defense show <id>.")
    else:
        from .aliases import suggestions as name_suggestions

        hints = name_suggestions(query, (note.id for note in notes.values()))
        if hints:
            print(
                "No matches. Try fewer terms, a broader note type, or: "
                + ", ".join(f"brain defense show {hint}" for hint in hints)
            )
        else:
            print("No matches. Try fewer terms or a broader note type.")
    return 0 if results else 1


def export_command(root: Path, argv: list[str]) -> int:
    """Render the repository as a static HTML site."""
    from .export import check_site, clean_site, export_site

    parser = argparse.ArgumentParser(
        prog="brain export", description="Build a static HTML site."
    )
    parser.add_argument("--out", help="output directory (default: dist/brain)")
    parser.add_argument(
        "--clean", action="store_true", help="remove old output first"
    )
    parser.add_argument(
        "--check", action="store_true", help="verify generated internal links"
    )
    args = parser.parse_args(argv)
    output = Path(args.out) if args.out else root / "dist" / "brain"
    try:
        if args.clean:
            clean_site(root, output)
        result = export_site(root, output)
    except (OSError, ValueError) as error:
        print(f"Export failed: {error}", file=sys.stderr)
        return 1
    print(
        f"Exported {result['pages']} pages and "
        f"{result['index']} search entries to {result['out']}."
    )
    if args.check:
        broken = check_site(output)
        for item in broken:
            print(f"{item['page']}: {item['target']}")
        print(
            f"Checked generated site: {len(broken)} broken internal link(s)."
        )
        return 1 if broken else 0
    return 0


def new_writeup(root: Path, argv: list[str]) -> int:
    """Create a writeup skeleton with a report block."""
    from .writeups import create_writeup

    parser = argparse.ArgumentParser(prog="brain new")
    sub = parser.add_subparsers(dest="kind", required=True)
    writeup = sub.add_parser("writeup", help="create a writeup skeleton")
    writeup.add_argument("target", help="path under writeups/, without .md")
    writeup.add_argument(
        "--platform", help="platform label (default: first path segment)"
    )
    writeup.add_argument("--difficulty", default="Medium")
    writeup.add_argument(
        "--status",
        default="Documented",
        choices=["Documented", "Limited detail"],
    )
    writeup.add_argument("--title")
    writeup.add_argument(
        "--template",
        choices=["auto", "lab", "web"],
        default="auto",
        help="layout: auto by platform, Ra-style lab, or web lab",
    )
    args = parser.parse_args(argv)
    try:
        destination = create_writeup(
            root,
            args.target,
            platform=args.platform,
            difficulty=args.difficulty,
            status=args.status,
            title=args.title,
            template=args.template,
        )
    except (FileExistsError, ValueError) as error:
        print(error, file=sys.stderr)
        return 1
    print(destination.relative_to(root).as_posix())
    return 0


def lint_writeups(root: Path, argv: list[str]) -> int:
    """Validate one writeup or the complete writeups tree."""
    from .writeups import lint_all, lint_file

    parser = argparse.ArgumentParser(
        prog="brain lint", description="Validate writeup structure."
    )
    parser.add_argument("target", nargs="?", help="writeup path")
    parser.add_argument(
        "--all", action="store_true", help="lint every writeup"
    )
    parser.add_argument(
        "--json", action="store_true", help="print a structured report"
    )
    args = parser.parse_args(argv)
    if not args.all and not args.target:
        parser.error("choose a writeup or --all")

    if args.all:
        issues = lint_all(root)
    else:
        path = Path(args.target)
        if not path.is_absolute():
            path = root / path
        path = path.resolve()
        try:
            relative = path.relative_to(root.resolve()).as_posix()
        except ValueError:
            print("Writeup must stay inside the repository.", file=sys.stderr)
            return 2
        if not path.is_file():
            print(f"Writeup not found: {path}", file=sys.stderr)
            return 2
        issues = [
            {"path": relative, **issue} for issue in lint_file(root, path)
        ]

    errors = sum(1 for issue in issues if issue["severity"] == "error")
    warnings = len(issues) - errors
    if args.json:
        print_json(
            {
                "ok": not errors,
                "errors": errors,
                "warnings": warnings,
                "issues": issues,
            }
        )
    else:
        for issue in issues:
            print(
                f"{issue['path']}:{issue['line']}  "
                f"{issue['severity']}  {issue['message']}"
            )
        print(f"{errors} error(s), {warnings} warning(s).")
    return 1 if errors else 0


def scripts_check(root: Path, argv: list[str]) -> int:
    """Run the available syntax checker over the extracted scripts."""
    from .scripts import check_scripts

    parser = argparse.ArgumentParser(
        prog="brain scripts check",
        description="Syntax-check extracted scripts.",
    )
    parser.add_argument(
        "--json", action="store_true", help="print a structured report"
    )
    args = parser.parse_args(argv)

    results = check_scripts(root)
    failed = [item for item in results if item["status"] == "failed"]
    skipped = [item for item in results if item["status"] == "skipped"]
    if args.json:
        print_json({"ok": not failed, "results": results})
    else:
        for item in failed:
            print(f"{item['path']}  {item['language']}  {item['detail']}")
        print(
            f"{len(results) - len(failed) - len(skipped)} checked, "
            f"{len(failed)} failed, {len(skipped)} skipped."
        )
    return 1 if failed else 0


def check(root: Path, argv: list[str]) -> int:
    """Validate links, catalog notes and writeup reports in one command."""
    from .audit import audit_writeups
    from .catalog import check_notes, load_notes
    from .links import check_links

    parser = argparse.ArgumentParser(
        prog="brain check",
        description="Validate links, catalog notes and reports.",
    )
    parser.add_argument(
        "--json", action="store_true", help="print a structured report"
    )
    args = parser.parse_args(argv)

    broken = check_links(root)
    issues: list[str] = []
    notes_count = 0
    reports = 0
    try:
        notes = load_notes(root)
        notes_count = len(notes)
        issues.extend(check_notes(root, notes))
        report = audit_writeups(root, notes)
        reports = report["reports"]
        issues.extend(report["errors"])
        issues.extend(
            f"{name} has no report header"
            for name in report["missing_reports"]
        )
    except (OSError, ValueError) as error:
        issues.append(f"catalog: {error}")

    ok = not broken and not issues
    if args.json:
        print_json(
            {
                "ok": ok,
                "broken_links": [link.metadata() for link in broken],
                "issues": issues,
                "notes": notes_count,
                "reports": reports,
            }
        )
    else:
        for link in broken:
            print(f"{link.path}:{link.line}  {link.target}")
        for issue in issues:
            print(issue)
        print(
            f"{len(broken)} broken link(s), {len(issues)} catalog issue(s), "
            f"{notes_count} catalog notes and {reports} report headers."
        )
    return 0 if ok else 1


def completion(root: Path, argv: list[str]) -> int:
    """Print a shell completion script."""
    from .completion import SHELLS, script

    if not argv:
        print("usage: brain completion " + "|".join(SHELLS), file=sys.stderr)
        return 2
    if argv[0] in {"--help", "-h"}:
        print("usage: brain completion " + "|".join(SHELLS))
        return 0
    try:
        print(script(argv[0], root), end="")
    except ValueError as error:
        print(error, file=sys.stderr)
        return 2
    return 0


def print_audit(report: dict) -> None:
    """Print a readable writeup audit."""
    print(f"{report['reports']} writeups have a validated report header.")
    for platform, counts in sorted(report["by_platform"].items()):
        print(
            f"  {platform}  {counts['reports']}/{counts['writeups']} validated"
        )
    print(
        f"{report['without_legacy_links']} writeups have no original "
        "links to reusable notes."
    )
    for label, items in (
        ("Limited source detail", report["limited_sources"]),
        ("Missing report header", report["missing_reports"]),
        ("Invalid report metadata", report["errors"]),
    ):
        for item in items:
            print(f"{label}  {item}")
    for issue in report["broken_legacy_links"]:
        print(f"Original links to review  {issue['path']} ({issue['count']})")


def main(argv: list[str]) -> int:
    """Dispatch a brain command."""
    args = configure_color(argv)
    if not args or args[0] in {"--help", "-h", "help"}:
        print(HELP)
        return 0
    if args[0] == "check":
        return check(ROOT, args[1:])
    if args[0] == "completion":
        return completion(ROOT, args[1:])
    if args[0] == "scripts" and args[1:2] == ["check"]:
        return scripts_check(ROOT, args[2:])
    if args[0] == "export":
        return export_command(ROOT, args[1:])
    if args[0] == "new":
        return new_writeup(ROOT, args[1:])
    if args[0] == "lint":
        return lint_writeups(ROOT, args[1:])
    if args[0] in {"defense", "defensa"}:
        return defense(ROOT, args[1:])

    from .legacy import main as legacy_main

    return legacy_main(args)
