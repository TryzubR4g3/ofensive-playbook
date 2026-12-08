# Username enumeration via different responses

<!-- brain:report -->
- **Platform** PortSwigger Web Security Academy
- **Source status** Documented

## Report overview

The login form exposed whether a username existed through differences in its failed sign-in responses. A distinct password error confirmed the username, and a successful sign-in completed the lab.

## Defensive takeaways

- Return the same public sign-in failure for an unknown account and an incorrect password.
- Check the entire response, including its body, status, and redirects. Apply login throttling to limit repeated guesses.

## Defensive references

- [Username enumeration through authentication responses](../../../defense/techniques/username-enumeration.md)
- [Login query security review](../../../defense/playbooks/login-query-review.md#compare-login-failure-responses)
- [Burp Suite HTTP history for traffic review](../../../defense/tools/burp-http-history.md#compare-captured-login-responses)

<!-- /brain:report -->

## Go to the login page and capture the request in Burp Suite

The captured `POST /login` request shows the username and password fields sent to the server.

```http
POST /login HTTP/1.1

Host: 0a2200740474f3f283c896f8009c005c.web-security-academy.net

Cookie: session=T7sW8e0rdLyN8NYTM7hByqZOTvnXVuH6

User-Agent: Mozilla/5.0 (X11; Linux x86_64; rv:140.0) Gecko/20100101 Firefox/140.0

Accept: text/html,application/xhtml+xml,application/xml;q=0.9,*/*;q=0.8

Accept-Language: en-US,en;q=0.5

Accept-Encoding: gzip, deflate, br

Referer: https://0a2200740474f3f283c896f8009c005c.web-security-academy.net/login

Content-Type: application/x-www-form-urlencoded

Content-Length: 21

Origin: https://0a2200740474f3f283c896f8009c005c.web-security-academy.net

Upgrade-Insecure-Requests: 1

Sec-Fetch-Dest: document

Sec-Fetch-Mode: navigate

Sec-Fetch-Site: same-origin

Sec-Fetch-User: ?1

Priority: u=0, i

Te: trailers

Connection: keep-alive

username=a&password=a
```


### Check the username responses

The username checks in Burp Intruder showed a different response length for `auto`. The browser confirmed that the application returned a password error for this username.

```html
<p class=is-warning>Incorrect password</p>
```

The response length flagged the difference. The password error explained why it mattered by revealing that the application had recognized the username before granting access.

### Check the password responses

With a valid username identified, the password checks also returned a response with a distinct length. The response for `ranger` had a length of 186.

## Lab completion

The browser sign-in succeeded and completed the lab.

## Related notes

- [Attack analysis of login response discrepancies](../../../techniques/creds/login-response-discrepancies.md)
