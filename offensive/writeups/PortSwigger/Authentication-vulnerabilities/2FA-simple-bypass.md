# 2FA simple bypass

<!-- brain:report -->
- **Platform** PortSwigger Web Security Academy
- **Source status** Documented

## Report overview

The login flow checked the password before the second-factor page, but it did
not require the second factor before serving the account page. The test signed
in with `carlos`, requested Carlos's account page after the password step, and
completed the lab without a verification code.

## Defensive takeaways

- Require the second factor before serving any authenticated page.
- Bind the completed second-factor state to the session and to the requested
  account. Do not trust an account identifier from the URL.

## Defensive references

- [Web authorization and account recovery](../../../../defensive/techniques/web-access-control.md)
- [Login query security review](../../../../defensive/playbooks/login-query-review.md)
- [Burp Suite HTTP history for traffic review](../../../../defensive/tools/burp-http-history.md)

<!-- /brain:report -->

> This lab's two-factor authentication can be bypassed. You have already
> obtained a valid username and password, but you do not have access to the
> user's 2FA verification code. To solve the lab, access Carlos's account page.
>
> Your credentials: `wiener:peter`
>
> Victim's credentials: `carlos:montoya`

---

## Map the login flow

Sign in with `wiener:peter` in Burp Proxy. The `POST /login` request accepts the
password and redirects to `/login2`.

```http
POST /login HTTP/2

username=wiener&password=peter
```

### The password step redirects to the second-factor page

The application asks for a code at `/login2`. After a valid code, it redirects
to `/my-account?id=wiener`. The account page uses an `id` parameter.

```http
GET /login2 HTTP/2
```

```http
GET /my-account?id=wiener HTTP/2
```

### The account page is reachable without the code

Sign in with `carlos:montoya` and stop at the password step. Do not submit a
code. Request Carlos's account page directly.

```http
GET /my-account?id=carlos HTTP/2
```

The response returned Carlos's account page with HTTP `200`.

```http
HTTP/2 200 OK
Content-Type: text/html; charset=utf-8
X-Frame-Options: SAMEORIGIN
Content-Length: 2904
```

The server accepted the session created by the password step and did not check
that the second factor was complete. The request used Carlos's id. The record
does not test whether a different id could be substituted after another user's
password step.

## Lab completion

The `/my-account?id=carlos` response returned Carlos's account page. The lab
was completed without a valid 2FA code.

## Related notes

- [Two-factor step bypass](../../../techniques/creds/2fa-step-bypass.md)
- [Web authorization and account recovery](../../../../defensive/techniques/web-access-control.md)
- [Login query security review](../../../../defensive/playbooks/login-query-review.md)
- [Burp Suite HTTP history for traffic review](../../../../defensive/tools/burp-http-history.md)
