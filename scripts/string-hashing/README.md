# String hashing

| File | Language | Source writeup | Recorded purpose |
|---|---|---|---|
| [hasher.py](hasher.py) | Python | [Biblioteca](../../writeups/TRY/Medium/biblioteca.md) | Prompts for a password and prints its MD5, SHA-256 and SHA-1 digests. The lab account could run this file through `sudo`, which made its imports part of the privilege boundary. |

The program was captured from a terminal transcript rather than a source
listing: the writeup shows `cat hasher.py` and its output. The extract reproduces
the program text from that capture, so the alignment spacing preserved at the end
of several lines in the writeup is not reproduced here.

The sudo entry allowed `/usr/bin/python3 /home/hazel/hasher.py` with `SETENV`,
which let the account choose `PYTHONPATH`. The replacement module for that
boundary is stored as
[hashlib-shim-root-shell.py](../host-privilege/hashlib-shim-root-shell.py).
