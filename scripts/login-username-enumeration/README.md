# Login username enumeration and throttling

Credential attacks against a login form. The extracts show three distinct
mechanisms: a counter reset that defeats an IP rate limit, a forged session
cookie built from a guessed password hash, and a username permutation list for a
directory account.

## Extracts

| File | Language | Source writeup | Recorded purpose |
|---|---|---|---|
| [broken-brute-force-reset.py](broken-brute-force-reset.py) | Python | [Broken brute-force protection, IP block](../../writeups/PortSwigger/Authentication-vulnerabilities/Broken-brute-force-protection-IP-block.md) | Posts two attempts against `carlos`, then signs in as `wiener` to clear the shared failure counter, and stops when a candidate returns HTTP `302`. |
| [forge-session-cookie-brute.sh](forge-session-cookie-brute.sh) | Shell | [hijack](../../writeups/TRY/Easy/hijack.md) | Builds `PHPSESSID` as base64 of `admin:<md5(password)>`, requests `administration.php` with that cookie and reports the password that returns the administration page. |
| [generate-ad-usernames.sh](generate-ad-usernames.sh) | Shell | [raz0rblack](../../writeups/TRY/Medium/raz0rblack.md) | Reads `first last` pairs and writes five common directory account patterns per person, appending `@raz0rblack.thm`. |

## Why the reset works

The IP limit in the PortSwigger lab counted failures per client address and
cleared the count on a successful sign-in. Inserting a valid sign-in after every
two failures kept the counter below the limit, so the script could keep guessing
`carlos`'s password. The writeup records the block after the third request and
the successful run that found `qwerty`.

The cookie script targets a different weakness: the application trusted a session
value the client could compute. Because the cookie was `base64("admin:" + md5(pass))`
with no server-side secret, the loop could test passwords offline against the
same value it sent. The script prints the working cookie so the session can be
reused in a browser.

## Recorded cases without a script

| Writeup | Recorded material | What it shows |
|---|---|---|
| [Username enumeration via response timing](../../writeups/PortSwigger/Authentication-vulnerabilities/Username-enumeration-via-response-timing.md) | Burp Intruder record and HTTP request example | Failed sign-ins differed in response time. The request shows the `X-Forwarded-For` header the case varied to avoid the login limit. |
| [Username enumeration via different responses](../../writeups/PortSwigger/Authentication-vulnerabilities/Username-enumeration-via-different-responses.md) | HTTP request, HTML response, and Burp result notes | A different error body revealed that a username existed before authentication. |
| [Username enumeration via subtly different responses](../../writeups/PortSwigger/Authentication-vulnerabilities/Username-enumeration-via-subtly-different-response.md) | Burp result notes | An exact-text discrepancy exposed account existence. |
| [Username enumeration via account lock](../../writeups/PortSwigger/Authentication-vulnerabilities/Username-enumeration-via-account-lock.md) | Lab introduction | The introduction identifies account locking as the relevant control. The record contains no script or result. |
