# Burp Suite HTTP history for traffic review

<!-- tags: API, Burp Suite, proxy, HTTP history, capture, logs, traffic -->

HTTP history records requests and responses that passed through Burp Proxy so QA traffic can be compared with the expected contract.

## Review workflow

1. Open HTTP history from an approved QA session and filter by host and method.
2. Compare the method, route, response status, and response fields with the contract. Record any method listed in an `Allow` header that is missing from the deployed inventory. Check unexpected authorization outcomes against service logs and verify the persisted state for write operations.
3. Redact cookies, tokens, personal data and unneeded request bodies before recording evidence.

## Compare captured login responses

In HTTP history, select the failed responses from the synthetic QA cases and send the responses to Comparer. Compare them by bytes to catch small differences in text or punctuation. Check status and redirect headers in the original responses, and account for per-request values before classifying a difference as a disclosure.

To compare two saved response bodies offline, redact sensitive fields consistently and save the synthetic QA bodies as `unknown-account.txt` and `incorrect-password.txt`.

<!-- cmd: cross-platform -->
```bash
git diff --no-index -- unknown-account.txt incorrect-password.txt
```

Exit status `0` means the bodies match, and `1` means Git found a difference. A body comparison covers wording and punctuation. Check the status and headers separately.

## References

- [PortSwigger HTTP history](https://portswigger.net/burp/documentation/desktop/tools/proxy/http-history)
- [PortSwigger Burp Comparer](https://portswigger.net/burp/documentation/desktop/tools/comparer)
- [Login failure response checks](../playbooks/login-query-review.md#compare-login-failure-responses)
- [API review playbook](../playbooks/api-security-review.md)
- [API route and version inventory](../techniques/api-inventory.md)
