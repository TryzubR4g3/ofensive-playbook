# Web shells

Server-side pages that the cases uploaded or injected, plus the generator that
turned a PHP payload into an image. Each file is the payload as it was recorded,
so it starts with the tags and spacing of the original block.

| File | Language | Source writeup | Recorded purpose |
|---|---|---|---|
| [php-secret-reader.php](php-secret-reader.php) | PHP | [Web shell upload via extension blacklist bypass](../../writeups/PortSwigger/Web-shell-upload%20via-extension-blacklist-bypass.md) | Opens `/home/carlos/secret`, reads the whole file and echoes it. The case used it to prove that the upload directory executed code. |
| [php-bash-reverse-shell-vulnversity.php](php-bash-reverse-shell-vulnversity.php) | PHP | [vulnversity](../../writeups/TRY/Easy/vulnversity.md) | Runs a Bash reverse shell through `system()`, connecting to `$LHOST` on port 4444. |
| [php-bash-reverse-shell-cmspit.php](php-bash-reverse-shell-cmspit.php) | PHP | [CMSpit](../../writeups/TRY/Medium/cmspit.md) | The same reverse-shell payload as recorded in the Cockpit upload case. |
| [asp-command-shell.asp](asp-command-shell.asp) | ASP | [Relevant](../../writeups/TRY/Medium/relevant.md) | Creates a `WScript.Shell` object, runs `cmd /c` with the `cmd` query-string value and writes the output back. |
| [php-webshell-image-generator.py](php-webshell-image-generator.py) | Python | [MakeSense](../../writeups/HTB/Medium/MakeSense.md) | Renders `<?php system($_GET['cmd']); ?>` into `payload.png` with Pillow so the payload survives an image check. |

## Recorded form

The two vulnversity and CMSpit files contain the tags exactly as the writeup
captured them: `<php` and `>` instead of `<?php` and `?>`. They are preserved
that way because the writeup is the record of the payload; the shorter form is a
transcription of the block, not a change made here. Use the writeup when you need
the request context, and restore the full tags before running either file.

The ASP page is complete as recorded. It executes every value supplied in `cmd`,
which is why the case treated the upload directory as a trust boundary.
