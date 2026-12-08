# Reverse shells

Payloads that connect from the target back to a listener. Each file is the
program the case ran, in the language it used, with the recorded host values
left in place.

| File | Language | Source writeup | Recorded purpose |
|---|---|---|---|
| [python-reverse-shell-pty.py](python-reverse-shell-pty.py) | Python | [bsidesgtdevelpy](../../writeups/TRY/Medium/bsidesgtdevelpy.md) | Opens a socket, duplicates it onto the three standard descriptors, clears `HISTFILE` and spawns `/bin/bash` through `pty.spawn()`. The account is `$LHOST`, recorded as a placeholder. |
| [python-reverse-shell-oneliner.py](python-reverse-shell-oneliner.py) | Python | [Bookstore](../../writeups/TRY/Medium/bookstoreoc.md) | The one-line socket shell used in the Werkzeug console: connect, duplicate the descriptor and start `bash -i`. |
| [lambda-reverse-shell.py](lambda-reverse-shell.py) | Python | [Nimbus](../../writeups/HTB/Hard/Nimbus.md) | The `handler(event, context)` function that connects to `10.10.14.201:6666` and starts a Bash session, so the cloud function itself calls back. |

## Recorded form

The Lambda handler was written inside a `cat > /tmp/lambda_function.py << 'EOF'`
heredoc that also zipped the file for upload. The extract holds the handler
unchanged and leaves out the packaging commands, which stay in the writeup.

`$LHOST` is literal in the bsidesgtdevelpy and Bookstore payloads because the
author recorded a template rather than a resolved address. Set it to the
listener address, or replace the string in the connect call, before running
either file.

The `pty.spawn()` version keeps an interactive terminal, which is what allowed
the recorded `sudo -l` check to work inside the session. The one-liner is smaller
but does not allocate a terminal.
