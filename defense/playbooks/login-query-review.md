# Login query security review

<!-- tags: login flow, login security, authentication, SQL injection, credential checks, sessions, regression testing -->

Review account lookup, credential verification and session creation as separate checks in the login flow.

## Review checks

1. Read the login handler and confirm that it binds account identifiers as query parameters.
2. Follow the successful login path in the code. Confirm that password verification succeeds before a session is issued or a role is loaded.
3. Use synthetic accounts in a test environment. Verify that a correct password succeeds and that an incorrect password, an unknown account and a simulated database error fail without issuing an authenticated session.
4. Correlate the response with server logs or recorded QA traffic. Record the expected and actual session state while keeping submitted passwords and session tokens out of the evidence.

## References

- [SQL injection in login queries](../techniques/sql-login-query.md)
- [Burp Suite HTTP history for traffic review](../tools/burp-http-history.md)
