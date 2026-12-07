# Server-side parameter pollution

<!-- tags: API, server-side parameter pollution, SSPP, HTTP parameter pollution, query string, REST path, account recovery, password reset, CWE-235 -->

When an application constructs an internal request, client-provided values can be interpreted as part of the request's parameter structure.

## Signals

- An internal HTTP client builds a query string by concatenating request data.
- The gateway and the internal service handle repeated fields differently.
- Serializer tests show keys outside the contract after a request is constructed.
- An account recovery response contains a reset credential or another value restricted to the recovery channel.

## Mitigation

Use an HTTP serializer with fixed parameter names and typed values. Define cardinality per field and reject ambiguous input at validation. Assert the resulting keys with synthetic request fixtures.

For account recovery, keep the response fields under server control. Bind each reset credential to one account, expire it, invalidate it after use and deliver it through the intended recovery channel. Keep reset credentials out of ordinary API responses and diagnostic logs.

Record validation failures and recovery events under a common request identifier. Include the operation and validation outcome in the audit event. Omit raw recovery credentials, session values, and unnecessary personal data.

For REST paths, assemble the request from a fixed route template. Encode identifiers as individual path segments and check that the canonical route is the intended operation. Apply the same downstream field permissions across supported versions of the API.

## References

- [MITRE CWE-235 for duplicate parameters](https://cwe.mitre.org/data/definitions/235.html)
- [OWASP forgot password guidance](https://cheatsheetseries.owasp.org/cheatsheets/Forgot_Password_Cheat_Sheet.html)
- [API review playbook](../playbooks/api-security-review.md)
- [API route and version inventory](api-inventory.md)
