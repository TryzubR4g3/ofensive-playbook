# Breach & Bastion

Search security lab writeups, trace a tool or technique back to a case,
and find the detection rules and controls that go with it.

[Hack The Box](offensive/writeups/HTB/) · [TryHackMe](offensive/writeups/TRY/) · [PortSwigger](offensive/writeups/PortSwigger/) · [All labs](offensive/writeups/) · [Detection rules](defensive/rules/README.md)

**CLI** · [Offensive](#offensive-cli) · [CVE and CWE](#cve-and-cwe) · [Defensive](#defensive-cli) · [Rule engines](#detection-rules) · [Study paths](#study-paths) · [Maintenance](#library-maintenance)

Run these examples from the project folder with Python 3.11 or later.
In Bash, `bash brain` also works in place of `python brain.py`.

Try `python brain.py search metadata` to search the whole library.
Add one or more collection names after `search` to narrow the results.
All search terms must appear on the same line, in any order.

## Offensive CLI

### Tools and techniques

If you know a note's name, open it with `tool` or `technique`.
Add `search` after the name to look inside just that note.

| What you want to find | Command |
|---|---|
| Every tool in the library | `python brain.py list tools` |
| Tools and techniques that mention metadata | `python brain.py search tools techniques metadata` |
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
| Machines and their note counts | `python brain.py machine --list` |
| The writeup, notes and scripts for one machine | `python brain.py machine Vulnversity` |
| Only notes tagged **Used on** for that machine | `python brain.py used-on Vulnversity` |

### Playbooks, scripts and other collections

For a named note or script, `--json` returns the matching titles and file
paths. Omit it to read a unique match in the terminal.

| What you want to find | Command |
|---|---|
| All playbooks | `python brain.py list playbooks` |
| The path and title of the file transfer playbook | `python brain.py playbook file-transfers --json` |
| The exposed backup reference | `python brain.py exploit backup-file-exposure --json` |
| The payload index | `python brain.py payload` |
| The privilege escalation index | `python brain.py privesc` |
| A PowerShell inventory script by name | `python brain.py script find-nssm-services --json` |
| Python extracts that mention JSON | `python brain.py code python json` |
| ExifTool mentions inside fenced blocks | `python brain.py cmd exiftool` |

Search any combination of `tools`, `techniques`, `playbooks`, `exploits`,
`payloads`, `privesc`, `scripts`, `writeups`, `defense` and `docs`.
`find` is an alias for `search`. Try `python brain.py find metadata --json`
for structured results.

## CVE and CWE

A **CVE** identifies a specific vulnerability. A **CWE** describes a kind of
weakness. Use the same ID to move from local references to defensive guidance.

| Question | Command |
|---|---|
| Which files and lines cite this CVE? | `python brain.py cve CVE-2021-41773` |
| Where can I find advisories and cached remediation details? | `python brain.py defense advisory CVE-2021-41773` |
| Which documents mention CWE-434? | `python brain.py cwe CWE-434` |
| Which controls carry that exact tag? | `python brain.py defense search --tag CWE-434` |

These lookups work offline. To fetch current public advisory data,
add `--refresh` to the advisory command.

## Defensive CLI

Search the catalog by topic, tag or note type. Each result includes an ID.
For example, the file upload search returns both `file-upload` for the
control and `file-upload-review` for the checklist.

| Task | Command |
|---|---|
| Find controls and review procedures | `python brain.py defense search "file upload"` |
| Read the control | `python brain.py defense show file-upload` |
| Open the review checklist | `python brain.py defense show file-upload-review` |
| Find a Wireshark workflow | `python brain.py defense search wireshark --type tool` |
| Show up to three API playbooks | `python brain.py defense search api --type playbook --limit 3` |
| Find technical notes by exact tag | `python brain.py defense search --tag CWE-915 --type technique` |
| Check writeup coverage by platform | `python brain.py defense audit` |
| Find topics missing a defensive reference | `python brain.py coverage --missing` |

### Detection rules

`python brain.py defense rules` lists the local policies. Search by text
across engines or use `--id` for one exact rule. These commands only read files.

| Signal or filter | Command |
|---|---|
| Uploads across all engines | `python brain.py defense rules upload` |
| Snort · Git metadata requests | `python brain.py defense rules --engine snort git` |
| Suricata · Upload requests | `python brain.py defense rules --engine suricata upload` |
| Sigma · Kerberos event 4769 | `python brain.py defense rules --engine sigma 4769` |
| Wazuh · Service installation event 4697 | `python brain.py defense rules --engine wazuh 4697` |
| Elastic Security · MFA decisions | `python brain.py defense rules --engine elk mfa` |
| YARA · Uploaded images | `python brain.py defense rules --engine yara image` |
| Exact rule ID with JSON output | `python brain.py defense rules --id 110221 --json` |

See the [HTB and TryHackMe cases](defensive/rules/host-cases.md) or
[PortSwigger audit events](defensive/rules/application-audit.md) for the
evidence behind each signal and what to check before escalating.

## Study paths

Choose `web`, `ad`, `oscp` or `cpts` for a reading order. Topic shortcuts
let you search a related group of notes without choosing each collection.

| Task | Command |
|---|---|
| List study paths | `python brain.py path` |
| Follow the web security reading order | `python brain.py path web` |
| List topic shortcuts | `python brain.py topics` |
| Find ExifTool references in the steganography topic | `python brain.py stego exiftool` |
| Open a file in your editor or print it in the terminal | `python brain.py open docs/glossary.md` |

## Library maintenance

| Task | Command |
|---|---|
| Count files by collection | `python brain.py stats` |
| Find tool notes without incoming links | `python brain.py orphans --section tools` |
| Create a new lab template | `python brain.py new writeup TRY/Medium/ExampleLab` |
| Validate all writeup formats | `python brain.py lint --all` |
| Check links, duplicate titles and unlinked notes | `python brain.py check --editorial` |
| Validate the defensive catalog and rule inventory | `python brain.py defense check` |
| Check script syntax with available parsers | `python brain.py scripts check` |
| Build and verify the [offline reader](docs/user-guide.md#browse-the-html-edition) | `python brain.py export --check` |
| Preview the build at [localhost](http://127.0.0.1:8000/) | `python brain.py serve` |
| Print Bash completion (also accepts `zsh` or `powershell`) | `python brain.py completion bash` |

Run `python brain.py --help` for the command list, `python brain.py guide`
for worked examples or `python brain.py help defense rules` for rule filters.

---

[User guide](docs/user-guide.md) · [CLI reference](docs/user-guide.md#cli-reference) · [Glossary](docs/glossary.md) · [Contributing](CONTRIBUTING.md) · [Security](SECURITY.md)
