# Breach & Bastion

Explore security labs, find the notes behind each writeup and look up
detection rules and fixes. Browse on GitHub or use the [offline reader](docs/user-guide.md#browse-the-html-edition).

[Hack The Box](offensive/writeups/HTB/) · [TryHackMe](offensive/writeups/TRY/) · [PortSwigger](offensive/writeups/PortSwigger/) · [All labs](offensive/writeups/) · [Detection rules](defensive/rules/README.md)

Run the commands below from the project folder with Python 3.11 or later.
In Bash, you can replace `python brain.py` with `bash brain`.

## Offensive CLI

| Task | Command |
|---|---|
| List all lab writeups | `python brain.py list writeups` |
| Find labs that mention file uploads | `python brain.py search writeups "file upload"` |
| Read a lab by name | `python brain.py writeup Vulnversity` |
| Find notes linked to that lab | `python brain.py machine Vulnversity` |

To search a different collection, replace `writeups` with `tools`,
`techniques` or `playbooks`.

## Defensive CLI

| Task | Command |
|---|---|
| Find controls for file uploads | `python brain.py defense search "file upload"` |
| Read the review checklist | `python brain.py defense show file-upload-review` |
| Find a YARA rule for uploaded images | `python brain.py defense rules --engine yara image` |
| Check writeup coverage by platform | `python brain.py defense audit` |

Use the ID from `defense search` with `defense show`. To search all
engines, omit `--engine yara`.

---

[User guide](docs/user-guide.md) · [CLI reference](docs/user-guide.md#cli-reference) · [Glossary](docs/glossary.md) · [Contributing](CONTRIBUTING.md) · [Security](SECURITY.md)
