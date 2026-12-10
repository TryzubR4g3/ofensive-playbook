# Password brute-force via password change

<!-- brain:report -->
- **Platform** PortSwigger Web Security Academy
- **Source status** Limited detail

## Report overview

The lab's password change function is the only surface in this record. The
captured request sends the current password, two copies of the new password and
a username. The record stops after this first request: it does not show a
password change for the victim, the brute-force loop or a lab outcome.

## Defensive takeaways

- Bind the password change to the authenticated session and require the current
  password for that same account.
- Rate-limit password change attempts and return one generic failure response.
  A distinct response for a wrong current password or a missing account lets an
  attacker test candidates.
- Do not accept an account identifier from the request body when the session
  already names the account.

## Defensive references

- [Login throttling and trusted client identity](../../../defense/techniques/login-throttling.md)
- [Web authorization and account recovery](../../../defense/techniques/web-access-control.md)
- [Login query security review](../../../defense/playbooks/login-query-review.md#review-throttling-and-lockout)
- [Burp Suite HTTP history for traffic review](../../../defense/tools/burp-http-history.md)

<!-- /brain:report -->

> This lab's password change functionality makes it vulnerable to brute-force
> attacks. To solve the lab, use the list of candidate passwords to brute-force
> Carlos's account and access his "My account" page.
>
> Your credentials: `wiener:peter`
>
> Victim's username: `carlos`

---

## Capture the password change request

Sign in as `wiener:peter`, open the account page and submit a password change
with Burp or Caido in interception mode. The request body carries `username`,
`current-password`, `new-password-1` and `new-password-2`.

```http
POST /my-account/change-password HTTP/1.1
Host: 0ab90068035d500d80659ff100c8008a.web-security-academy.net
User-Agent: Mozilla/5.0 (X11; Linux x86_64; rv:153.0) Gecko/20100101 Firefox/153.0
Accept: text/html,application/xhtml+xml,application/xml;q=0.9,*/*;q=0.8
Accept-Language: en-US,en;q=0.9
Accept-Encoding: gzip, deflate, br, zstd
Content-Type: application/x-www-form-urlencoded
Content-Length: 79
Origin: https://0ab90068035d500d80659ff100c8008a.web-security-academy.net
Connection: keep-alive
Referer: https://0ab90068035d500d80659ff100c8008a.web-security-academy.net/my-account?id=wiener
Cookie: session=ajaCpehk65Wkj7SN8TBXGNJFBNclFCBj; session=bhuxms3DfcYcERyAJGjBl8ZowBfrtGwB
Upgrade-Insecure-Requests: 1
Sec-Fetch-Dest: document
Sec-Fetch-Mode: navigate
Sec-Fetch-Site: same-origin
Sec-Fetch-User: ?1
Priority: u=0, i

username=wiener&current-password=wiener&new-password-1=1234&new-password-2=1234
```

### The request is the end of the record

The capture confirms the endpoint and the fields. The record does not show the
response, a request for Carlos, a candidate password list or a successful
sign-in. Treat the brute-force result as unrecorded.

## Related notes

- [Login throttling and lockout failures](../../../techniques/creds/login-throttling-failures.md)
- [Login throttling and trusted client identity](../../../defense/techniques/login-throttling.md)
- [Web authorization and account recovery](../../../defense/techniques/web-access-control.md)
- [Login query security review](../../../defense/playbooks/login-query-review.md#review-throttling-and-lockout)
