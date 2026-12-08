# brain

Brain is a local security knowledge base for lab writeups, defensive techniques,
tool references and review playbooks. Use it to find a control, review the
evidence behind it or check published remediation details for a CVE.

## Quick start

Run these commands from the repository root. The CLI uses Python's standard
library. The test workflow uses Python 3.12.

**PowerShell**

```powershell
python brain.py defense search "mass assignment"
python brain.py defense audit
```

**Bash**

```bash
bash brain defense search "file upload" --type playbook
bash brain defense audit
```

The Bash launcher uses `python3` by default. Set `BRAIN_PYTHON` to the path
of your Python executable when it is installed under a different name or location.

## CLI reference

Use `python brain.py` in PowerShell or `bash brain` in Bash before the commands
in this table.

| Command | Result |
|---|---|
| `defense search "OpenAPI" --type tool --json` | Search tool notes and return structured results |
| `defense search CWE-434 --type technique --limit 5` | Find up to five technique notes by CWE, title or keyword |
| `defense show api-function-authorization` | Read the Markdown note for a search result ID |
| `defense show login-query-review` | Review login query, password verification and session checks |
| `defense advisory CVE-2021-44228` | Show official references and cached remediation details |
| `defense advisory CVE-2021-44228 --refresh --json` | Refresh public advisory data and return structured results |
| `defense audit --json` | Report coverage by platform, incomplete sources and historical link issues |
| `defense check` | Validate the catalog, writeup report blocks and their defensive references |

Search accepts multiple terms and identifiers such as `API5:2023`. It ignores
case and accents, gives title and tag matches more weight than prose, and returns
up to 20 results by default. Filters include `technique`, `tool` and
`playbook`. Search exits with 0 for matches, 1 for an empty result and 2 for a
usage or catalog read error.

Advisory refresh combines NVD version criteria and CISA KEV information with
version details from reviewed GitHub advisories. The output shows when each
source was checked. A failed refresh can fall back to that source's last cached
result. Set `BRAIN_CACHE_DIR` to override the cache directory.

## Writeups and PortSwigger coverage

Writeups live under `writeups/<platform>/`. The report block records the
platform, source status, overview, defensive takeaways and catalog references.
The lab record follows in visible Markdown. Use TryHackMe's `Ra.md` as the
presentation reference and adapt the headings to the individual case.
`Limited detail` identifies a placeholder or a writeup that stops before the
author records a lab outcome.

PortSwigger Web Security Academy material is under `writeups/PortSwigger/`.
The [PortSwigger coverage table](docs/defense-cli-plan.md#portswigger-coverage)
maps case topics to catalog notes for authentication, API access control,
SQL injection, file upload isolation, and LLM tool and content security. Run
`defense audit` for the writeups available in your checkout.

The authentication labs cover username enumeration through response text and
response timing, account lockout and shared IP throttling. They link to
[attack analysis of login response discrepancies](techniques/creds/login-response-discrepancies.md),
[attack analysis of login throttling failures](techniques/creds/login-throttling-failures.md),
[defensive login failure checks](defense/playbooks/login-query-review.md#compare-login-failure-responses)
and [throttling and trusted client identity](defense/techniques/login-throttling.md).

The [API security review](defense/playbooks/api-security-review.md#checks)
includes checks for downstream parameters, internal REST routes, recovery
credential delivery and server-owned prices and discounts.

The [LLM tool and content security review](defense/playbooks/llm-integration-review.md)
covers downstream authorization, tool privileges, retrieved content, and
audit evidence.

## Scripts

The [source code inventory](scripts/README.md) groups the code recorded in the
writeups into 13 categories, from login testing and SQL extraction to
web shells, reverse shells, memory corruption and host privilege. Each standalone
extract is a verbatim copy in its native extension (`.py`, `.js`, `.php`, `.ps1`,
`.sh`, `.c`, `.sql`, `.asp`), and every category table names the source writeup,
the language and the role the code played. The inventory holds 39 programs drawn
from 30 cases (8 December 2026), and each writeup links the extract beside the
block it came from.

## Project layout

| Path | Purpose |
|---|---|
| `writeups/` | Original case material and English report blocks |
| `scripts/` | Categorized source inventory and verbatim standalone extracts |
| `defense/techniques/` | Defensive observations and mitigations |
| `defense/tools/` | Tool references and evidence review workflows |
| `defense/playbooks/` | Repeatable review and remediation procedures |
| `brain_core/` | CLI, catalog, writeup audit and advisory cache |
| `tests/` | Regression tests for ranking, metadata and CLI behavior |

The older reference index uses the top-level notes directories. Its
`guide`, `topics` and `stats` commands describe that index.

## Maintaining the repository

Use `Ra.md` from TryHackMe as the report presentation reference. Follow the
[repository instructions](AGENTS.md) and
[file conventions](CONVENTIONS.md) when updating writeups or catalog notes.
The [maintenance guide](docs/defense-cli-plan.md) records review status,
architecture and the verification workflow.

```bash
python brain.py defense check
python -m unittest discover -s tests
```
