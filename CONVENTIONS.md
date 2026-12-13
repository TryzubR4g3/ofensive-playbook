# File Format Conventions

Follow the repository workflow and use this document for file formats. Write
repository prose in English and keep original writeup evidence intact. Use [Ra](offensive/writeups/TRY/Hard/Ra.md) as the presentation reference.

## Application code

Follow PEP 8 for Python. Keep command parsing, filesystem access, Markdown
rendering and browser interactions in modules with clear responsibilities.
Use descriptive names and document public interfaces in English. Explain
non-obvious decisions beside the code, particularly where rendering must
preserve the original text. Run style checks on changed Python files and
exercise the affected behavior through its normal entry point.

## Writeup report blocks

Read the complete case and its evidence before editing. Check the surrounding
requests, responses and observations for context. Preserve clear original
headings. Use a step heading for the purpose of a section and a result heading
for an observed outcome. For example, `Let's map the surface` introduces an
exploration step, and `The API returned a password reset token` names a result.

Put the report block below the existing H1. Add the platform label and the
difficulty when it is known. Use the exact source status `Documented` or
`Limited detail`. Use a teaching tone for steps and state observations and
completed outcomes directly, as specified by the repository preservation rules.
Keep the complete lab record visible below the report block. Apply these
conventions by hand after reading the individual case.

```markdown
<!-- brain:report -->
- **Platform** Lab provider
- **Difficulty** Medium
- **Source status** Documented

## Report overview

State the case context and the controls under review.

## Defensive takeaways

- Identify a control or evidence to verify.

## Defensive references

- [Relevant catalog note](../../../defensive/techniques/example.md)

<!-- /brain:report -->

Original writeup in visible Markdown, with its own headings, evidence and code.
```

Resolve the link relative to the writeup's directory. Include at least one
existing note from the defensive catalog. Keep the lab sequence and all
substantive details visible. When copyediting is requested, correct the
English in the existing prose and keep code, output and quotations verbatim.
Link the relevant offensive analysis under `offensive/techniques/` from the visible lab
record. Explain what the evidence revealed, why it mattered, and what outcome
the case reached.

## Writeup scaffold and lint

Create a new case from the repository root so the report block starts valid:

```bash
python brain.py new writeup TRY/Medium/NewBox --platform TryHackMe --difficulty Medium
```

The command writes `offensive/writeups/TRY/Medium/NewBox.md` with the H1, the report
block, the required sections and one existing defensive reference. Network labs
use the Ra-style layout: metadata, attack-chain overview, table of contents and
numbered reconnaissance, enumeration, access, escalation, objective, takeaways
and related-notes sections. PortSwigger labs use the web layout: application
mapping, request and response observations, exploitation and lab completion,
with no port scan or content-discovery sweep. Use `--template lab` or
`--template web` to override the automatic choice. Replace the placeholders
with the lab record.

Validate the result with:

```bash
python brain.py lint offensive/writeups/TRY/Medium/NewBox.md
python brain.py lint --all
```

Errors cover the report block, missing relative links and defensive references
outside the catalog. Warnings cover unlabeled fenced blocks and `Used on:` lines
that do not contain bold machine names only; fix warnings when editing the
file. `lint --all` exits 1 only for errors, so it can run in CI while the
existing warning backlog is reviewed.

## CVE and CWE identifiers

When a note cites a vulnerability identifier, add an `ids` comment directly
below the H1 so the metadata is explicit:

```markdown
# Example RCE (CVE-2021-44228)

<!-- ids: CVE-2021-44228, CWE-502 -->

Used on: **Example**
```

Use uppercase identifiers and one comma-separated line. `brain cve` and
`brain cwe` index the whole repository, including writeups and defensive
notes; the comment keeps the primary identifiers visible beside the title.

## Relative links

Resolve every relative Markdown link against the directory of the file that
contains it. Count the `../` segments from that file, not from the repository
root or from another note. Keep link targets inside the repository; use a full
URL for external material. A link inside a fenced code block is sample text and
is not validated.

Run the checker after adding, moving or renaming a file:

```bash
python brain.py check
# or: bash brain check
```

The checker reports `path:line  target` for every missing relative target and
exits 1 when anything fails. It also runs the catalog and writeup-report
validation, so one command covers links, notes and report headers. After an
export, `brain export --check` runs the same check over the generated HTML
links and search index; `--clean` removes stale output first.

Use `brain orphans` to list reference notes with no inbound link. Section
`README.md` indexes do not count as inbound links; a note should be reachable
from a writeup or from a related note.

## Defensive catalog notes

Place each note in `defensive/techniques/`, `defensive/tools/` or
`defensive/playbooks/`. Use a globally unique kebab-case filename so the
CLI can resolve the same ID through `defense show`. Start with a single H1,
a comma-separated `<!-- tags: ... -->` comment and a summary paragraph.
Separate the three with blank lines.

Use English tags for names, abbreviations and applicable CWE or OWASP
identifiers. Describe evidence and mitigations or review checks in the
body. Put sources and related notes under `## References`. Relative links
from these notes point to other defensive catalog files.

Run `python brain.py defense check` to validate reports and catalog notes.
See the [maintenance guide](docs/defense-cli-plan.md) for audit and testing examples.

---

## Existing reference note formats

The following sections cover the top-level reference directories.

## 1 — Tool Notes (`offensive/tools/`)

### Structure (strict order)

````markdown
# toolname

<One paragraph: what the tool is, what it does, when to reach for it.
Always first — never buried mid-file.>

---

## Commands Used

### <Verb phrase describing the goal>
```bash
<command>
```
Used on: **Machine1**, **Machine2**

- `-flag` — why this flag matters (omit obvious ones like `-v` for verbose)
- `--option VALUE` — what the value controls

### <Another goal-oriented heading>
...

## Related
- [exploit-name.md](../../offensive/exploits/path/exploit-name.md) — one-line context
- [technique-name.md](../../offensive/techniques/path/name.md) — one-line context
````

### Rules

**Subsection headers (`###`) describe the technique or goal, never the machine.**

| ❌ Bad (machine-named) | ✅ Good (goal-named) |
|------------------------|----------------------|
| `### Wreath Commands` | `### Pivot through SOCKS proxy` |
| `### Decryptify Commands` | `### Fetch and POST API invite token` |
| `### Kobold / CCTV — full TCP` | `### Full TCP scan with scripts (no two-phase)` |

Legacy `## Machine Commands` sections at `##` level must be migrated: fold their
commands into properly named `###` subsections under `## Commands Used`.

**`Used on:` placement and format — strict:**

````markdown
### Port forwarding to expose a bound-localhost service
```bash
ssh -L 8080:127.0.0.1:3001 user@TARGET
```
Used on: **Silentium**, **CCTV**

- `-L [local_port]:[remote_host]:[remote_port]` — bind local port to a remote-side socket
````

- `Used on:` is always on the line immediately after the closing ` ``` `
- No dash, no inline text, no extra words after the last `**`
- If there is a context sentence, it goes on a new line below `Used on:`:

```markdown
Used on: **Team**

Dale's private key was readable via the `sshd_config` LFI — classic key-reuse pattern.
```

- `Used on:` with a dash (`Used on: **X** - text`) is **wrong** — breaks the stats regex
- `Used on:` inside a code block as a comment is **wrong**

**Flag annotations:**
- Bullet list after `Used on:`, before the next `###`
- Only annotate non-obvious flags — skip `-v`, `-h`, `-o outfile` etc.
- Keep annotations to one line each

**One section, one header:**
- Only one `## Commands Used` per file — no separate `## Recon Commands` / `## Exploit Commands`
- Group related commands under one `###` subsection, not multiple `##` sections

**`## Related` is mandatory** when the tool appears in an exploit or technique note.
Link to those notes with a one-line description of the relationship.

---

## 2 — Exploit Notes (`offensive/exploits/`)

### Structure (strict order)

````markdown
# Exploit Title — Short Noun Phrase

Used on: **Machine1**, **Machine2**

<One paragraph: what the vulnerability is, why it works, what the impact is.>

## Prerequisites
- <access level, version range, reachability condition>

## How It Works
<Mechanism. Prose. No commands here — save those for Steps.>

## Steps

### 1. <First goal>
```bash
<command>
```
<One-line annotation of what to look for in the output.>

### 2. <Next goal>
...

## Variants
| Situation | Adjustment |
|-----------|------------|
| <condition> | <what changes> |

## How to Recognize It
- <recon signal — nmap banner, HTTP header, response pattern>
- <another indicator>

## Defensive Note
<One short paragraph — optional but encouraged.>

## Related
- [tool.md](../../offensive/tools/path/tool.md)
- [technique.md](../../offensive/techniques/path/technique.md)
- [other-exploit.md](../path/other-exploit.md) — when to chain
````

### Rules

- `Used on:` always on line 3 (after title blank line). Format: `Used on: **Machine**`
- Never `**Used on:**` (bold key) — only the value is bold
- Multiple machines: `Used on: **Machine1**, **Machine2**` on one line
- `## How to Recognize It` is what makes an exploit findable during recon —
  include every signal you'd see before you knew the vuln existed (nmap output,
  HTTP titles, response patterns, error strings)
- Do not duplicate commands already in a `offensive/tools/` note — link to it instead
- Step headers are numbered and goal-named: `### 3. Obtain a shell as www-data`

---

## 3 — Technique Notes (`offensive/techniques/`)

Techniques are **theory and methodology** — not command references.
Commands live in `offensive/tools/`. A technique file answers "what is this and when do I use it";
a tool file answers "what exact flag did I use".

### Structure (strict order)

````markdown
# Technique Name

Used on: **Machine** ← only if learned/applied on a specific machine; omit for pure theory

<What the technique/vulnerability class is — one paragraph.>

## When to Use
- <observable condition that makes this technique applicable>
- <recon signal that suggests this path>
- <application behaviour that hints at this vuln>

## Prerequisites
- <access level needed>
- <environment condition>

## How It Works
<Mechanism explanation. Diagrams or ASCII flows welcome.>

## Payload / Steps
<Minimal representative payload or flow. Not a full command reference —
link to offensive/tools/ for that. One or two code blocks maximum.>

```sql
-- representative payload only
SELECT * FROM users WHERE id=1 UNION SELECT null,username,password FROM users--
```

See [sqlmap.md](../../offensive/tools/web/sqlmap.md) for the full command reference.

## Variants
| Variant | When | Notes |
|---------|------|-------|
| Boolean-based | Error output hidden | Slower, needs true/false delta |
| Time-based | Totally blind | Use `SLEEP()` / `WAITFOR DELAY` |

## Defensive Note
<Mitigation — short, one paragraph.>

## Related
- [tool.md](../../offensive/tools/path/tool.md) — tool used to exploit this
- [exploit.md](../../offensive/exploits/path/exploit.md) — real instance of this technique
````

### Rules

- `## When to Use` is **mandatory** — this is what `./brain sqli blind` surfaces.
  Write it as a list of observable signals, not a definition. Bad: "Use when the app
  has SQLi". Good: "Login form returns generic error but responds differently with
  `' AND 1=1--` vs `' AND 1=2--`".
- No full command references — one minimal representative snippet max, then link to `offensive/tools/`
- `Used on:` at file level only; no `Used on:` inside `## Steps`
- `## How to Recognize It` is for exploits, not techniques. Techniques use `## When to Use`.

---

## 4 — Naming Conventions

### Tool files
- Lowercase, single word or hyphenated: `nmap.md`, `netexec.md`, `burp-suite.md`
- Match the actual binary name where possible

### Exploit files
- kebab-case, descriptive: `werkzeug-debug-rce.md`, `nfs-uid-hijack.md`
- Pattern: `<target/context>-<what>-<method>.md`
- Never name after the machine: ~~`bookstore-exploit.md`~~

### Technique files
- **kebab-case only** — no CamelCase, no Mixed-Case
- Descriptive noun phrase: `blind-sql-injection.md`, `time-based-sqli.md`

After a rename, check relative links and any existing topic entry in
`brain_core/legacy_topics.py` that references the old filename.

### Playbook files
- kebab-case: `linux-post-exploitation.md`, `ad-enumeration.md`

### Writeup files
- Use the case name in the platform directory. Keep existing names when editing a report.
- Use CamelCase for new machine names such as `Kobold.md`. Use a readable slug for a new PortSwigger lab title.

---

## 5 — Searchability Checklist

Before closing a note, verify:

```
[ ] Tool: description is the first paragraph, not buried
[ ] Tool: every ### header describes a technique/goal, not a machine
[ ] Tool: Used on: immediately after ```, no dash, no trailing text on same line
[ ] Tool: flag annotations are a bullet list after Used on:, not inside the code block
[ ] Exploit: Used on: is on line 3, format is Used on: **Machine**
[ ] Exploit: ## How to Recognize It section exists with at least 2 signals
[ ] Technique: ## When to Use section exists with observable conditions
[ ] Technique: filename is kebab-case
[ ] All: ## Related section links to the other relevant files
[ ] Existing topic entries reference the current filename
```

After adding or renaming any file, run:
```bash
./brain <topic> <keyword>   # verify the file appears in results
./brain tool <toolname>     # verify tool note is found
./brain exploit <name>      # verify exploit note is found
```

---

## 6 — Quick Reference: `Used on:` Format

````markdown
# ✅ Correct — tool subsection
Used on: **Machine1**, **Machine2**

# ✅ Correct — with context on next line
Used on: **Silentium**

Key reused from container environment variable `SMTP_PASSWORD`.

# ✅ Correct — exploit file header (line 3)
Used on: **Bookstore**

# ❌ Wrong — inline dash
Used on: **Bookstore** - found the hidden parameter

# ❌ Wrong — bold key
**Used on:** **Bookstore**

# ❌ Wrong — inside code block
```bash
ssh user@target  # Used on: Internal
```
````

---

## 7 — Command Marking Convention

Every **fenced code block** containing an executable command MUST be preceded by a **platform marker** so `brain` can distinguish commands from code examples and filter by OS.

### Marker Format

Precede each fenced code block with an HTML comment marker:

````markdown
<!-- cmd: platform -->
```bash
command here
```
````

### Supported Platforms

| Platform | Use When | Examples |
|----------|----------|----------|
| `linux` | bash/sh/zsh/ansible commands | `find`, `grep`, `sudo`, `curl`, `ssh` |
| `windows` | PowerShell / cmd.exe commands | `Get-ChildItem`, `whoami`, `net user` |
| `cross-platform` | Works on Linux AND Windows | Most `curl`, `python`, `ruby` scripts |
| `docker` | Docker/container-specific | `docker run`, `docker exec`, `kubectl` |
| `sql` | Database queries | `SELECT`, `INSERT`, `MySQL`, `PostgreSQL` |
| `http` | HTTP requests / API calls | Raw HTTP packets, `curl` JSON requests |
| `python` | Python scripts | Exception: marked as `python`, not `cross-platform` |

### Examples

**Linux command:**
````markdown
<!-- cmd: linux -->
```bash
find / -name "*.sh" -exec grep -l "sudo" {} \;
```
````

**Windows command:**
````markdown
<!-- cmd: windows -->
```powershell
Get-ChildItem -Recurse -Filter *.txt | Select-String "password"
```
````

**Cross-platform script:**
````markdown
<!-- cmd: cross-platform -->
```python
import requests
response = requests.get("http://target:8080/api")
print(response.text)
```
````

**Inline code in tabular format (no marker needed):**
```markdown
| Command | Purpose |
|---------|---------|
| `nmap -sT target` | TCP connect scan |
| `sqlmap -u URL --dbs` | Enumerate databases |
```

### Rules

1. **Only mark fenced code blocks** — inline `code` in paragraphs is not marked
2. **Marker goes on the line immediately before** ` ``` `
3. **One marker per block** — if a block contains multiple languages, use the primary one
4. **No marker needed for non-code blocks** — pseudocode, SQL in tables, etc. are obvious
5. **Comments inside the block are fine** — don't mark them separately:

````markdown
<!-- cmd: linux -->
```bash
# This is a comment — still part of the bash block
find / -type f -name "*.key"
```
````

### Why This Matters

- `./brain cmd find` → finds all `find` commands across the repo (searchable)
- `./brain cmd linux find` → finds only Linux usage
- `./brain privesc cmd` → shows only actual commands in privesc topic, not prose
- Colored badges in output: `[linux]`, `[windows]`, etc. for quick visual filtering

### Searchability Checklist

Before submitting a note with commands:

```
[ ] Every fenced code block has <!-- cmd: platform --> marker
[ ] Platform is one of: linux, windows, cross-platform, docker, sql, http, python
[ ] Marker is on the line directly before ```
[ ] Inline code (in paragraphs) is NOT marked
[ ] Code in tables is NOT marked
```
