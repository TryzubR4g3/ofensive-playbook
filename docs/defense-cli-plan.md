# Writeup review and CLI maintenance

## Library checks

`brain_core/inventory.py` handles file discovery and decoding.
`brain_core/library.py` extracts declared metadata and connects citations.
`brain_core/export.py` builds and verifies the static edition. Rendering
lives in `web_markdown.py` and `web_pages.py`. Browser behavior and styles
live under `brain_core/web/`.

Use `python brain.py check --editorial --json` to locate duplicate titles
and notes without incoming references. Review each finding in context.
The [product roadmap](product-roadmap.md) lists reader checks. Validate
[detection rules](../defensive/rules/README.md) independently of the
catalog. The optional test engines are installed in the Linux CI job.

## Detection tests

The **Breach & Bastion CLI** workflow checks the
[HTB and TryHackMe signals](../defensive/rules/host-cases.md) and existing
policies in its Linux detection job.

- `tests/validate_network.py` writes inert, bodyless HTTP exchanges to a
  local capture. Snort and Suricata read the same file. Compare the exact
  source port and SID pairs, including the login threshold. The separate
  Suricata simulation requires a blocked verdict for each expected drop.
  No packets are sent to a live interface.
- `tests/validate_rules.py` routes synthetic records by log source and
  runs the SQL produced by the pySigma SQLite backend in memory. The YARA
  CLI scans each temporary fragment. The observed sets must match the
  fixture labels, including controls that should produce no alerts.

The GitHub Actions workflow **Test SIEM policies** runs in disposable
Linux jobs. It uses synthetic records only. Review the
[application audit contract](../defensive/rules/application-audit.md) before changing
the fields. Update the expected IDs and controls in the shared test
fixtures when adding a detection. A positive must identify the expected
rule. Every control must reach the engine without matching a local rule.

- Wazuh uses an offline manager with the shipped XML policies. Compare
  the manager archive and the local alert IDs to check both decoding
  and rule selection. The harness submits synthetic Windows agent
  envelopes and JSON audit records. It never starts a Windows agent.
- The Elastic job creates a private Compose network with no published
  ports and per-run credentials. Logstash receives JSON lines. The test
  checks every Elasticsearch document ID, imports the disabled NDJSON
  through Kibana and enables the rules only in the temporary space.
  Compare alert ancestor IDs and rule IDs to the expected pairs. The
  Compose project and its volumes are removed on exit.

The tests do not establish production coverage. Check field mappings,
time skew, ingestion latency and any active response configuration on
the intended staging system before releasing a policy.

## Writeup format

Use [Ra](../offensive/writeups/TRY/Hard/Ra.md) as the presentation reference and the
[report block template](../CONVENTIONS.md#writeup-report-blocks) for the
metadata the CLI validates. Review and format each writeup by hand. Keep
the original lab record visible below the report block and link reusable
defensive checks and mitigations to catalog notes.

## Review snapshot

On 14 December 2026, `brain defense audit` validated all 110 report blocks.
Eight writeups had `Limited detail` status. Of the 23 PortSwigger reports,
21 were `Documented` and two had `Limited detail` status. The password
change lab now records the successful sign-in and lab completion.

An earlier link review recorded eight unresolved relative references in Silentium (1), Checkpoint (2), res (2), VulnNet Internal (1) and Marketplace (2). The current audit reports no unresolved legacy links; the report headers provide the current defensive references. Run `brain defense audit --json` for current counts and paths.

### PortSwigger coverage

| Case topic | Catalog note | Review focus |
|---|---|---|
| Mass assignment in cart updates | [API mass assignment](../defensive/techniques/api-mass-assignment.md) | Property write permissions, server-owned discounts and persisted totals |
| Interactive API documentation | [Function authorization](../defensive/techniques/api-function-authorization.md) | Server-side permissions for each operation |
| Undocumented API operation | [API inventory](../defensive/techniques/api-inventory.md) | Align routes, methods and versions with the contract |
| Server-side parameter pollution in account recovery | [Parameter boundaries](../defensive/techniques/api-parameter-pollution.md) | Typed serialization, declared cardinality and reset credential delivery |
| Server-side parameter pollution in a REST URL | [Parameter boundaries](../defensive/techniques/api-parameter-pollution.md) and [API inventory](../defensive/techniques/api-inventory.md) | Canonical route validation, field permissions across versions and public error schemas |
| SQL injection in a product category filter | [Input and interpreter boundaries](../defensive/techniques/input-boundaries.md) | Parameterized queries and server-side product visibility |
| SQL injection in the login flow | [SQL injection in login queries](../defensive/techniques/sql-login-query.md) | Bound account lookup, credential verification and session issuance |
| Username enumeration via login response text or timing | [Attack analysis](../offensive/techniques/creds/login-response-discrepancies.md) and [defensive controls](../defensive/techniques/username-enumeration.md) | Account existence disclosure, exact error text, and timing comparisons |
| Login throttling and account lockout | [Attack analysis](../offensive/techniques/creds/login-throttling-failures.md) and [defensive controls](../defensive/techniques/login-throttling.md) | Trusted client identity, counter isolation, and consistent lockout responses |
| Second-factor bypass after the password step | [Attack analysis](../offensive/techniques/creds/2fa-step-bypass.md) and [defensive controls](../defensive/techniques/web-access-control.md) | Server-side second-factor state and account binding |
| Four-digit 2FA code brute force | [Attack analysis](../offensive/techniques/creds/2fa-step-bypass.md) and [defensive controls](../defensive/techniques/login-throttling.md) | Code entropy, attempt limits and partial-session handling |
| Password reset token replay with a client-supplied username | [Attack analysis](../offensive/techniques/creds/password-reset-flaws.md) and [defensive controls](../defensive/techniques/web-access-control.md) | Token-to-account binding, single-use expiry and uniform responses |
| Password reset poisoning through a forwarding header | [Attack analysis](../offensive/techniques/creds/password-reset-flaws.md) and [defensive controls](../defensive/techniques/web-access-control.md) | Canonical link host, trusted proxy header handling and token lifetime |
| [Password change brute force](../offensive/writeups/PortSwigger/Authentication-vulnerabilities/Password-brute-force-via-password-change.md) | [Account binding](../offensive/techniques/creds/password-reset-flaws.md), [controls](../defensive/techniques/login-throttling.md#password-change-controls), [regression checks](../defensive/playbooks/login-query-review.md#review-password-changes) and [Caido evidence review](../defensive/tools/caido-http-history.md) | Verify session ownership, failure handling and throttling. Distinguish account access from a password update. |
| Stay-logged-in cookie brute force | [Web authorization and account recovery](../defensive/techniques/web-access-control.md) and [credential exposure prevention](../defensive/techniques/secret-handling.md) | Opaque server-side session tokens, password-derived cookie risk and rate limits |
| Offline password cracking through XSS | [Input and interpreter boundaries](../defensive/techniques/input-boundaries.md) and [credential exposure prevention](../defensive/techniques/secret-handling.md) | Context-aware output encoding, `HttpOnly` cookies and cookie contents |
| File upload validation | [Upload validation and isolation](../defensive/techniques/file-upload.md) | File validation and storage outside executable paths |
| Excessive agency in LLM tools | [LLM tool authorization](../defensive/techniques/llm-tool-authorization.md) | Least-privilege service identities, downstream authorization, and audit correlation |
| OS command injection through an LLM-connected API | [Input and interpreter boundaries](../defensive/techniques/input-boundaries.md) | Structured service calls, process isolation, and downstream evidence |
| Indirect prompt injection in product reviews | [Indirect prompt injection](../defensive/techniques/llm-indirect-prompt-injection.md) | External content provenance and authorization for account mutations |

The audit reports source status and coverage for the writeups present in each
checkout. Each case guides the reader through the evidence and states the
result directly.

## Source code inventory

The inventory covers 110 writeups and 1,601 fenced blocks. The 9 December 2026
extraction pass copied 41 standalone programs into 13 categories under
[`offensive/scripts/`](../offensive/scripts/README.md), using the extension of the language that
executes the code. The three newer authentication reports contain request
captures and commands, so they add no standalone program. Command sequences,
request captures, decompiler output and source fragments stay in their writeup
and are listed in the category tables.
Each extract is a verbatim copy of the recorded block; where the author recorded
a program inside a shell wrapper, the file holds the program and the table names
the wrapper.

## CLI architecture

| Module | Responsibility |
|---|---|
| `brain.py` | Python entry point shared by both shell workflows |
| `brain_core/cli.py` | Dispatch, argument parsing, exit codes and output |
| `brain_core/catalog.py` | Read, validate and rank defensive Markdown notes |
| `brain_core/aliases.py` | Normalize note names and generate close matches |
| `brain_core/completion.py` | Generate bash, zsh and PowerShell completion |
| `brain_core/links.py` | Collect relative links and build the orphan index |
| `brain_core/markdown.py` | Read relative Markdown links outside fenced blocks |
| `brain_core/audit.py` | Validate writeup metadata and report source links |
| `brain_core/advisories.py` | Fetch and cache public remediation metadata |
| `brain_core/terminal.py` | Terminal encoding and the existing color options |
| `brain_core/machines.py` | Group notes, headings and writeups by `Used on:` machine |
| `brain_core/coverage.py` | Compare offensive families with defensive catalog notes |
| `brain_core/identifiers.py` | Index CVE/CWE references and add `ids:` metadata |
| `brain_core/scripts.py` | Syntax-check the extracted scripts with local tools |
| `brain_core/export.py` | Render the HTML edition with sidebar search, heading anchors, labelled code blocks and source viewers |
| `brain_core/writeups.py` | Scaffold report blocks and lint writeup structure |
| `brain_core/legacy.py`, `brain_core/legacy_topics.py` | Unified search over every section, note and script display, topic scopes and back-references |

The [catalog note format](../CONVENTIONS.md#defensive-catalog-notes) describes
the inputs to the catalog loader. The audit walks `offensive/writeups/` recursively
and groups results by the first directory under that root.

The unified index reads `offensive/tools/`, `offensive/techniques/`, `offensive/exploits/`, `offensive/payloads/`,
`offensive/privesc/`, `offensive/playbooks/`, `offensive/scripts/`, `defensive/`, `docs/` and `offensive/writeups/`. For
`offensive/scripts/` it indexes Markdown plus the native code extensions and skips the
category `README.md` files, so counts and search hits refer to code. The writeup
index walks the whole `offensive/writeups/` tree, which covers every platform directory
without maintaining a list of difficulties.

A query is split into whitespace-separated terms and a line matches only when
every term appears in it. Results are grouped per file, ranked by file-name
match, exact phrase and match density, and each header carries a coloured
section badge. `--json` returns the same data as structured records. Section
names before the query scope the search and can be repeated.

Back-references are derived with a single token pass over `offensive/writeups/` rather
than comparing every note name against every line.

`brain machine` groups the `Used on:` lines with their file, line and heading,
and adds the writeup whose filename matches the machine. `brain coverage`
compares each directory under `offensive/exploits/` and `offensive/techniques/` with the defensive
catalog: a direct link marks the family `covered`, shared tags mark it
`inferred`, and no overlap marks it `missing`. `brain cve` and `brain cwe`
index identifiers across every section, and `brain scripts check` runs the
available Python, Bash, Node and PHP syntax checkers.
`brain export` writes `dist/brain` with a page per
Markdown note, script and plain-text document, plus the browser search index.
`brain serve` previews that export on localhost. `brain new` and
`brain lint` scaffold and validate writeup report blocks. The linter reports
report-block and link failures as errors and unlabeled fences or malformed
`Used on:` lines as warnings, so `brain lint --all` can gate CI while the
warning backlog is fixed.

## Command reference

Run every example from the repository root. The README lists the search and
note commands; this table covers the maintenance and audit commands.

| Command | Flags | Tested example |
|---|---|---|
| `stats` | `--json` | `python brain.py stats --json` |
| `check` | `--json` | `python brain.py check --json` |
| `new writeup` | `--platform`, `--difficulty`, `--status`, `--title`, `--template auto\|lab\|web` | `python brain.py new writeup TRY/Medium/Box --difficulty Medium` |
| `lint` | `<file>` or `--all`, `--json` | `python brain.py lint --all --json` |
| `export` | `--out DIR`, `--clean`, `--check` | `python brain.py export --out dist/brain --clean --check` |
| `completion` | `bash`, `zsh`, `powershell` | `python brain.py completion zsh` |
| `scripts check` | `--json` | `python brain.py scripts check --json` |
| `machine` | `<name>`, `--json`, `--list`, `--list --json` | `python brain.py machine Silentium --json` |
| `coverage` | `--json`, `--missing` | `python brain.py coverage --missing` |
| `cve` | `<CVE-ID>`, `--json` | `python brain.py cve CVE-2014-6287` |
| `cwe` | `<CWE-ID\|number>`, `--json` | `python brain.py cwe 434 --json` |
| `orphans` | `--json`, `--section SECTION` | `python brain.py orphans --section techniques` |
| `code` | `<language> <terms>` | `python brain.py code python requests` |
| `defense search` | `--type`, `--limit`, `--json` | `python brain.py defense search CWE-434 --type technique --limit 5` |

Usage errors exit 2. `check`, `lint`, `defense check`, `scripts check` and
`export --check` exit 1 on validation failures. `search`, `code`, `cve` and
`cwe` exit 1 when they find no match, and `machine` and `path` exit 1 for an
unknown name.

## Advisory data and cache

The default advisory view reads local data. Use `--refresh` to query public
sources. NVD version criteria may depend on additional applicability
conditions. CISA KEV dates are reported when supplied by NVD. A first patched
package version is shown when a reviewed GitHub advisory supplies it. Each
source has an independent cache entry and retrieval timestamp. [NVD CVE API](https://nvd.nist.gov/developers/vulnerabilities) · [GitHub global advisory API](https://docs.github.com/en/rest/security-advisories/global-advisories)

Cache files live in `%LOCALAPPDATA%\brain-defense` on Windows when
`LOCALAPPDATA` is available and `$XDG_CACHE_HOME/brain-defense` when an XDG
cache directory is configured on other systems. The fallback is
`~/.cache/brain-defense`. Set `BRAIN_CACHE_DIR` to choose a directory.

## Verification workflow

Run the checks from the repository root. They mirror the CI steps, so a green
local run should match a green workflow.

```bash
python brain.py check
python brain.py defense check
python brain.py lint --all
python brain.py scripts check
python -m unittest discover -s tests
bash brain guide
```

`brain check` fails on broken relative links or invalid catalog/report headers.
`brain lint --all` exits 1 only for structural errors and reports existing
unlabeled fences and malformed `Used on:` lines as warnings. `brain scripts
check` runs the available Python, Bash, Node and PHP syntax checkers. The
launcher smoke confirms that `brain guide` still starts through Bash.

The [Breach & Bastion CLI workflow](../.github/workflows/brain.yml) runs the same checks
on Python 3.11, 3.12 and 3.13 for Ubuntu and Windows, with `fail-fast: false`
so every matrix cell reports, plus a Linux-only `bash brain guide` smoke.

When working on PortSwigger files, compare the local audit with Git's file
status before reporting completion.

```bash
git status --short --untracked-files=all -- offensive/writeups/PortSwigger/
git ls-files -- offensive/writeups/PortSwigger/
```

Use `defense audit` to review documented evidence gaps and historical links.
Review the rendered writeup and its diff after editing. `defense check`
validates catalog links and report metadata. The regression suite covers keyword
ranking, reference queries, advisory caching, writeup scaffolding, export and
CLI behavior.
