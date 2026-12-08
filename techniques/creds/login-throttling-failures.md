# Login throttling and lockout failures

Login protection relies on trusted client identity and failure state that matches the account or policy being enforced. A shared counter can become ineffective when authentication events on one account change the protection applied to another.

## When to Use

- Review an authentication incident where failure accounting changed after an unrelated successful sign-in.
- Review a lab record where a distinct lockout response disclosed account state to an unauthenticated requester.

## How It Works

IP-based limits and account-based counters protect different scopes. An application can produce the expected block on repeated failures and still clear that protection too broadly. A lockout can also disclose an account's existence through a distinct public error. These are separate effects from the access that follows valid credential verification.

## Defensive Note

Review counter ownership and reset rules, trust origin metadata only through configured ingress proxies, and return a uniform public failure response for unknown and locked accounts.

## Related

- [Broken brute-force protection, IP block](../../writeups/PortSwigger/Authentication-vulnerabilities/Broken-brute-force-protection-IP-block.md)
- [Username enumeration via account lock](../../writeups/PortSwigger/Authentication-vulnerabilities/Username-enumeration-via-account-lock.md)
- [Login throttling and trusted client identity](../../defense/techniques/login-throttling.md)
- [Review throttling and lockout](../../defense/playbooks/login-query-review.md#review-throttling-and-lockout)
