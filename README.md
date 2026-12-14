# Breach & Bastion

Search lab writeups, trace a tool or technique back to a case, and find
the controls and detection rules that go with it. Read the same library
in your terminal or in a browser.

[Hack The Box](offensive/writeups/HTB/) · [TryHackMe](offensive/writeups/TRY/) · [PortSwigger](offensive/writeups/PortSwigger/) · [All labs](offensive/writeups/) · [Detection rules](defensive/rules/README.md)

**Terminal** · [Search](#search-the-library) · [Offensive](#offensive-cli) · [CVE and CWE](#cve-and-cwe) · [Defensive](#defensive-cli) · [Detection rules](#detection-rules) · [Maintenance](#library-maintenance)

**Browser** · [Open the HTML reader](#html-reader) · [Search filters](#browser-search) · [Read and download](#read-and-download) · [Bookmarks and notes](#my-library)

## Search the library

Run the examples from the project folder with Python 3.11 or later.
The CLI uses the standard library. In Bash, you can replace `python brain.py`
with `bash brain`.

| Task | Command |
|---|---|
| Find mentions of metadata across the library | `python brain.py search metadata` |
| Search two collections at once | `python brain.py search tools techniques metadata` |
| Get file paths, line numbers and matches as JSON | `python brain.py find metadata --json` |
| Browse all files by collection | `python brain.py list all` |
| List topic shortcuts and aliases | `python brain.py topics` |
| Find ExifTool in the steganography topic | `python brain.py stego exiftool` |
| Read the glossary by name | `python brain.py doc glossary` |
| Open a repository file in your editor | `python brain.py open docs/glossary.md` |

`search` and its alias `find` match all words on the same line, in any order,
ignoring case. Add `-B 2` for two lines before each match, `-A 2` for two
after it or `-C 2` for both. `open` uses `EDITOR`, then `VISUAL`, and prints
the file in the terminal if neither is set.

Use any combination of `tools`, `techniques`, `playbooks`, `exploits`,
`payloads`, `privesc`, `scripts`, `writeups`, `defense` and `docs` after
`search`. A topic shortcut picks related files across collections for you.
Results are grouped by file. Use `--json` to get all matching lines
when the terminal shows only a preview.

## Offensive CLI

### Tools and techniques

If you know a note's name, open it with `tool` or `technique`.
Add `search` after the name to look inside just that note.

| What you want to find | Command |
|---|---|
| Every tool in the library | `python brain.py list tools` |
| The ExifTool reference | `python brain.py tool exiftool` |
| Lines about metadata in that reference | `python brain.py tool exiftool search metadata` |
| Labs that cite the ExifTool note | `python brain.py backrefs exiftool` |
| Techniques related to file uploads | `python brain.py search techniques "file upload"` |
| The note on alternate data streams | `python brain.py technique alternate-data-streams` |

### Writeups and machines

| What you want to find | Command |
|---|---|
| All lab reports | `python brain.py list writeups` |
| File upload mentions with one line of context | `python brain.py search writeups "file upload" -C 1` |
| The full Vulnversity writeup | `python brain.py writeup Vulnversity` |
| Only the lines about uploads in that lab | `python brain.py writeup Vulnversity search upload` |
| Machines and their note counts | `python brain.py machine --list` |
| The writeup, notes and scripts for one machine | `python brain.py machine Vulnversity` |
| Only notes tagged **Used on** for that machine | `python brain.py used-on Vulnversity` |

### Playbooks, scripts and other collections

Use a collection command on its own to list entries. Add a name to read
a unique match or append `--json` for matching titles and file paths.

| What you want to find | Command |
|---|---|
| All playbooks | `python brain.py list playbooks` |
| The path and title of the file transfer playbook | `python brain.py playbook file-transfers --json` |
| Vulnerability references that cite a CVE | `python brain.py search exploits CVE-2021-41773` |
| The exposed backup reference | `python brain.py exploit backup-file-exposure --json` |
| The payload index | `python brain.py payload` |
| The privilege escalation index | `python brain.py privesc` |
| All source files from the writeups | `python brain.py list scripts` |
| A PowerShell inventory script by name | `python brain.py script find-nssm-services --json` |
| Python extracts that mention JSON | `python brain.py code python json` |
| ExifTool in code blocks and marked command lines | `python brain.py cmd exiftool` |

`code` searches source files by language. Choose `python`, `bash`,
`javascript`, `php`, `powershell`, `c`, `sql` or `asp`. The
[source inventory](offensive/scripts/README.md) links each extract to its case.

## CVE and CWE

A **CVE** identifies a specific vulnerability. A **CWE** describes a kind of
weakness. Use the same ID to move from local references to defensive guidance.

| Question | Command |
|---|---|
| Which files and lines cite this CVE? | `python brain.py cve CVE-2021-41773` |
| Where can I find advisories and cached remediation details? | `python brain.py defense advisory CVE-2021-41773` |
| Which documents mention CWE-434? | `python brain.py cwe CWE-434` |
| Which controls carry that exact tag? | `python brain.py defense search --tag CWE-434` |

These lookups work offline. Add `--refresh` to `defense advisory` to fetch
public advisory data. All four commands accept `--json`.

## Defensive CLI

Use `defense search` to find ranked catalog entries. A **technique** explains
the control, a **playbook** gives you a checklist and a **tool** shows how
to examine the evidence. Pass a result's ID to `defense show`.

| Task | Command |
|---|---|
| Find controls and review procedures | `python brain.py defense search "file upload"` |
| Read the control | `python brain.py defense show file-upload` |
| Open the review checklist | `python brain.py defense show file-upload-review` |
| Find [password change controls](defensive/techniques/login-throttling.md#password-change-controls), tests and review tools | `python brain.py defense search --tag "password change"` |
| Read the [Caido HTTP history guide](defensive/tools/caido-http-history.md) | `python brain.py defense show caido-http-history` |
| Find a Wireshark workflow | `python brain.py defense search wireshark --type tool` |
| Show up to three API playbooks | `python brain.py defense search api --type playbook --limit 3` |
| Find technical notes by exact tag | `python brain.py defense search --tag CWE-915 --type technique` |
| Find the exact lines in defensive files | `python brain.py search defense "file upload"` |
| Check writeup coverage by platform | `python brain.py defense audit` |
| Compare exploit and technique families with controls | `python brain.py coverage` |
| List families with no matching control | `python brain.py coverage --missing` |

Combine `--tag`, `--type` and `--limit` to narrow a catalog search. The
default limit is 20. In `coverage`, **covered** means a note links directly
to a control. **Inferred** means the wording or CWE matches and needs review.
**Missing** means neither check found a match.

### Detection rules

`python brain.py defense rules` lists each rule's engine, ID, mode, title
and source file. Use `--id` for an exact match or search across engines
by text. Paste a query from the last column into the [HTML reader](#html-reader).
Both interfaces accept `elastic` and `elk` for Elastic Security.

| What to look for | Terminal | Browser search |
|---|---|---|
| Uploads across engines | `python brain.py defense rules upload` | `type:rule upload` |
| Snort 3 · Git metadata | `python brain.py defense rules --engine snort git` | `engine:snort git` |
| Suricata · Uploads | `python brain.py defense rules --engine suricata upload` | `engine:suricata upload` |
| Sigma · Kerberos event | `python brain.py defense rules --engine sigma 4769` | `engine:sigma 4769` |
| Wazuh · Service installation | `python brain.py defense rules --engine wazuh 4697` | `engine:wazuh 4697` |
| Elastic Security · MFA | `python brain.py defense rules --engine elk mfa` | `engine:elk mfa` |
| YARA · Uploaded images | `python brain.py defense rules --engine yara image` | `engine:yara image` |
| Rule 110221 | `python brain.py defense rules --id 110221 --json` | `type:rule 110221` |

See the [HTB and TryHackMe cases](defensive/rules/host-cases.md) or
[PortSwigger audit events](defensive/rules/application-audit.md) for the
evidence behind each signal and what to check before escalating.

## HTML reader

Build the site and check its internal links, then start the local server.

```bash
python brain.py export --check
python brain.py serve
```

Open [127.0.0.1:8000](http://127.0.0.1:8000/). The search index loads over
HTTP, so keep the server running while you read. Press **Ctrl+C** to stop it.
Run the export again after changing the Markdown.

The site lives in `dist/brain`. To change folders, pass the same `--out DIR`
to both commands. Use `serve --port 8080` if port 8000 is busy. Use
`export --clean` only with a dedicated build folder. It deletes the entire
output directory before rebuilding.

### Browser search

Press **Ctrl+K**, **Cmd+K** or `/` from any page. Pick a collection or
type from the menus, or paste a query below. The reader matches words
across a document. Use quotes to keep words together and combine filters
to narrow the results.

| Find | Type in the search bar |
|---|---|
| The ExifTool reference | `section:tools exiftool` |
| A Windows technique by phrase | `section:techniques "alternate data streams"` |
| The playbook on file transfers | `section:playbooks "file transfer"` |
| A lab that cites a specific CVE | `section:writeups CVE-2021-41773` |
| Hack The Box cases that mention metadata | `platform:"Hack The Box" metadata` |
| TryHackMe cases with incomplete records | `platform:TryHackMe status:limited-detail` |
| PortSwigger cases about uploads | `platform:"PortSwigger Web Security Academy" "file upload"` |
| Source files that mention JSON | `type:source json` |
| Techniques for a specific weakness | `type:technique CWE-915` |
| Defensive notes for an OWASP API identifier | `section:defense API3:2023` |
| Playbooks with an exact tag | `type:playbook tag:"file upload"` |
| Notes tagged with a technology | `technology:OpenAPI` |
| A defensive tool workflow | `section:defense type:tool wireshark` |
| The Caido workflow for the [PortSwigger password change lab](offensive/writeups/PortSwigger/Authentication-vulnerabilities/Password-brute-force-via-password-change.md) | `type:tool tag:"password change"` |
| Rules marked for inline blocking | `type:rule status:drop` |

Use **↑** and **↓** to select a result, **Enter** to open it and **Esc**
to close search. **Show more** loads another 25 results. Open an empty
search to revisit recent queries. The reader recognizes abbreviations
such as `mfa` and `2fa` and suggests corrections for single-word typos.

### Read and download

- **Library** shows collection sizes and writeups by platform. Jump to the
  API review, detection rules or glossary. Use **A–Z index** to browse by
  title. On small screens, **Menu** opens the sidebar.
- **Offensive** groups tools, techniques, exploits, payloads, privilege
  escalation notes, playbooks, scripts and writeups. Use the breadcrumbs
  to move up a folder and **Referenced by** to find pages that cite a note.
- **Defensive catalog** groups controls, review procedures and analysis
  tools. In **Browse detection rules**, select an engine and open a rule
  to inspect its ID, mode and preview. Follow the review guide or linked
  case evidence. **Download** saves the original policy file, which can
  contain several rules.
- **On this page** appears on documents with at least three second-level
  headings. Select a heading to share its address. Use your browser's
  **Print** command to print or save a PDF with a light background.
- **Copy** preserves the original line breaks even when long lines wrap.
  Scripts and plain text open in a numbered, read-only view with a
  **Download raw file** link.

### My library

1. Open a document and choose **My library**. Save the whole page or a
   section, give it a collection name and add a personal note. Reopen
   the same section to update the bookmark or use **Remove** to delete it.
2. Resume at the last section under **Recently viewed**. **Clear history**
   clears reading and search history while keeping bookmarks.
3. Adjust **Text size** or turn on **Focus mode**. In the toolbar, set
   **Theme** to **System**, **Light** or **Dark**.
4. Use **Export JSON** to back up bookmarks, notes and reading preferences.
   **Import JSON** merges by page and section, keeping your existing notes
   on duplicates. History stays in the browser. Back up before switching
   browsers or server ports.

## Library maintenance

| Task | Command |
|---|---|
| Count files by collection | `python brain.py stats` |
| Find tool notes without incoming links | `python brain.py orphans --section tools` |
| Create a draft from a lab template | `python brain.py new writeup TRY/Medium/ExampleLab --status "Limited detail"` |
| Check one report | `python brain.py lint offensive/writeups/TRY/Hard/Ra.md` |
| Validate all writeup formats | `python brain.py lint --all` |
| Check links, duplicate titles and unlinked notes | `python brain.py check --editorial` |
| Validate defensive notes and reports, and index rules | `python brain.py defense check` |
| Check script syntax with available parsers | `python brain.py scripts check` |
| Print Bash completion (also accepts `zsh` or `powershell`) | `python brain.py completion bash` |

For new writeups, `--template auto` selects a layout by platform. Choose
`--template lab` or `--template web` to override it. Set `--title`,
`--platform`, `--difficulty` and `--status` (`Documented` or `Limited detail`)
to fill in the report header.

For JSON output, add `--json` to `machine`, `coverage`, `defense search`,
`defense rules`, `defense audit`, `stats`, `orphans`, `lint`, `check` or
`scripts check`. To control terminal colors, place `--color=auto`,
`--color=always` or `--color=never` before the command.

Run `python brain.py --help` for the command list, `python brain.py guide`
for worked examples or `python brain.py help defense rules` for rule filters.

---

[User guide](docs/user-guide.md) · [CLI reference](docs/user-guide.md#cli-reference) · [Glossary](docs/glossary.md) · [Contributing](CONTRIBUTING.md) · [Security](SECURITY.md)
