# Two-factor step bypass

A login flow can verify a password and then fail to require the second factor
before it serves an authenticated resource. The password step creates a
session, but the server does not bind that session to a completed second
factor. A direct request to the account page then skips the code check.

## When to Use

- The login form redirects to a second page for a code, but account pages are
  reachable after the password step.
- The session created by the password step is accepted by protected pages.
- The account identifier is in the URL or request and is not bound to the
  second-factor state.

## Prerequisites

- A valid password for the target account, or a test account for mapping.
- A session created by the password step.
- The target account identifier and authorization to test the target.

## How It Works

The password check creates a partial session. The application should mark it
as "password verified, second factor pending" and reject every protected
resource until the code check succeeds. If the protected route only checks
that a session exists, the attacker can skip the `/login2` request.

If the route also trusts an account identifier from the URL, the attacker can
change that identifier and reach another account after completing only the
password step. The second factor is enforced on the server when the route
checks the session state and the requested account together.

## Payload / Steps

1. Sign in with the test account and observe the redirect to the code page.
2. Do not submit a code. Request the account page directly.
3. Repeat the password step with the target account and request that account's
   page.

```http
GET /my-account?id=carlos HTTP/2
Cookie: session=<session-after-password-step>
```

See [2FA simple bypass](../../writeups/PortSwigger/Authentication-vulnerabilities/2FA-simple-bypass.md)
for the recorded requests.

## Variants

| Variant | When | Notes |
|---|---|---|
| Skip the code route | Protected pages do not check pending state | Direct request to the account page |
| Change the account id | Object authorization is missing after the password step | The recorded case uses the matching id |
| Reuse a partial session | The session is promoted before the code check | Compare cookies before and after `/login2` |

## Defensive Note

Do not issue an authenticated session until the second factor succeeds. Bind
the completed factor to the session and to the account. Check authorization on
every protected route, including the account identifier in the request. Hide
or remove the partial session if the code step is abandoned.

## Related

- [2FA simple bypass](../../writeups/PortSwigger/Authentication-vulnerabilities/2FA-simple-bypass.md)
- [Web authorization and account recovery](../../../defensive/techniques/web-access-control.md)
- [Login query security review](../../../defensive/playbooks/login-query-review.md)
- [Burp Suite HTTP history for traffic review](../../../defensive/tools/burp-http-history.md)
