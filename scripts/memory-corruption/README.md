# Memory corruption

Sources and drivers for the overflow cases. The C files are the vulnerable or
replacement programs the author compiled in the lab; the Python files build the
payload and send it, using `pwntools` in three cases and `struct` in one.

| File | Language | Source writeup | Recorded purpose |
|---|---|---|---|
| [binex-stack-overflow.c](binex-stack-overflow.c) | C | [Binex](../../writeups/TRY/Medium/Binex.md) | `foo()` allocates a 600-byte buffer and reads up to 1000 bytes from standard input. `main()` raises the effective UID and GID before calling it. |
| [binex-shellcode-payload.py](binex-shellcode-payload.py) | Python | [Binex](../../writeups/TRY/Medium/Binex.md) | Builds an `execve("/bin//sh", NULL, NULL)` shellcode, prepends a 200-byte NOP sled, pads to the saved frame pointer and writes the payload to `payload.bin`. |
| [chronicle-ret2libc.py](chronicle-ret2libc.py) | Python | [chronicle](../../writeups/TRY/Easy/chronicle.md) | Sends a 72-byte padding, a `pop rdi` gadget, the address of `/bin/sh` and `system()` computed from the recorded libc base. |
| [davesblog-uid-checker-rop.py](davesblog-uid-checker-rop.py) | Python | [davesblog](../../writeups/TRY/Hard/davesblog.md) | Overwrites 88 bytes, chains a `gets()` call that writes `/bin/sh` into `.bss`, then calls `system()` on that address over an SSH session. |

## Recorded offsets and addresses

The offsets, gadget addresses and libc base values in these files belong to the
exact binaries used in the labs. They will not match a different build, and the
scripts do not discover them. Read the writeups for how each value was measured
before reusing a script on another target.

The Binex payload uses a stack address recorded during the lab session; the
comment in the file explains the `+100` offset into the NOP sled. The davesblog
driver relies on the public key recorded in `/home/dave/.ssh`, which is why it
opens an SSH session instead of a local process.
