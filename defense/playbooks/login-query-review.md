# Login query security review

<!-- tags: login flow, login security, authentication, SQL injection, credential checks, sessions, regression testing -->

Review account lookup, credential verification and session creation as separate checks in the login flow.

## Review checks

1. Read the login handler and confirm that it binds account identifiers as query parameters.
2. Follow the successful login path in the code. Confirm that password verification succeeds before a session is issued or a role is loaded.
3. Use synthetic accounts in a test environment. Verify that a correct password succeeds and that an incorrect password, an unknown account and a simulated database error fail without issuing an authenticated session.
4. Correlate the response with server logs or recorded QA traffic. Record the expected and actual session state while keeping submitted passwords and session tokens out of the evidence.

## Compare login failure responses

1. Use synthetic cases for a nonexistent account, a valid account with an incorrect password, and a locked or disabled account.
2. Verify that every failure returns the same public status, redirect behavior, and error text. Compare the response body and relevant headers. Ignore per-request values such as CSRF tokens in the comparison without discarding differences that depend on account state.
3. Check that the login handler performs comparable work on the failure paths. Confirm that throttling and detailed internal logging are available without exposing the failure reason to the client.

## Review throttling and lockout

1. Compare edge and application logs for synthetic login fixtures. Confirm that the application uses the identity established by its configured ingress proxy.
2. With two synthetic accounts, verify that each failed sign-in updates the expected counter and that a successful sign-in on one account leaves the other account's failure state unchanged.
3. Check that nonexistent, active, and locked accounts produce the same public failure response. Review timing samples collected under the same conditions, and compare the distributions alongside server-side traces.

## References

- [SQL injection in login queries](../techniques/sql-login-query.md)
- [Username enumeration through authentication responses](../techniques/username-enumeration.md)
- [Login throttling and trusted client identity](../techniques/login-throttling.md)
- [Burp Suite HTTP history for traffic review](../tools/burp-http-history.md)
