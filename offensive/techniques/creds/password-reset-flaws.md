# Password reset and change flaws

Account recovery and password change are separate authentication paths. Both
can bypass the login control when they trust a client-supplied account name, a
request header or a token that is not bound to its account.

## When to Use

- A reset link carries a username, email or account identifier beside the token.
- A reset email link changes when the request carries `X-Forwarded-Host`,
  `Forwarded` or a modified `Host` header.
- A password change form accepts an account identifier from the body while the
  user is signed in.
- The reset endpoint returns a different response for a valid, expired or
  mismatched token.

## Prerequisites

- Access to the reset or change form and a test account.
- For poisoning, a listener or exploit server that records incoming requests.
- Authorization to test the target account.

## How It Works

A reset token is a bearer secret. The server must store the account that the
token was issued for and use that stored value when it saves the new password.
If the handler reads `username` from the same request, the attacker can pair a
valid token with another account.

The reset email contains an absolute URL. If the application builds the host
from a request header, an attacker can make the link point at a controlled
host. The victim clicks the link, and the token appears in the attacker's
request log. A trusted ingress proxy must overwrite forwarding headers, and the
application must use a configured public URL.

A password change must also require the current password and apply throttling.
Without a limit, an attacker can test candidate passwords through the change
form.

For a signed-in change, compare the account named by the form with the
session owner recorded by the application. In the PortSwigger case, the
successful sign-in confirmed account access. Establishing that the password
itself changed would require a separate record of a successful update.

## Payload / Steps

1. Request a reset for the test account and inspect the link for account fields.
2. Submit the token with another username and a new password.
3. For a poisoning test, send the reset request with a controlled forwarding
   host and read the token from the listener log.
4. Replay the token and confirm whether the password change succeeds.

```http
POST /forgot-password HTTP/1.1
Host: target.example
X-Forwarded-Host: listener.example

username=victim
```

See [the reset logic case](../../writeups/PortSwigger/Authentication-vulnerabilities/Password-reset-broken-logic.md)
and [the poisoning case](../../writeups/PortSwigger/Authentication-vulnerabilities/Password-reset-poisoning-via-middleware.md)
for the recorded requests.

## Variants

| Variant | Observable signal | What to test |
|---|---|---|
| Token not bound to account | The reset form posts a username | Replay a token with another username |
| Host header poisoning | The email link host follows a request header | Set the header to a listener |
| Weak token | Short, sequential or reusable value | Compare tokens and reuse one twice |
| Change without current password | The form omits or ignores the current password | Submit a new password from a live session |

## Defensive Note

Store the account on the reset token and ignore account fields from the reset
submission. Use single-use, short-lived tokens with enough entropy. Build links
from a configured canonical host, and accept forwarding headers only from the
trusted ingress. Require the current password for a signed-in change and limit
both flows per account and per client.

## Related

- [Password reset broken logic](../../writeups/PortSwigger/Authentication-vulnerabilities/Password-reset-broken-logic.md)
- [Password reset poisoning via middleware](../../writeups/PortSwigger/Authentication-vulnerabilities/Password-reset-poisoning-via-middleware.md)
- [Password brute-force via password change](../../writeups/PortSwigger/Authentication-vulnerabilities/Password-brute-force-via-password-change.md)
- [Web authorization and account recovery](../../../defensive/techniques/web-access-control.md)
- [Password change regression checks](../../../defensive/playbooks/login-query-review.md#review-password-changes)
- [Credential exposure prevention](../../../defensive/techniques/secret-handling.md)
- [Login query security review](../../../defensive/playbooks/login-query-review.md)
