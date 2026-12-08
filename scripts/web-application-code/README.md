# Web application and browser code

The table identifies the role of code before and after the application trust
boundary. Captured application fragments are labelled separately from scripts
written for the lab.

## Extract

| File | Language | Source writeup | Recorded purpose |
|---|---|---|---|
| [connected-freepbx-incron.php](connected-freepbx-incron.php) | PHP | [Connected](../../writeups/HTB/Easy/Connected.md) | The FreePBX `incron` module entry point. It loads the module's license file when present, requires `functions.inc/incron.php` and calls `rootTrigger()`, which the case identified as running as root. |

The module is the privileged loader in the FreePBX privilege-escalation path:
the web account could write a file that this root process later included.

## Recorded fragments

| Writeup | Recorded code | Role in the case |
|---|---|---|
| [CCTV](../../writeups/HTB/Easy/cctv.md) | JavaScript snippets | Illustrate browser-side validation changes in the motionEye case. |
| [Reactor](../../writeups/HTB/Easy/Reactor.md) | JavaScript build-manifest fragment | Records the pages listed by the application manifest. The privileged helper is covered in the host index. |
| [DevHub](../../writeups/HTB/Medium/DevHub.md) | Python service configuration fragment | Shows a fixed API credential and the definition of a privileged service action. |
| [MakeSense](../../writeups/HTB/Medium/MakeSense.md) | PHP handler, JavaScript and a Python generator | Records browser execution, the PHP command handler and the image generator. The generator is extracted under [web shells](../web-shells/README.md). |
| [REST URL parameter pollution](<../../writeups/PortSwigger/api/Exploiting-server-side-parameter-pollution-in -a-REST-URL.md>) | JavaScript application fragment | Records the client redirect used during password recovery. |
| [Query-string parameter pollution](../../writeups/PortSwigger/api/Exploiting-server-side-parameter-pollution-in-a-query-string.md) | JavaScript application fragment | Records the recovery-token parameter used by the client redirect. |
| [gallery666](../../writeups/TRY/Easy/gallery666.md) | PHP configuration and payload | The configuration records embedded credentials. The upload payload demonstrates server-side execution. |
| [res](../../writeups/TRY/Easy/res.md) | PHP code embedded in a shell block | Records the web shell used in the lab. |
| [Skynet](../../writeups/TRY/Easy/Skynet.md) | PHP web shell reference and shell commands | The file-inclusion section records application execution. The separate backup and shell evidence is listed in the host index. |
| [rrootme](../../writeups/TRY/Easy/rrootme.md) | PHP shell setup captured in a Bash block | The upload sequence produced an interactive session in the lab. |
| [Steel Mountain](../../writeups/TRY/Easy/steelmountain.md) | Python configuration fragment | Shows two settings from the external Rejetto HFS proof of concept. |
| [vulnversity](../../writeups/TRY/Easy/vulnversity.md) | PHP payload fragment | Records the upload payload used in the extension validation case. The payload is extracted under [web shells](../web-shells/README.md). |
| [Daily Bugle](../../writeups/TRY/Hard/dailybugle.md) | Partial Python program | The SQL injection response returned Joomla account data. The excerpt omits the full extraction loop. |
| [Aster](../../writeups/TRY/Medium/Aster.md) | Decompiled Python output | The recovered text disclosed a service clue. The block is decompiler output. |
| [Borderlands](../../writeups/TRY/Hard/Borderlands.md) | Decompiled Java recorded in a shell fence | Shows how the mobile client recovers an API key and constructs an API path. |
| [Athena](../../writeups/TRY/Medium/Athena.md) | PHP snippet | Records the callback used to demonstrate the web command-injection result. |
| [biteme](../../writeups/TRY/Medium/biteme.md) | Obfuscated JavaScript fragment | The decoded developer message pointed to source highlighting. |
| [Bookstore](../../writeups/TRY/Medium/bookstoreoc.md) | Python console expression | Demonstrates execution from the interactive debugger. The binary analysis is covered in the host index. |
| [CMSpit](../../writeups/TRY/Medium/cmspit.md) | PHP web shell fragment | Records code used after the upload to demonstrate application-side execution. |
| [Decryptify](../../writeups/TRY/Medium/Decryptify.md) | JavaScript application snippet | Records hardcoded configuration that exposed an API credential. |
| [Marketplace](../../writeups/TRY/Medium/marketplace.md) | Browser script fragment | Records a stored script injection test. The backup script is covered in the host index. |
| [ohmyweb](../../writeups/TRY/Medium/ohmyweb.md) | Shell loop | Downloads and inspects exposed metadata files during the recorded reconnaissance. |
| [Recruit](../../writeups/TRY/Medium/Recruit.md) | Captured PHP application source | Shows exposed configuration and application query construction. |
| [Relevant](../../writeups/TRY/Medium/relevant.md) | Classic ASP payload | Demonstrates server-side execution from an uploaded page. The page is extracted under [web shells](../web-shells/README.md). |
| [The New York Flankees](../../writeups/TRY/Medium/thenewyorkflankees.md) | JavaScript debug fragment and Python code embedded in Bash | The browser fragment exposed debug behavior. The Python stage is extracted under [cloud and directory](../cloud-and-directory/README.md). |
| [UltraTech](../../writeups/TRY/Medium/ultratech1.md) | Client JavaScript reference and shell-script invocation | The client reference explains how the lab API was identified. The record names an external shell file without embedding its full source. |
| [Dead Drop](../../writeups/TRY/Networks/Medium/dead-drop.md) | JavaScript module payload and variants | Demonstrates execution in the server's module-loading context. Directory and network activity appears in the infrastructure index. |
