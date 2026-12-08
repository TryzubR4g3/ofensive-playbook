# Username enumeration through login response discrepancies

Account enumeration occurs when a public login failure exposes whether an account exists. This crosses the authentication boundary before the requester proves control of an account.

## When to Use

- Review a lab record where failed logins produced noticeably different messages or response lengths.
- Review a case where messages look similar in the browser, but the captured evidence shows a difference in the underlying text.

## How It Works

The application returns information about its account lookup in the public failure response. A different response length can point to a difference in the response body. Exact wording, case, or punctuation can still reveal account state when the text looks similar on screen. When the observable difference is response time, the underlying condition may be unequal work on failure paths.

Account discovery and successful authentication are separate outcomes. In the PortSwigger cases, the failure differences disclosed a valid account. Successful browser sign-ins also depended on valid credentials.

## Defensive Note

Use the same public failure response for account lookup failures and incorrect passwords. Verify exact response text and HTTP behavior with synthetic accounts, and throttle repeated failed sign-ins.

## Related

- [Username enumeration via different responses](../../writeups/PortSwigger/Authentication-vulnerabilities/Username-enumeration-via-different-responses.md)
- [Username enumeration via subtly different responses](../../writeups/PortSwigger/Authentication-vulnerabilities/Username-enumeration-via-subtly-different-response.md)
- [Username enumeration via response timing](../../writeups/PortSwigger/Authentication-vulnerabilities/Username-enumeration-via-response-timing.md)
- [Defensive controls for username enumeration](../../defense/techniques/username-enumeration.md)
- [Compare captured login responses](../../defense/tools/burp-http-history.md#compare-captured-login-responses)
