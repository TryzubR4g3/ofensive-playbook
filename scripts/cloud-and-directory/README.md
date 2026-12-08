# Cloud, directory, and network operations

Programs that act on a directory service, an editor extension or a network
listener. Two of them were recorded inside a shell wrapper; the extract keeps the
program and the writeup keeps the wrapper.

| File | Language | Source writeup | Recorded purpose |
|---|---|---|---|
| [checkpoint-restore-deleted-object.py](checkpoint-restore-deleted-object.py) | Python | [Checkpoint](../../writeups/HTB/Medium/Checkpoint.md) | Binds to LDAP with Impacket, adds the deleted-object control `1.2.840.113556.1.4.417`, clears `isDeleted` and rewrites the distinguished name to restore a deleted employee object. |
| [checkpoint-vscode-extension.js](checkpoint-vscode-extension.js) | JavaScript | [Checkpoint](../../writeups/HTB/Medium/Checkpoint.md) | A VS Code extension whose `activate()` runs `powershell -nop -w hidden -e` with a base64-encoded client. Installing or activating the extension executes the payload. |
| [http-exfiltration-server.py](http-exfiltration-server.py) | Python | [The New York Flankees](../../writeups/TRY/Medium/thenewyorkflankees.md) | A small HTTP server that appends the path and body of every request to `exfil.txt`, used to collect data the target sent out. |
| [snmp-extend-reverse-shell.sh](snmp-extend-reverse-shell.sh) | Shell | [Operation Takeover](../../writeups/TRY/Medium/operationtakeover.md) | Writes a Bash reverse shell to `shell.sh` and serves it on port 80, so the SNMP `extend` entry can run it without exceeding the argument length limit. |

`checkpoint-restore-deleted-object.py` contains the lab address and the recovered
account password exactly as recorded. `checkpoint-vscode-extension.js` was written
in a block labelled `bash` in the writeup; the content is JavaScript and the file
uses the `.js` extension so an editor treats it correctly.

## Recorded material that stays in the writeup

| Writeup | Recorded code | Role in the case |
|---|---|---|
| [Nimbus](../../writeups/HTB/Hard/Nimbus.md) | Shell block that writes and zips the Lambda function | The handler is extracted under [reverse shells](../reverse-shells/README.md). The packaging commands stay in the writeup. |
| [Attacktive Directory](../../writeups/TRY/Medium/attacktivedirectory.md) | PowerShell command capture | Records the final lab proof. It is a command record rather than a standalone program. |
| [Operation Takeover](../../writeups/TRY/Medium/operationtakeover.md) | SNMP command blocks | The case shows network-management access leading to operating-system command execution. The served payload is extracted above. |
| [raz0rblack](../../writeups/TRY/Medium/raz0rblack.md) | Bash data-processing script | The username generator is extracted under [login enumeration](../login-username-enumeration/README.md). |
| [Active Directory Enumeration](../../writeups/TRY/Networks/Medium/adenumeration.md) | Windows PowerShell examples | Records network setup and directory queries for users, groups and objects, alongside a directory modification example. |
| [Breaching Active Directory](../../writeups/TRY/Networks/Medium/Breaching-Active-Directory.md) | PowerShell command blocks | Records review of network boot configuration and the resulting credential exposure. |
| [Dead Drop](../../writeups/TRY/Networks/Medium/dead-drop.md) | Node.js module payload and PowerShell blocks | Records internal network discovery, directory access review and a directory membership change. The payload depends on the target module template, so it stays in context. |
