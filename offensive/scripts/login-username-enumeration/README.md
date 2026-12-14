# Login username enumeration and throttling

Credential attacks against a login form. The extracts show five distinct
mechanisms: a counter reset that defeats an IP rate limit, an account-lock
enumeration loop, a forged session cookie built from a guessed password hash,
a stay-logged-in cookie built from a guessed password hash, and a username
permutation list for a directory account.

## Extracts

| File | Language | Source writeup | Recorded purpose |
|---|---|---|---|
| [broken-brute-force-reset.py](broken-brute-force-reset.py) | Python | [Broken brute-force protection, IP block](../../writeups/PortSwigger/Authentication-vulnerabilities/Broken-brute-force-protection-IP-block.md) | Posts two attempts against `carlos`, then signs in as `wiener` to clear the shared failure counter, and stops when a candidate returns HTTP `302`. |
| [brute-force-account-lock.py](brute-force-account-lock.py) | Python | [Username enumeration via account lock](../../writeups/PortSwigger/Authentication-vulnerabilities/Username-enumeration-via-account-lock.md) | Sends five invalid passwords per candidate, treats a non-generic response as a valid username, then tests the password list and stops on a non-error response. |
| [brute-force-stay-logged-in-cookie.py](brute-force-stay-logged-in-cookie.py) | Python | [Brute-forcing a stay-logged-in cookie](../../writeups/PortSwigger/Authentication-vulnerabilities/Brute-forcing-a-stay-logged-in-cookie.md) | Builds `base64("carlos:" + md5(password))`, sends each value as `stay-logged-in`, and stops at `starwars` on the recorded success response. |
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

The stay-logged-in extract follows the same predictable-value pattern for
`carlos`. It builds `base64("carlos:" + md5(password))`, sends the result in the
`stay-logged-in` cookie and stops at `starwars`. The extract keeps the recorded
success condition verbatim.

## Why the account-lock loop works

The account-lock lab locked an account after five failed attempts. Unknown
usernames kept returning the generic failure, so they never reached the lock.
For `apple`, the fifth attempt returned the lock message, and the script stopped
the username phase. The password phase then tested `passwords.txt` and stopped
at `harley`. The lock did not prevent the later password test after the window
expired.

## Recorded cases without a script

| Writeup | Recorded material | What it shows |
|---|---|---|
| [Password brute-force via password change](../../writeups/PortSwigger/Authentication-vulnerabilities/Password-brute-force-via-password-change.md) | HTTP captures, an HTML warning, a Caido HTTPQL filter and form data | The sign-in confirmed account access. The captured exchanges and filter remain with the lab evidence. |
| [Username enumeration via response timing](../../writeups/PortSwigger/Authentication-vulnerabilities/Username-enumeration-via-response-timing.md) | Burp Intruder record and HTTP request example | Failed sign-ins differed in response time. The request shows the `X-Forwarded-For` header the case varied to avoid the login limit. |
| [Username enumeration via different responses](../../writeups/PortSwigger/Authentication-vulnerabilities/Username-enumeration-via-different-responses.md) | HTTP request, HTML response, and Burp result notes | A different error body revealed that a username existed before authentication. |
| [Username enumeration via subtly different responses](../../writeups/PortSwigger/Authentication-vulnerabilities/Username-enumeration-via-subtly-different-response.md) | Burp result notes | An exact-text discrepancy exposed account existence. |
| [2FA simple bypass](../../writeups/PortSwigger/Authentication-vulnerabilities/2FA-simple-bypass.md) | HTTP requests and response capture | A direct account-page request after the password step returned Carlos's page without a verification code. |
| [2FA broken logic](../../writeups/PortSwigger/Authentication-vulnerabilities/2FA-broken-logic.md) | HTTP requests and Caido Automate record | A client-controlled `verify` cookie selected Carlos's account; a four-digit code brute force found `1396`. |
| [Offline password cracking](../../writeups/PortSwigger/Authentication-vulnerabilities/Offline-password-cracking.md) | Comment HTML and XSS payload | The record stops after the payload insertion step; it does not show the cookie, crack result or account deletion. |
