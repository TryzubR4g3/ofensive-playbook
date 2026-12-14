# Caido HTTP history for evidence review

<!-- tags: Caido, HTTP history, HTTPQL, password change, authentication, evidence review, audit logs -->

Use saved QA traffic in Caido to match an HTTP response to its request. For a password change, check the application audit trail separately to establish which account the server authorized and whether it saved an update.

## Review a recorded exchange

1. Select the request and its associated response in **HTTP History**. Record the test run, timestamp, method, route and request ID when available. Keep separate lab instances in separate timelines.
2. Record the status, redirect destination and visible message from that exchange. If the evidence contains only an HTML fragment, leave the status unknown. A filtered view can omit exchanges, so check the original row before drawing a conclusion.
3. Match the request ID to an application event. Check the session owner, the account decision and the result of the credential update. If the records cannot be paired, label the association as unconfirmed.
4. Save only the fields needed for review. Remove passwords, cookies, tokens, raw form bodies and personal identifiers from shared QA material.

## Interpret the evidence

| Observation | Supported conclusion |
|---|---|
| A response redirects to the login page | The browser was directed to sign in. The redirect alone cannot establish session invalidation. |
| A form shows a validation warning | The page displayed an error. Check the server event for the reason. |
| The audit trail records a successful sign-in | The account authenticated. A password update needs its own successful write event. |

## References

- [Caido HTTP History](https://docs.caido.io/app/quickstart/http_history.html)
- [OWASP logging guidance](https://cheatsheetseries.owasp.org/cheatsheets/Logging_Cheat_Sheet.html)
- [Password change regression checks](../playbooks/login-query-review.md#review-password-changes)
- [Login throttling and trusted client identity](../techniques/login-throttling.md)
- [Burp Suite HTTP history for traffic review](burp-http-history.md)
