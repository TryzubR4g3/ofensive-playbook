# Breach & Bastion

Security lab writeups, detection rules and fixes in one searchable library.
Read a case on GitHub or run the web reader offline.

[Hack The Box](offensive/writeups/HTB/) · [TryHackMe](offensive/writeups/TRY/) · [PortSwigger](offensive/writeups/PortSwigger/) · [All labs](offensive/writeups/) · [Detection rules](defensive/rules/README.md)

## Start with a case

**A customer got a discount the store never offered. How would you catch it?**

1. [Read the PortSwigger lab](offensive/writeups/PortSwigger/api/Exploiting-a-mass-assignment-vulnerability.md) to see what happened at checkout.
2. [See what to log](defensive/rules/application-audit.md#signals-and-case-evidence) to tell who set the discount.
3. [Fix the API](defensive/techniques/api-mass-assignment.md#mitigation) and verify that the server calculates the final price.

## Quick start

Open a terminal in the project folder. All you need is Python 3.11 or later.

```sh
python brain.py export --check
python brain.py serve
```

Open [the reader](http://127.0.0.1:8000/), press **Ctrl+K** or **⌘K** and search for `API mass assignment` to find the lab and the fix.

---

[User guide](docs/user-guide.md) · [CLI reference](docs/user-guide.md#cli-reference) · [Glossary](docs/glossary.md) · [Contributing](CONTRIBUTING.md) · [Security](SECURITY.md)
