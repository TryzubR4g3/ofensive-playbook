"""Register commands and render human-readable or JSON results."""

from __future__ import annotations

import argparse
import json
import shutil
import sys
import textwrap
from pathlib import Path

from . import ROOT
from .terminal import bold, configure_color, cyan, dim, green, red

HELP = """Usage: brain [--color=auto|always|never] <command> [args]

Find and read notes
  search <terms>            Search every note, command, payload,
                            script and writeup
                            (every word on the same line)
  search <section> <terms>  Scope to tools, techniques, exploits,
                            payloads, privesc, playbooks, scripts,
                            defense, docs or writeups
  search --json <terms>     Structured results: section, path, matches
  search <terms> -C N       Show N context lines (-A/-B for one side)
  cmd <terms>               Search code blocks and marked command lines
  <collection> [name] [--json]
                            List entries or read a named file with tool,
                            technique, exploit, payload, privesc, playbook,
                            script, writeup or doc. JSON lists matches.
  <topic> [keyword]         Search one phase scope (recon, privesc, web, ...)
  topics                    List every topic scope
  list <section|all>        List the files in a section
  open <path>               Open with $EDITOR or $VISUAL, or print the file
  guide                     Show worked examples for both halves

Explore the repository
  orphans [--json] [--section X]
                            Notes that no Markdown file links to
  machine <name> [--json]   Notes, writeup and scripts used on one machine
  machine --list [--json]   List every machine with its note count
  coverage [--json] [--missing]
                            Offensive families against defensive notes
  cve <CVE-ID> [--json]     Every note and writeup that cites a CVE
  cwe <CWE-ID> [--json]     Every note that cites a CWE
  code <language> <terms>   Search extracted scripts by language
  used-on <machine>         Notes tagged with one machine
  backrefs <note>           Writeups that link to a note

Repository maintenance
  stats [--json]            Count files by section, topics and machines
  check [--editorial] [--json]
                            Check links, notes and reports. Add --editorial
                            for duplicate titles and unlinked notes.
  completion <shell>        Print completion for bash, zsh or PowerShell
  scripts check [--json]    Syntax-check the extracted scripts
  export [--out DIR]        Build the HTML edition; --clean removes old
                            output and --check verifies generated links
  serve [--out DIR] [--port N]
                            Preview an exported workspace on localhost
  new writeup <path>        Scaffold a Ra-style lab or web writeup
  lint <file|--all> [--json]
                            Validate report blocks, fences, links and Used on

Defensive catalog
  defense search [terms]    Ranked search over defensive techniques,
                            tools and playbooks
  defense show <id>         Read a catalog note
  defense rules [terms]     Find detections by engine, identifier or text
  defense advisory <CVE>    Show references and cached remediation data
  defense audit             Report writeup coverage and link issues
  defense check             Validate catalog notes and writeup reports

Use brain help <command> for options or brain guide for examples."""


def positive_int(value: str) -> int:
    """Parse a positive integer for argparse."""
    number = int(value)
    if number < 1:
        raise argparse.ArgumentTypeError("expected a positive integer")
    return number


def stats_command(argv: list[str]) -> int:
    """Count each section and the distinct machines cited in the notes."""
    from . import SECTIONS
    from .inventory import section_files
    from .legacy_topics import TOPICS
    from .machines import collect_entries, machine_index

    parser = argparse.ArgumentParser(
        prog="brain stats", description="Summarize the local repository."
    )
    parser.add_argument(
        "--json", action="store_true", help="print counts as JSON"
    )
    args = parser.parse_args(argv)
    sections = {
        name: sum(1 for _ in section_files(ROOT, name)) for name in SECTIONS
    }
    total = sum(sections.values())
    machines = len(machine_index(collect_entries(ROOT)))
    if args.json:
        print_json({
            "sections": sections, "files": total,
            "topics": len(TOPICS), "machines": machines,
        })
    else:
        print(bold("Breach & Bastion") + "  " + dim("Repository stats"))
        print()
        width = max(len(name) for name in sections) + 2
        print(dim(f"{'Section':<{width}}{'Files':>5}"))
        for name, count in sections.items():
            print(f"{name:<{width}}{count:>5}")
        print(bold(f"{'Total':<{width}}{total:>5}"))
        print(f"\n{len(TOPICS)} topics · {machines} machines tracked")
    return 0


def print_json(value) -> None:
    """Print stable, readable JSON."""
    print(json.dumps(value, ensure_ascii=False, indent=2))


def print_catalog_results(results, limit: int, query: str) -> None:
    """Render a ranked shortlist and an actionable command for its top hit."""
    from .catalog import match_reason

    shown = results[:limit]
    total = len(results)
    noun = "match" if total == 1 else "matches"
    count = f"{len(shown)} of {total}" if len(shown) < total else str(total)
    width = max(20, min(96, shutil.get_terminal_size().columns))
    print(bold("Defensive catalog") + f"  {count} {noun}")
    digits = len(str(len(shown)))
    indent = " " * (digits + 2)
    details = textwrap.TextWrapper(
        width=width, initial_indent=indent, subsequent_indent=indent
    )
    for rank, note in enumerate(shown, 1):
        prefix = f"{rank:>{digits}}. "
        title = textwrap.fill(
            note.title, width, initial_indent=prefix, subsequent_indent=indent
        )
        print()
        print(bold(title))
        print(cyan(details.fill(f"{note.type} · {note.id}")))
        if query:
            print(dim(details.fill(match_reason(note, query))))
        print(details.fill(note.summary))
    print()
    print(dim("Open first result"))
    print(f"brain defense show {shown[0].id}")


def defense(root: Path, argv: list[str]) -> int:
    """Dispatch the defense subcommands."""
    from .advisories import CVE_ID, format_advisory, get_advisory
    from .audit import audit_writeups
    from .detections import ENGINES, load_detections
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
    rules = commands.add_parser("rules", help="find detection policies")
    rules.add_argument("terms", nargs="*", help="match all terms")
    rules.add_argument("--engine", type=str.lower, choices=[*ENGINES, "elk"])
    rules.add_argument("--id", help="match an exact rule ID")
    rules.add_argument("--json", action="store_true", help="list metadata")
    search = commands.add_parser("search", help="search the curated catalog")
    search.add_argument("query", nargs="*", help="search terms")
    search.add_argument("--tag", help="require an exact catalog tag")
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
    if argv and argv[0] in {"search", "rules"}:
        # Parse the leaf directly so filters can sit between query terms.
        leaf = search if argv[0] == "search" else rules
        args = leaf.parse_intermixed_args(argv[1:])
        args.action = argv[0]
    else:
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
        if args.action == "rules":
            engine = "elastic" if args.engine == "elk" else args.engine
            matches = [
                rule for rule in load_detections(root)
                if (not engine or engine == rule.engine)
                and (args.id is None or
                     args.id.casefold() == rule.identifier.casefold())
                and rule.matches(args.terms)
            ]
            if args.json:
                print_json([rule.metadata() for rule in matches])
            elif not matches:
                print("No matching detections.")
            else:
                for rule in matches:
                    label = ENGINES[rule.engine][0]
                    print(f"{cyan(label)}  {bold(rule.identifier)}  "
                          f"{rule.mode}")
                    print(f"  {rule.title}\n  {dim(rule.source)}")
            return int(not matches)
        notes = load_notes(root)
        if not notes:
            raise ValueError("The defensive catalog is empty")
        if args.action in {"audit", "check"}:
            report = audit_writeups(root, notes)
            if args.action == "check":
                policies = load_detections(root)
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
                        f"{report['reports']} writeup reports. "
                        f"Indexed {len(policies)} detection rules."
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
    candidates = list(notes.values())
    if args.tag is not None:
        tag = normalize(args.tag)
        if not tag:
            search.error("enter a tag containing letters or numbers")
        candidates = [
            note for note in candidates
            if tag in {normalize(value) for value in note.tags}
        ]
    results = rank_notes(candidates, query, args.type)
    if args.json:
        print_json([note.metadata() for note in results[:args.limit]])
    elif results:
        print_catalog_results(results, args.limit, query)
    else:
        from .aliases import suggestions as name_suggestions

        names = (
            note.id for note in candidates
            if not args.type or note.type == args.type
        )
        hints = name_suggestions(query, names)
        print("No matches. Try fewer terms or a broader note type.")
        if hints:
            print(
                "  Did you mean: "
                + " · ".join(f"brain defense show {hint}" for hint in hints)
            )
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
        print(red(f"Export failed: {error}"), file=sys.stderr)
        return 1
    print(
        f"Exported {result['pages']} pages and "
        f"{result['index']} search entries to {result['out']}."
    )
    if args.check:
        broken = check_site(output)
        for item in broken:
            print(f"{item['page']}: {item['target']}")
        report = (
            f"Checked generated site: {len(broken)} broken internal link(s)."
        )
        print(red(report) if broken else green(report))
        return 1 if broken else 0
    return 0


def serve_command(root: Path, argv: list[str]) -> int:
    """Preview an existing export without serving the source tree."""
    from .preview import serve

    parser = argparse.ArgumentParser(
        prog="brain serve", description="Preview the HTML edition locally."
    )
    parser.add_argument(
        "--out", type=Path, default=root / "dist" / "brain",
        help="exported directory (default: dist/brain)",
    )
    parser.add_argument(
        "--port", type=int, default=8000, help="local port (default: 8000)"
    )
    args = parser.parse_args(argv)
    if not 1 <= args.port <= 65535:
        parser.error("--port must be between 1 and 65535")
    try:
        serve(args.out, args.port)
    except (OSError, ValueError) as error:
        print(red(f"Preview failed: {error}"), file=sys.stderr)
        return 1
    return 0


def new_writeup(root: Path, argv: list[str]) -> int:
    """Create a writeup skeleton with a report block."""
    from .writeups import create_writeup

    parser = argparse.ArgumentParser(prog="brain new")
    sub = parser.add_subparsers(dest="kind", required=True)
    writeup = sub.add_parser("writeup", help="create a writeup skeleton")
    writeup.add_argument(
        "target", help="path under offensive/writeups/, without .md"
    )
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
    parser.add_argument("--editorial", action="store_true",
                        help="include non-blocking editorial review items")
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
    extra = {}
    if args.editorial:
        from .links import editorial_review

        extra["editorial"] = editorial_review(root)
    if args.json:
        print_json(
            {
                "ok": ok,
                "broken_links": [link.metadata() for link in broken],
                "issues": issues,
                "notes": notes_count,
                "reports": reports,
                **extra,
            }
        )
    else:
        if args.editorial:
            print(bold("Editorial review"))
            for name, items in extra["editorial"].items():
                print(f"{name.replace('_', ' ').capitalize():24} {len(items)}")
            print(dim("Use --editorial --json for paths and titles."))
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
        output = script(argv[0], root)
    except ValueError as error:
        print(error, file=sys.stderr)
        return 2
    # Shell scripts must keep LF endings so bash, zsh and PowerShell can
    # evaluate them on Windows as well as on Unix.
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(newline="\n")
    print(output, end="")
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
    if args[:1] == ["help"] and len(args) > 1:
        path = args[1:]
        # Only known subcommand parsers may receive a two-part help path.
        # A filename or positional operand must never trigger a command.
        nested = len(path) == 2 and (
            path[0] in {"defense", "defensa", "new"}
            or path == ["scripts", "check"]
        )
        if len(path) > 1 and not nested:
            print("usage: brain help <command> [subcommand]", file=sys.stderr)
            return 2
        args = [*path, "--help"]
    if not args or args[0] in {"--help", "-h", "help"}:
        for line in HELP.splitlines():
            print(bold(line) if line and not line.startswith(" ") else line)
        return 0
    if args[0] == "check":
        return check(ROOT, args[1:])
    if args[0] == "stats":
        return stats_command(args[1:])
    if args[0] == "completion":
        return completion(ROOT, args[1:])
    if args[0] == "scripts" and args[1:2] == ["check"]:
        return scripts_check(ROOT, args[2:])
    if args[0] == "export":
        return export_command(ROOT, args[1:])
    if args[0] == "serve":
        return serve_command(ROOT, args[1:])
    if args[0] == "new":
        return new_writeup(ROOT, args[1:])
    if args[0] == "lint":
        return lint_writeups(ROOT, args[1:])
    if args[0] in {"defense", "defensa"}:
        return defense(ROOT, args[1:])

    from .legacy import main as legacy_main

    return legacy_main(args)
