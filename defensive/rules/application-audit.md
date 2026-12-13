# Application decisions worth investigating

Use the [Wazuh XML](wazuh/application-audit.xml) or the disabled
[Elastic Security bundle](elastic/detections.ndjson) for trusted application
audit logs. These are proposed signals derived from case outcomes. The
writeups do not contain this telemetry. An ordinary HTTP access log cannot
tell which subject a token belongs to or who sets a price.

## Required event fields

Emit one JSON object per completed decision from the service that owns
the state. Use the same nested fields for the Wazuh JSON decoder and
for the Elastic index pattern `logs-bb.audit-*`. Map the fields under
`bb` as keywords. Values are case-sensitive strings. For example, a test
reset that affected a different account would emit the following record.

```json
{"bb":{"schema":"audit-v1","action":"password.reset","outcome":"success","subject":"mismatch"}}
```

Derive the match or permission result from server-side records. Never
accept these fields from a client. Keep passwords, reset tokens, session
cookies, one-time codes and uploaded content out of the audit stream.
For investigation, keep a non-secret request ID, service name and UTC
timestamp alongside the decision.

## Signals and case evidence

Every row requires `bb.schema` equal to `audit-v1` and `bb.outcome` equal to
`success`. Success means the protected action actually took effect. A denial
is a useful control event. Missing fields mean the decision is unknown.
The final column gives the start of the corresponding Elastic rule ID.

| Source case | bb.action | Additional condition | Wazuh | Elastic |
|---|---|---|---|---|
| [Protected page before MFA](../../offensive/writeups/PortSwigger/Authentication-vulnerabilities/2FA-simple-bypass.md) | `mfa.session` | `bb.mfa=pending` | 110211 | cca7f8d7 |
| [Challenge recipient mismatch](../../offensive/writeups/PortSwigger/Authentication-vulnerabilities/2FA-broken-logic.md) | `mfa.challenge` | `bb.subject=mismatch` | 110212 | 866eef4a |
| [Reset target mismatch](../../offensive/writeups/PortSwigger/Authentication-vulnerabilities/Password-reset-broken-logic.md) | `password.reset` | `bb.subject=mismatch` | 110213 | 71af97c2 |
| [Server-owned discount](../../offensive/writeups/PortSwigger/api/Exploiting-a-mass-assignment-vulnerability.md) | `cart.purchase` | `bb.discount_source=client` | 110214 | 60a5ccf7 |
| [Account deletion](../../offensive/writeups/PortSwigger/api/Exploiting-an-API-endpoint-using-documentation.md) | `account.delete` | `bb.permission=denied` | 110215 | ea66a981 |
| [Product price change](../../offensive/writeups/PortSwigger/api/Finding-and-exploiting-an-unused-API-endpoint.md) | `product.update` | `bb.permission=denied` | 110216 | b18dd963 |
| [Avatar configuration upload](<../../offensive/writeups/PortSwigger/Web-shell-upload via-extension-blacklist-bypass.md>) | `avatar.store` | `bb.file_class=directory_override` | 110217 | 4fe6d18b |

## Review a match

- Only emit `mfa.session` for access to a page that requires MFA. Verify
  the policy in force at the time and review any approved grace period.
  For a challenge or reset, compare the authenticated or token-bound subject
  with the recipient. Check approved delegation before escalating.
- For a purchase, recalculate the final price using the promotion record.
  A customer choosing an approved promotion still has a server-set discount.
- For a deletion or price change, compare the committed result with an
  independent authorization decision for the same actor, operation and
  resource. Check policy replication delays and administrative exceptions.
- For avatars, classify the final stored name using the server's naming
  rules. Confirm that the object reached the serving directory. A file in
  quarantine belongs in a separate event. Check whether the web server
  honored a per-directory configuration before assessing impact.

See the guidance on [web access and recovery](../techniques/web-access-control.md),
[API permissions](../techniques/api-function-authorization.md),
[property ownership](../techniques/api-mass-assignment.md) and
[upload isolation](../techniques/file-upload.md).
