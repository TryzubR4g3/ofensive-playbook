# Login throttling and trusted client identity

<!-- tags: authentication, login throttling, password change, brute-force protection, account lockout, reverse proxy, forwarded headers, authentication logs -->

Login throttling depends on trusted account and client signals and consistent failure accounting. Review how the edge and application exchange client identity and where the limiter stores its state.

## Signals

- The application makes throttling decisions from a client-supplied forwarding header.
- Authentication events for one account change the failure counters for a different account.
- Failed logins, limit decisions, and account lockouts lack a common request identifier in edge and application logs.

## Mitigation

At the ingress proxy, replace untrusted forwarding metadata with values derived from the connection and the configured proxy chain. Restrict direct access to the application. Apply limits using account and trusted network signals. Keep account counters isolated, define which events clear them, and return a failure response that preserves account privacy.

## Password change controls

For a self-service change, derive the account from the active session.
Reject a conflicting account name before checking credentials. Verify the
current password for the session owner and apply an attempt limit to that
verification. A limit enforced only at sign-in leaves this check unprotected.

Record the request ID, a pseudonymous actor ID, whether the submitted
identity matched the session, the decision and the rate-limit outcome.
Keep passwords, cookies and raw form bodies out of the logs. Investigate
repeated identity mismatches or failed checks followed by a successful
sign-in. Confirm any password update separately in the account audit trail.

## References

- [OWASP password change guidance](https://cheatsheetseries.owasp.org/cheatsheets/Authentication_Cheat_Sheet.html#change-password-feature)
- [OWASP guidance on sensitive log data](https://cheatsheetseries.owasp.org/cheatsheets/Logging_Cheat_Sheet.html#data-to-exclude)
- [OWASP login throttling](https://cheatsheetseries.owasp.org/cheatsheets/Authentication_Cheat_Sheet.html#login-throttling)
- [RFC 7239 header validity and integrity](https://www.rfc-editor.org/rfc/rfc7239.html#section-8.1)
- [Login query security review](../playbooks/login-query-review.md)
- [Caido HTTP history for evidence review](../tools/caido-http-history.md)
- [Username enumeration through authentication responses](username-enumeration.md)
