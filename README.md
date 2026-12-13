# Breach & Bastion

Breach & Bastion is a local technical library for security research and
defensive review. Read a case, trace a control back to its source and check
the evidence behind a recommendation. The same Markdown collection powers
the command line and a static web reader.

[Quick start](#quick-start) · [Reader](#browse-the-html-edition) ·
[Detection rules](defensive/rules/README.md) · [Glossary](docs/glossary.md) ·
[Contributing](CONTRIBUTING.md) · [Security](SECURITY.md) · [Changes](CHANGELOG.md)

## What is in the repository

| Half | Sections | What you find |
|---|---|---|
| Offensive | `offensive/tools/`, `offensive/techniques/`, `offensive/exploits/`, `offensive/payloads/`, `offensive/privesc/`, `offensive/playbooks/` | Command references, attack technique explanations, exploit walkthroughs, payloads, Linux and Windows privilege escalation, and phase workflows |
| Offensive | `offensive/scripts/` | 41 standalone programs extracted verbatim from the writeups, in their native extension, grouped into 13 functional categories |
| Offensive | `offensive/writeups/` | 110 Hack The Box, OffSec, PortSwigger, TryHackMe and Webverse Labs cases with commands, captures and outcomes |
| Defensive | `defensive/techniques/`, `defensive/tools/`, `defensive/playbooks/` | Vulnerability classes, trust boundaries, detection signals, mitigations, review procedures and remediation workflows |

Every writeup carries a report block with the defensive references, so the same
case can be read as an attack record and as a review checklist.

## Quick start

Run these commands from the repository root. The CLI uses Python's standard
library. The test workflow uses Python 3.11, 3.12 and 3.13.

**Find a defensive control.** Search the catalog, then open the note by its ID.
In PowerShell, run

```powershell
python brain.py defense search "mass assignment" --type technique --limit 3
python brain.py defense show api-mass-assignment
```

In Bash, use the same commands through the launcher.

```bash
bash brain defense search "mass assignment" --type technique --limit 3
bash brain defense show api-mass-assignment
```

The Bash launcher tries `python3`, then `python`, then `py`, and stops on the
first working interpreter. Set `BRAIN_PYTHON` to the path of your Python
executable when it is installed under a different name or location.

**Open the web reader.** Build and check the local edition, then start the
preview. In PowerShell, run

```powershell
python brain.py export --check
python brain.py serve
```

In Bash, run `bash brain export --check` followed by `bash brain serve`.
Open the address printed by the server, choose **Defensive catalog**, and
select a collection. Press Ctrl+C in the terminal to stop the preview.

Run `brain --help` for the command groups. Use `brain help stats` or
`brain help defense search` to see options for a specific command.

## Search everything

`search` is the unified entry point. It greps every section and prints the
matching files with highlighted lines, plus the writeups that reference each
note.

```bash
bash brain search "kerberos"                 # every section, best match first
bash brain search "kerberos asrep"           # every word must appear on the line
bash brain search scripts "reverse shell"    # only the extracted scripts
bash brain search tools exploits kerberos   # several sections at once
bash brain search --json kerberos | jq .    # structured output
bash brain search kerberos -C 2             # two context lines around each hit
bash brain cmd "find / -perm -4000"          # only fenced command blocks
```

Every result starts with a coloured section badge (`[tools]`, `[scripts]`,
`[writeups]` ...), the file path and its match count. Files are ranked by
file-name match, then an exact phrase hit, then match density, so the best answer
comes first. Multi-word queries are an AND: `kerberos asrep` returns lines that
mention both terms, in any order and any case. Add `-C N` (or `-A N`/`-B N`)
to show context lines around each hit; the default output is unchanged, and
`--json` includes `before` and `after` arrays only when context is requested.

Scope a search by naming one or more sections first: `tools`, `techniques`,
`exploits`, `payloads`, `privesc`, `playbooks`, `scripts`, `defense`, `docs` or
`writeups`. `brain search --json` returns the same results as JSON (section,
path, line, text) for scripts and pipes.

Colour is automatic on a terminal. Force it with `--color=always`, disable it
with `--color=never`, or set `NO_COLOR`/`BRAIN_COLOR=never` in the environment.

When you already know the note, open it directly:

```bash
bash brain tool nmap                      # tool note with its flags
bash brain technique login-response       # technique note
bash brain exploit werkzeug               # exploit walkthrough
bash brain payload php-tcp                # payload snippet
bash brain script tar-wildcard            # extracted script from a case
bash brain writeup Billing search meterpreter
bash brain tool bloodhound --json          # every matching note path
```

Searching by phase uses the topic scopes, which map a workflow stage to the
relevant tools and exploits:

```bash
bash brain topics                         # list every scope
bash brain recon nmap                     # port scans and service discovery
bash brain privesc sudo                   # local escalation notes
bash brain web curl                       # HTTP payloads and web exploitation
```

`used-on` and `backrefs` connect the two directions of the index:

```bash
bash brain used-on Overwatch              # every note used on one machine
bash brain backrefs nmap                  # writeups that link to a note
bash brain stats                          # counts for every section
bash brain stats --json                   # section counts, total files, topics and machines
```

`stats --json` returns the per-section counts in `sections`, their sum in
`files`, and the counts of `topics` and `machines`. The table and JSON use
the same inventory.

## Defensive reference

The defensive catalog is curated: each note has typed tags, a summary and a
References section, and the search ranks title and tag matches above prose.

| Command | Result |
|---|---|
| `defense search "OpenAPI" --type tool --json` | Search tool notes and return structured results |
| `defense search CWE-434 --type technique --limit 5` | Find up to five technique notes by CWE, title or keyword |
| `defense search --tag CWE-915 --json` | Require an exact catalog tag, ignoring case and punctuation |
| `defense show api-function-authorization` | Read the Markdown note for a search result ID |
| `defense rules --engine snort` | Show Snort 3 alerts and policy paths |
| `defense rules --engine wazuh 4697 --json` | Find rules mentioning an event in a Wazuh policy |
| `defense rules --engine elk` | List disabled Elastic Security detections |
| `defense advisory CVE-2021-44228` | Show official references and cached remediation details |
| `defense advisory CVE-2021-44228 --refresh --json` | Refresh public advisory data and return structured results |
| `defense audit --json` | Report coverage by platform, incomplete sources and historical link issues |
| `defense check` | Validate the catalog, writeup report blocks and their defensive references |

Search accepts multiple terms and matches complete identifiers such as
`CWE-915` and `API5:2023`. It ignores case and accents. An exact note ID or
title ranks first, followed by an exact tag. The terminal shows how many
results are displayed and the command to open the first one. The default
limit is 20. Filters include `technique`, `tool` and `playbook`. Options
may appear between query words, as in `brain defense search api --type playbook review`.
Search exits with 0 for matches, 1 for an empty result and 2 for a usage or
catalog read error. `brain search` has no filter flags: name the section instead.

Advisory refresh combines NVD version criteria and CISA KEV information with
version details from reviewed GitHub advisories. The output shows when each
source was checked. A failed refresh can fall back to that source's last cached
result. Set `BRAIN_CACHE_DIR` to override the cache directory.

## Detection rules

The [detection library](defensive/rules/README.md) covers HTTP inspection
with Snort 3 and Suricata, Windows events with Wazuh, Windows and Linux
file events with Sigma, Elastic Security queries for Windows and web logs,
and YARA scans of staged files.
Suricata blocking rules are separate. No command installs a policy.

Open **Browse detection rules** in the reader to compare engines. Each
rule has a searchable preview and a download of its complete policy file.
Use `engine:wazuh 4697`, `engine:elk` or `type:rule status:drop` in search.
In the terminal, run `python brain.py defense rules --id 9902001` for one
exact ID or `python brain.py defense rules --json` for the inventory.
`defense check` checks IDs and reads the inventory without starting engines.
The [detection tests](docs/defense-cli-plan.md#detection-tests) run the
policies against synthetic traffic, audit events and file fragments.

Use the [HTB and TryHackMe guide](defensive/rules/host-cases.md) to trace
alerts to their source cases and check likely false positives. For example,
`python brain.py defense rules --id 110221` shows the Wazuh fields for a
directory key credential addition.

The [application audit guide](defensive/rules/application-audit.md) maps
seven PortSwigger cases to paired Wazuh and Elastic Security detections.
These require trusted application events. Try
`python brain.py defense rules --engine wazuh mfa` to find the MFA rules.

## Writeups and PortSwigger coverage

Writeups live under `offensive/writeups/<platform>/`. The report block records the
platform, source status, overview, defensive takeaways and catalog references.
The lab record follows in visible Markdown. Use TryHackMe's `Ra.md` as the
presentation reference and adapt the headings to the individual case.
`Limited detail` identifies a placeholder or a writeup that stops before the
author records a lab outcome.

PortSwigger Web Security Academy material is under `offensive/writeups/PortSwigger/`.
The [PortSwigger coverage table](docs/defense-cli-plan.md#portswigger-coverage)
maps case topics to catalog notes for authentication, API access control,
SQL injection, file upload isolation, and LLM tool and content security. Run
`defense audit` for the writeups available in your checkout.

The authentication labs cover username enumeration through response text and
response timing, account lockout, shared IP throttling, second-factor step
bypasses, four-digit code brute force, password reset token replay, reset link
poisoning through a forwarding header, password change brute force,
stay-logged-in cookie forging and offline password cracking through XSS. They
link to
[attack analysis of login response discrepancies](offensive/techniques/creds/login-response-discrepancies.md),
[attack analysis of login throttling failures](offensive/techniques/creds/login-throttling-failures.md),
[attack analysis of password reset and change flaws](offensive/techniques/creds/password-reset-flaws.md),
[defensive login failure checks](defensive/playbooks/login-query-review.md)
and [throttling and trusted client identity](defensive/techniques/login-throttling.md).

The [API security review](defensive/playbooks/api-security-review.md)
includes checks for downstream parameters, internal REST routes, recovery
credential delivery and server-owned prices and discounts.

The [LLM tool and content security review](defensive/playbooks/llm-integration-review.md)
covers downstream authorization, tool privileges, retrieved content, and
audit evidence.

## Scripts

The [source code inventory](offensive/scripts/README.md) groups the code recorded in the
writeups into 13 categories, from login testing and SQL extraction to
web shells, reverse shells, memory corruption and host privilege. Each standalone
extract is a verbatim copy in its native extension (`.py`, `.js`, `.php`, `.ps1`,
`.sh`, `.c`, `.sql`, `.asp`), and every category table names the source writeup,
the language and the role the code played. The inventory holds 41 programs drawn
from the recorded cases, and each writeup links the extract beside the block it
came from.

From the CLI, `brain search scripts <term>` searches the extracts and
`brain script <name>` opens one.

## Browse the HTML edition

`brain export` builds the static HTML edition of Breach & Bastion.
The workspace shows the indexed documents, collections and lab platforms
in the current export. Markdown pages have heading anchors and labelled code
blocks. Scripts and plain-text files open in a read-only viewer with line numbers
and a download link. The reading column is centered in the available space.
Long code lines wrap visually, and copying preserves the original line breaks.
Open **Defensive catalog** to choose a review procedure, a technical note
or an analysis tool. Each collection shows its purpose and document count.
In documents with three or more second-level headings, open **On this page**
to jump to a section. Each link has a shareable address. Use the browser's
Back button to return to the previous location.

Use the browser's Print command for a paper copy or PDF. The print layout
uses the page width for the document and switches to light colors.

Search from any page with **Ctrl+K**, **Cmd+K** or **/**. Use the arrow
keys to select a result, Enter to open it and Escape to dismiss the results.
The browser loads the local index when you focus the search field. Use
**Show more** to continue through the matches in batches of 25.

| Search | Scope |
|---|---|
| `type:technique CWE-915` | A complete identifier in technique documents |
| `section:defense "mass assignment"` | A phrase in the defensive collection |
| `platform:TryHackMe status:limited-detail` | Cases with incomplete source records |
| `technology:OpenAPI` | Documents tagged with OpenAPI |

Use **My library** to save a page or heading, add a note, choose a
collection or revisit a recent heading. Export a JSON backup to move
bookmarks and reading preferences to another browser. Import keeps existing
notes when both copies point to the same section. History stays local.
Use **A–Z index** to browse the full collection. **Referenced by** lists
documents that cite the current page outside inventory indexes.
Choose **System**, **Light** or **Dark** in the header.
The browser remembers your preference on the same origin.

Build the site from the repository root:

```bash
bash brain export --out dist/brain --clean --check
```

`--clean` removes stale pages before the build. `--check` validates every
generated internal link and search-index URL and exits 1 on a broken target.
The command reports the number of indexed documents in the current export.
CSS, JavaScript and the search index share a content version, so a rebuild
that changes content refreshes those cached files without a hard reload.

Start a local web server. The search index loads through `fetch`, and browsers
block that request on `file://` pages, so use a server instead of opening the
HTML file directly.

```bash
python brain.py serve --port 8000
```

On Windows, if `python` opens the Microsoft Store, use the `py` launcher:

```powershell
py -3 brain.py serve --port 8000
```

Open <http://127.0.0.1:8000/>. Keep the terminal open while you read the site
and press `Ctrl+C` to stop the server. The `dist/` directory is ignored by Git.

## CLI reference

| Command | Result |
|---|---|
| `search <terms>` | Search every section: notes, payloads, scripts, defensive catalog, docs and writeups |
| `search <section> <terms>` | Scope the search to one or more sections |
| `search --json <terms>` | Structured results: section, path, line and text |
| `find <terms>` | Alias for `search` across every section |
| `search <terms> -C N` | Search with N context lines (`-A`/`-B` for one side only) |
| `cmd <terms>` | Search fenced command blocks only |
| `<topic> [keyword]` | Search one phase scope such as `recon`, `privesc` or `web` |
| `topics` | List every phase scope |
| `tool`, `technique`, `exploit`, `payload`, `playbook`, `script`, `writeup` | Open one note, or list the section when no name is given |
| `list [section\|all]` | List the files in a section |
| `used-on <machine>` | Notes tagged with one machine |
| `backrefs <note>` | Writeups that link to a note |
| `orphans [--json] [--section X]` | Notes that no Markdown file links to (README indexes excluded) |
| `machine <name> [--json]` | Notes, writeup and scripts used on one machine (`--list` for all; `--list --json` for structured rows) |
| `coverage [--json] [--missing]` | Offensive families against the defensive catalog |
| `path [name] [--json]` | Curated study route: `oscp`, `cpts`, `web` or `ad` |
| `cve <CVE-ID> [--json]` | Every note, writeup and command that cites a CVE |
| `cwe <CWE-ID> [--json]` | Every note that cites a CWE |
| `code <language> <terms>` | Search extracted scripts by language |
| `scripts check [--json]` | Syntax-check extracts using the parsers found on PATH. On Windows, put Git Bash ahead of the WSL launcher. |
| `export [--out DIR] [--clean] [--check]` | Build the HTML edition; clean old output and verify generated links |
| `serve [--out DIR] [--port N]` | Preview an existing export on the loopback interface (defaults to `dist/brain` and port 8000) |
| `new writeup <path>` | Scaffold a Ra-style lab or web writeup |
| `lint <file\|--all> [--json]` | Validate report blocks, fences, links and `Used on` |
| `check [--json]` | Validate relative links, catalog notes and report headers |
| `completion <shell>` | Print completion for bash, zsh or PowerShell |
| `stats [--json]` | File counts for every section, the file total, topics and tracked machines |
| `open <path>` | Print or open a note with `$EDITOR` |
| `defense search\|show\|rules\|advisory\|audit\|check` | Defensive catalog commands |
| `guide` | Worked examples for both halves |

`new writeup` accepts `--platform`, `--difficulty`, `--status`
(`Documented` or `Limited detail`), `--title` and
`--template auto|lab|web`.

Names resolve across spaces, hyphens, underscores and case, so
`brain tool "blood hound"` finds the BloodHound notes. When a name matches
more than one note, `brain` lists every candidate with its section, path and
title. Use `brain open <path>` to read one. The `--json` form returns the same
candidates. A misspelled name prints a `Did you mean:` suggestion built from the
nearest note names.

### Shell completion

```bash
eval "$(brain completion bash)"        # add to ~/.bashrc
eval "$(brain completion zsh)"         # add to ~/.zshrc
```

```powershell
brain completion powershell | Out-String | Invoke-Expression   # add to $PROFILE
```

Completion covers commands, the ten sections, the topic scopes and the note
names in every section.

## Project layout

| Path | Purpose |
|---|---|
| `offensive/writeups/` | Original case material and English report blocks |
| `offensive/scripts/` | Categorized source inventory and verbatim standalone extracts |
| `offensive/tools/` | Tool references grouped by domain |
| `offensive/techniques/` | Offensive technique notes grouped by subject |
| `offensive/exploits/` | Vulnerability and exploit walkthroughs |
| `offensive/payloads/` | Payload references by type |
| `offensive/privesc/` | Linux and Windows privilege-escalation references |
| `offensive/playbooks/` | Phase workflows for an engagement |
| `defensive/techniques/` | Defensive observations and mitigations |
| `defensive/tools/` | Tool references and evidence review workflows |
| `defensive/playbooks/` | Repeatable review and remediation procedures |
| `docs/` | Maintenance guide, coverage notes and advisory design |
| `brain_core/` | CLI, catalog, writeup audit and advisory cache |
| `tests/` | Regression tests for ranking, metadata and CLI behavior |

## Reading the counts

The CLI counts source files by section. The web reader also includes
script inventory pages and root guides. The curated defensive catalog
counts tagged notes separately from the rule library. In `machine --list`,
`notes` counts distinct files and `mentions` counts recorded references.
In `coverage --json`, `controls` contains all explicit links and `control`
retains the first linked ID or the best inferred candidate. A link records
a citation. Verifying effectiveness requires a separate control review.

## Coverage snapshot

Counts from `brain stats` over this checkout on 10 December 2026: 87 tools, 107
exploits, 39 privilege-escalation notes, 44 techniques, 16 playbooks, 22
payloads, 41 scripts, 30 defensive catalog notes and 110 writeups. Run the
command to refresh them.

## Maintaining the repository

Use `Ra.md` from TryHackMe as the report presentation reference. Follow the
[file conventions](CONVENTIONS.md) when updating writeups or catalog notes.
The [maintenance guide](docs/defense-cli-plan.md) records review status,
architecture and the verification workflow.
The [product roadmap](docs/product-roadmap.md) lists the next reader, search
and release improvements with acceptance checks for each.

```bash
python brain.py check
python brain.py check --editorial --json
python brain.py defense check
python brain.py lint --all
python brain.py scripts check
python -m unittest discover -s tests
```

`brain new writeup` uses the Ra-style lab layout for network labs. For
PortSwigger it writes a web layout with application mapping, request and
response evidence, exploitation and lab completion. It does not add port scans
or fuzzing to web labs. Use `--template lab` or `--template web` to override the
automatic choice.

The [Breach & Bastion CLI workflow](.github/workflows/brain.yml) runs these checks on
Python 3.11, 3.12 and 3.13 across Ubuntu and Windows, plus a
`bash brain guide` smoke on Linux. The Ubuntu job for Python 3.13 also builds
the full HTML edition and checks its generated links and search-index URLs.

`brain check` adds relative-link validation to the catalog and report checks.
Use `brain check --editorial` to review repeated titles and unlinked notes.
Run `brain orphans` to find reference notes that no writeup, note or script
links to; it ignores section `README.md` indexes.

Use the machine and coverage indexes to plan an engagement or review gaps:

```bash
bash brain machine Silentium           # every note and the writeup for one box
bash brain machine --list              # machines and their note counts
bash brain coverage --missing          # offensive families without a control
bash brain cve CVE-2014-6287           # notes, writeups and commands for a CVE
bash brain cwe CWE-434                 # every note that cites a CWE
bash brain orphans --section techniques  # unlinked technique notes
bash brain code python requests        # search only Python extracts
bash brain scripts check               # syntax-check the extracted scripts
bash brain path oscp                   # ordered study route across the notes
bash brain export --out dist/brain     # static site with client-side search
bash brain new writeup TRY/Medium/NewBox --difficulty Medium
bash brain new writeup PortSwigger/Web/NewLab --template web
bash brain lint offensive/writeups/TRY/Medium/NewBox.md
bash brain lint --all                  # CI: every writeup report
```
