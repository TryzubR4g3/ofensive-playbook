# Host services, privilege boundaries, and binary analysis

Local escalation in these cases depended on a file the lower-privileged account
could write, a lookup the privileged process performed without an absolute path,
or an interface that accepted a command. The extracts below reproduce each
mechanism; the record table lists code that stays in its writeup because the
block is a transcript or a fragment.

## Extracts

| File | Language | Source writeup | Recorded mechanism |
|---|---|---|---|
| [ld-preload-root-shell.sh](ld-preload-root-shell.sh) | Shell | [Creative](../../writeups/TRY/Easy/Creative.md) | Writes a shared object whose `_init()` unsets `LD_PRELOAD`, sets UID and GID to 0 and starts `bash -p`, then runs a sudo binary with that library preloaded. |
| [libcrypt-engine-hijack.sh](libcrypt-engine-hijack.sh) | Shell | [hijack](../../writeups/TRY/Easy/hijack.md) | Builds `libcrypt.so.1` with a constructor that escalates and starts `bash -p`, relying on the library search path of a privileged program. |
| [yum-plugin-root-shell.sh](yum-plugin-root-shell.sh) | Shell | [Daily Bugle](../../writeups/TRY/Hard/dailybugle.md) | Creates a temporary yum configuration with a writable `pluginpath`, a plugin configuration and a Python plugin whose `init_hook()` calls `os.execl('/bin/sh', ...)`, then runs yum under sudo. |
| [tar-wildcard-sudoers.sh](tar-wildcard-sudoers.sh) | Shell | [Skynet](../../writeups/TRY/Easy/Skynet.md) | Creates `privesc.sh`, then two files named `--checkpoint=1` and `--checkpoint-action=exec=sh privesc.sh` so a cron job's wildcard expands into tar options that run the script as root. |
| [bash-binary-replacement.sh](bash-binary-replacement.sh) | Shell | [DevArea](../../writeups/HTB/Medium/DevArea.md) | Backs up the real Bash, replaces `/usr/bin/bash` with a script that copies the backup to `/tmp/rootbash` and sets the SUID bit, then triggers it through the sudo-run service script. |
| [path-hijack-ps.c](path-hijack-ps.c) | C | [Binex](../../writeups/TRY/Medium/Binex.md) | A SUID program that calls `system("ps")` without an absolute path, so a writable directory earlier in `PATH` decides which binary runs as root. |
| [reactor-node-inspector-rce.py](reactor-node-inspector-rce.py) | Python | [Reactor](../../writeups/HTB/Easy/Reactor.md) | Connects to a Node inspector WebSocket and sends `Runtime.evaluate` with a `child_process` call that copies Bash and sets the SUID bit. |
| [hashlib-shim-root-shell.py](hashlib-shim-root-shell.py) | Python | [Biblioteca](../../writeups/TRY/Medium/biblioteca.md) | The replacement `hashlib` module that runs `/bin/bash`. The case started the sudo program with `PYTHONPATH=.` from `/tmp`, so the shim loaded before the standard library. |
| [feedback-eval-filter.sh](feedback-eval-filter.sh) | Shell | [Yueiua](../../writeups/TRY/Easy/yueiua.md) | Reads a feedback line and rejects backticks, `)`, `$(`, `|`, `&`, `;`, `!` and backslashes before passing the value to `eval "echo $feedback"`. The recorded run shows the filter did not stop privileged execution. |
| [tar-checkpoint-backup-hijack.sh](tar-checkpoint-backup-hijack.sh) | Shell | [Marketplace](../../writeups/TRY/Medium/marketplace.md) | Writes `shell.sh`, then creates `--checkpoint=1` and `--checkpoint-action=exec=sh shell.sh` in the backup directory so the scheduled tar run executes the script as the backup user. |

The Reactor script and the Biblioteca module were recorded inside shell
wrappers: `python3 -c "..."` and a `cat > /tmp/hashlib.py << 'EOF'` heredoc. The
files hold the Python program unchanged and omit the wrapper; the writeups keep
both forms.

## Recorded code that stays in the writeup

| Writeup | Recorded code | Role in the case |
|---|---|---|
| [Connected](../../writeups/HTB/Easy/Connected.md) | Captured FreePBX service program | The privileged module load is extracted under [web application code](../web-application-code/README.md). |
| [Reactor](../../writeups/HTB/Easy/Reactor.md) | JavaScript build manifest | Records the pages listed by the application manifest. The privileged call is extracted above. |
| [DevArea](../../writeups/HTB/Medium/DevArea.md) | Inferred Bash example and command blocks | The inferred service example illustrates an unqualified interpreter reference. The remaining blocks are the recorded escalation steps around the extracted replacement script. |
| [Logging](../../writeups/HTB/Medium/Logging.md) | PowerShell command sequences | Records transfer and review commands for Windows evidence and a suspected monitoring script. The writeup leaves the scheduled execution identity open. |
| [Overwatch](../../writeups/HTB/Medium/Overwatch.md) | Registry inspection and SOAP requests | Service discovery is extracted under [Windows service inventory](../windows-service-inventory/README.md). |
| [bsidesgtlibrary](../../writeups/TRY/Easy/bsidesgtlibrary.md) | Python backup program and replacement module | Both are extracted under [website backup](../website-backup/README.md). |
| [chronicle](../../writeups/TRY/Easy/chronicle.md) | Python application fragment | The fragment shows the fixed API key and the account map. The privileged-binary exploit is extracted under [memory corruption](../memory-corruption/README.md). |
| [gallery666](../../writeups/TRY/Easy/gallery666.md) | Captured Bash administration script | The script exposes an interactive file operation in a privileged execution context. |
| [lazyadmin](../../writeups/TRY/Easy/lazyadmin.md) | Captured Perl invocation fragment and a shell payload | The privileged backup program called a writable shell script. The record shows the impact of crossing that file ownership boundary. |
| [Team](../../writeups/TRY/Easy/Team.md) | Captured Bash job fragment | The captured declarations identify the backup scripts referenced by the scheduled job. The record connects a writable dependency to privileged execution. |
| [Yueiua](../../writeups/TRY/Easy/yueiua.md) | Bash source | The recorded program illustrates a command-evaluation safety check that did not prevent privileged execution. The filter is extracted above. |
| [dailybugle](../../writeups/TRY/Hard/dailybugle.md) | Shell transcript around the plugin | The plugin itself is extracted above; the surrounding commands stay in the writeup. |
| [davesblog](../../writeups/TRY/Hard/davesblog.md) | Python exploit fragments and a complete Python exploit | The ROP driver is extracted under [memory corruption](../memory-corruption/README.md). |
| [Ra](../../writeups/TRY/Hard/Ra.md) | Captured PowerShell statements and commands | The scheduled script evaluated user-influenced content. The other snippets record shell activity and lab evidence. |
| [Binex](../../writeups/TRY/Medium/Binex.md) | C source, Python exploit, and a C reconstruction | The overflow source and payload builder are extracted under [memory corruption](../memory-corruption/README.md). The PATH-lookup program is extracted above. |
| [blog](../../writeups/TRY/Medium/blog.md) | Decompiled C fragment | The fragment records the privileged `getenv("admin")` check identified during binary analysis. |
| [Bookstore](../../writeups/TRY/Medium/bookstoreoc.md) | Assembly excerpt | Records disassembly used to understand a privileged binary. The reverse-shell one-liner is extracted under [reverse shells](../reverse-shells/README.md). |
| [bsidesgtdevelpy](../../writeups/TRY/Medium/bsidesgtdevelpy.md) | Python payload | Extracted under [reverse shells](../reverse-shells/README.md). |
| [Marketplace](../../writeups/TRY/Medium/marketplace.md) | Captured Bash backup job | The backup job used a broad file selection in a privileged context. The payload that placed the checkpoint files is extracted above. |

## Related

- [Unix host privilege review](../../../defensive/techniques/host-privilege-review.md)
- [Python library hijack reference](../../privesc/linux/python-library-hijack.md)
