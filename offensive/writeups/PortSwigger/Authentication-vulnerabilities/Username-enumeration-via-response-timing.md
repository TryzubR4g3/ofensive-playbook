# Username enumeration via response timing

<!-- brain:report -->
- **Platform** PortSwigger Web Security Academy
- **Source status** Documented

## Report overview

Login responses took longer for an existing username. The login form also displayed a throttling message. The lab was completed after a password candidate returned HTTP `302`.

## Defensive takeaways

- Verify that comparable login failures do comparable work, including credential verification for unknown accounts.
- Compare multiple timing samples from synthetic accounts under the same test conditions. Treat a single slow response as an observation.
- Apply login throttling across account and trusted network signals. Configure the ingress proxy to control client-address metadata.

## Defensive references

- [Username enumeration through authentication responses](../../../../defensive/techniques/username-enumeration.md)
- [Login throttling and trusted client identity](../../../../defensive/techniques/login-throttling.md)
- [Login query security review](../../../../defensive/playbooks/login-query-review.md)
- [Burp Suite HTTP history for traffic review](../../../../defensive/tools/burp-http-history.md)

<!-- /brain:report -->

This lab is vulnerable to username enumeration using its response times. To solve the lab, enumerate a valid username, brute-force this user's password, then access their account page.

> Your credentials: wiener:peter 


## Capture the login request and compare response times

Open the login page and capture a request for the lab account `wiener` in Burp Proxy. The response was faster for an unknown username and slightly slower for the known username. The timing also varied with the password supplied.

### The username checks hit the login limit

Burp Intruder ran the username checks using the lab-provided list. The login form then returned this message.

```text
You have made too many incorrect login attempts. Please try again in 30 minute(s).
```

### Check what the rate limit trusted

The message showed that the lab throttled failed logins. The next Intruder run switched from Sniper to Pitchfork. It used the username list and a numeric list. The limit followed the client address taken from `X-Forwarded-For`, so varying that header gave each request a fresh budget and the run continued. The example request is preserved below.

```http
POST /login HTTP/1.1
X-Forwarded-For: 192.168.1.{numbers_1-254} 
username={usernames}&password=ABCDLongPasswordToTestTheUsername@@@@31231!@#!@
```

### One username stood out in the timing results

The timing recorded for `aix` was `572`, substantially higher than the other results. The unit is unspecified.

### A password candidate returned a redirect

The password checks used the lab-provided list after the rate-limit bypass. The candidate `1234` returned HTTP `302`.

## Lab completion

Signing in as `aix` with `1234` completed the lab.

## Related notes

- [Login query security review](../../../../defensive/playbooks/login-query-review.md)
- [Attack analysis of login response discrepancies](../../../techniques/creds/login-response-discrepancies.md)
