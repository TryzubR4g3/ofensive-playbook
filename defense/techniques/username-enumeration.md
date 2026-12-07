# Username enumeration through authentication responses

<!-- tags: username enumeration, account enumeration, authentication, login errors, response discrepancy, CWE-204 -->

Login failure responses can disclose whether an account exists before the requester authenticates. Treat account existence as internal state at the public authentication boundary.

## Signals

- Failed sign-ins differ by error text, punctuation, body structure or length, status, or redirect destination depending on whether the account exists.
- Public messages match, but the server does substantially different work depending on account existence.
- Authentication logs show repeated failures across many account identifiers or repeated failures against one account. Correlate by source and time window before classifying the activity.

## Mitigation

Use the same public response for unknown accounts, incorrect passwords, and locked or disabled accounts. Check the HTTP response and the rendered message. Use equivalent credential-verification work on comparable failure paths to reduce timing differences. Keep detailed failure reasons in restricted logs and omit passwords and session values. Apply login throttling and monitor repeated failures.

## References

- [OWASP authentication responses and error messages](https://cheatsheetseries.owasp.org/cheatsheets/Authentication_Cheat_Sheet.html#authentication-and-error-messages)
- [MITRE CWE-204 observable response discrepancy](https://cwe.mitre.org/data/definitions/204.html)
- [Login query security review](../playbooks/login-query-review.md#compare-login-failure-responses)
- [Burp Suite HTTP history for traffic review](../tools/burp-http-history.md#compare-captured-login-responses)
