# SQL injection in login queries

<!-- tags: SQL injection, SQLi, login bypass, authentication, parameterized queries, credential verification, CWE-89 -->

Login code must keep credential input separate from SQL and issue a session only after the credentials are verified.

## Signals

- Authentication input reaches a query assembled with string concatenation or interpolation.
- The login handler treats a database match as proof of identity without a separate credential check.
- A privileged session is recorded without a matching successful credential verification in the application logs.

## Mitigation

Look up the account with a parameterized query. Verify the submitted password against the stored hash using the authentication framework's supported verifier. Create the session and load its privileges from the verified account only after that check succeeds. Return a generic response for failed sign-ins and keep diagnostic details in redacted server logs.

## References

- [OWASP SQL injection prevention](https://cheatsheetseries.owasp.org/cheatsheets/SQL_Injection_Prevention_Cheat_Sheet.html)
- [OWASP authentication guidance](https://cheatsheetseries.owasp.org/cheatsheets/Authentication_Cheat_Sheet.html)
- [Input validation and interpreter boundaries](input-boundaries.md)
- [Login query review playbook](../playbooks/login-query-review.md)
