# Website backup

The archive job and the module that replaced its import. The pair shows why a
privileged backup program must not import code from a directory the web account
can write.

| File | Language | Source writeup | Recorded purpose |
|---|---|---|---|
| [bak.py](bak.py) | Python | [bsidesgtlibrary](../../writeups/TRY/Easy/bsidesgtlibrary.md) | Walks `/var/www/html` and writes every file into `/var/backups/website.zip`. The lab ran it from a directory the low-privileged account could write. |
| [zipfile-shim-root-shell.py](zipfile-shim-root-shell.py) | Python | [bsidesgtlibrary](../../writeups/TRY/Easy/bsidesgtlibrary.md) | Replaces the imported `zipfile` module. `ZipFile` becomes a class whose constructor and methods do nothing, and the module connects back to `$LHOST:1337` and spawns a shell instead. |

The shim defines `ZIP_DEFLATED = 0` so the calling program still resolves the
constant, then connects and spawns `/bin/bash` through a PTY. The backup program
continues without writing an archive, which is why the case did not need a valid
zip file at all.

`$LHOST` is a placeholder in the recorded shim. Set it to the listener address
before use.

## Related

- [Unix host privilege review](../../../defensive/techniques/host-privilege-review.md)
- [Python library hijack reference](../../privesc/linux/python-library-hijack.md)
