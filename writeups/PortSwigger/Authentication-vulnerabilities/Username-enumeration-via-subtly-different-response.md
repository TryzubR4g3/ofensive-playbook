# Username enumeration via subtly different responses

<!-- brain:report -->
- **Platform** PortSwigger Web Security Academy
- **Source status** Documented

## Report overview

A subtle difference in the login error revealed a valid username. The account used a predictable password, and signing in through the browser completed the lab.

## Defensive takeaways

- Use one public failure message across login failure paths. Match the exact wording, case, and punctuation.
- Check the response body and HTTP behavior using synthetic accounts. Apply login throttling to limit repeated guesses.

## Defensive references

- [Username enumeration through authentication responses](../../../defense/techniques/username-enumeration.md)
- [Login query security review](../../../defense/playbooks/login-query-review.md#compare-login-failure-responses)
- [Burp Suite HTTP history for traffic review](../../../defense/tools/burp-http-history.md#compare-captured-login-responses)

<!-- /brain:report -->

> This lab is subtly vulnerable to username enumeration and password brute-force attacks. It has an account with a predictable username and password, which can be found in the following wordlists: 

## Navigate to the login page and capture the POST request in Burp Suite

### Review the username responses in Intruder

The captured request was sent to Burp Intruder. The username checks used Sniper with the `username` value selected.

### Check the error text with Grep - match

After the username checks, the case-sensitive Grep - match filter used `Invalid username or password.`. One response differed for the username `asterix`.

The different error exposed account existence before authentication. The later browser sign-in confirmed the separate impact of the predictable password.

## Review the password responses in Intruder

The password checks used Grep - match with `Invalid username or password`. The password identified was `taylor`.

### Check the browser sign-in

The browser sign-in succeeded.

## Lab completion

The successful sign-in completed the lab.

## Related notes

- [Attack analysis of login response discrepancies](../../../techniques/creds/login-response-discrepancies.md)
