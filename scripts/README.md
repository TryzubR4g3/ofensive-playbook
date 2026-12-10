# Source code inventory

This directory holds the code recorded in the writeups as runnable files. Each
case keeps its original block in the writeup; the extract here is a byte-for-byte
copy that the reader can open, run or diff without scrolling through a report.
Categories group the files by what the code does in the case, not by the machine
it ran on.

## How the extracts are made

- Copy the fenced block verbatim, including comments, blank lines and
  placeholders. Keep the original writeup as the authority for the capture.
- Name the file after the case and the purpose. Use the extension of the language
  that executes the code: `.py`, `.js`, `.php`, `.ps1`, `.sh`, `.c`, `.sql`, `.asp`.
- Extract a program that the author recorded inside a shell wrapper (`python3 -c "..."`,
  `cat > file << 'EOF'`) as the program itself, and describe the wrapper in the
  category table. The code inside the wrapper is unchanged.
- Leave fragments in the writeup and list them in the category table instead.
  Configuration lines, decompiler output, single statements, command transcripts
  and request captures are not standalone programs, so a separate file would
  suggest they run on their own.
- Keep case-specific values. Lab addresses, credentials, ports and `$LHOST`
  placeholders appear exactly as recorded; replace them before use outside the lab.

## Categories

| Category | Scope | Files |
|---|---|---|
| [Login username enumeration and throttling](login-username-enumeration/README.md) | Credential attacks against a login form: enumeration, brute force, counter resets, session-cookie forging and username permutation | 5 |
| [SQL injection](sql-injection/README.md) | Extraction scripts and read-only queries used to review a filter or dump records | 2 |
| [Web shells](web-shells/README.md) | Uploaded or injected pages that execute commands on the server, plus a payload generator | 5 |
| [Reverse shells](reverse-shells/README.md) | Payloads that connect back to a listener from Python, a Lambda handler or a one-liner | 3 |
| [Memory corruption](memory-corruption/README.md) | Overflow source, shellcode payload builders and ROP or ret2libc drivers | 4 |
| [Host services and privilege boundaries](host-privilege/README.md) | Local escalation through scheduled jobs, SUID binaries, library loading, PATH lookup and service interfaces | 10 |
| [Cloud, directory and network operations](cloud-and-directory/README.md) | LDAP object recovery, editor-extension execution, HTTP collection of exfiltrated data and an SNMP-served payload | 4 |
| [Windows service inventory](windows-service-inventory/README.md) | Service-wrapper discovery and SOAP process-control requests | 3 |
| [Website backup](website-backup/README.md) | The archive job and the module that replaced its import | 2 |
| [Web application code](web-application-code/README.md) | Captured application source and browser fragments, with the standalone program extracted | 1 |
| [String hashing](string-hashing/README.md) | The digest utility recovered in the library-hijack case | 1 |
| [Bytecode analysis](bytecode-analysis/README.md) | The recovered compiled program | 1 |
| [CVE code and external references](cve-references/README.md) | Cases that name or invoke a public exploit rather than record its source | 0 |

## Extracts by language

| Language | Files | Examples |
|---|---|---|
| Python | 19 | [brute-force driver](login-username-enumeration/broken-brute-force-reset.py), [cookie brute force](login-username-enumeration/brute-force-stay-logged-in-cookie.py), [payload builder](memory-corruption/binex-shellcode-payload.py), [LDAP restore](cloud-and-directory/checkpoint-restore-deleted-object.py) |
| Shell | 10 | [session-cookie brute force](login-username-enumeration/forge-session-cookie-brute.sh), [`LD_PRELOAD` shell](host-privilege/ld-preload-root-shell.sh), [yum plugin](host-privilege/yum-plugin-root-shell.sh) |
| PHP | 4 | [secret reader](web-shells/php-secret-reader.php), [reverse-shell upload](web-shells/php-bash-reverse-shell-vulnversity.php), [FreePBX module](web-application-code/connected-freepbx-incron.php) |
| PowerShell | 3 | [NSSM inventory](windows-service-inventory/find-nssm-services.ps1), [SOAP process control](windows-service-inventory/overwatch-soap-killprocess.ps1) |
| C | 2 | [stack overflow](memory-corruption/binex-stack-overflow.c), [PATH lookup bug](host-privilege/path-hijack-ps.c) |
| JavaScript | 1 | [editor extension](cloud-and-directory/checkpoint-vscode-extension.js) |
| SQL | 1 | [released-product filter](sql-injection/released-products.sql) |
| ASP | 1 | [command shell](web-shells/asp-command-shell.asp) |

## Review coverage

The inventory covers 110 writeups and 1,601 fenced blocks. The 9 December 2026
extraction pass produced 41 standalone programs from the 107 cases available
then, across 13 categories. The three newer authentication reports contain
request captures and commands, not standalone programs. The writeups span 17
Hack The Box, one OffSec, 23 PortSwigger, 67 TryHackMe and two Webverse Labs
cases. Every other block is a command sequence, a request capture or a source
fragment; those stay in their writeup and appear in the category tables.

A language label alone does not make an excerpt a program. Two extracts keep the
recorded shorthand instead of a corrected payload: the PHP uploads from
vulnversity and CMSpit were written with `<php` tags in the original block, and
the files reproduce that text.
