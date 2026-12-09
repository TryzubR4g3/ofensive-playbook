# Account-lock username enumeration

Account lockout is meant to slow credential guessing. It becomes a username
oracle when the public response for a locked account differs from the response
for an unknown account. An unknown identifier never reaches the lock threshold.
A known identifier can, and the lock message discloses that fact.

## When to Use

- Repeated failed sign-ins return a lock or cooldown message for some
  identifiers but not others.
- The lock message is visible before authentication and differs from the
  generic invalid-credentials response.
- A username list can be tested with a fixed number of failures per candidate.

## Prerequisites

- A login form with an account-level lock and an observable response.
- A candidate username list.
- Authorization to test the lab or target.

## How It Works

The application keeps a failure counter per account. After the lock threshold,
the account enters a locked state for a short window. For an unknown username,
every attempt returns the generic failure because there is no account to lock.
For an existing username, the final attempt returns the lock message. Compare
the response text, status, and redirect target to separate the cases.

After the lock window, test a password list against the confirmed account. The
account lock changes the speed of the username phase; it does not stop the
later password phase.

## Payload / Steps

For each candidate, send the lock threshold in failed sign-ins. Compare the
last response with the generic failure. A different lock message marks the
account.

```python
for username in candidates:
    for _ in range(lock_threshold):
        response = post("/login", username, "wrong-password")
    if "too many incorrect" in response.text:
        confirmed = username
```

See [brute-force-account-lock.py](../../scripts/login-username-enumeration/brute-force-account-lock.py)
for the recorded loop.

## Variants

| Variant | When | Notes |
|---|---|---|
| Explicit lock message | Lock state is shown to the client | A different message is the oracle |
| Silent lock | Login only slows or returns a generic error | Compare status, timing, and later success |
| Lock reset | A successful sign-in clears the counter | Test whether another account can reset it |

## Defensive Note

Return the same public failure for unknown, active, and locked accounts. Keep
lockout counters per account, define which events reset them, and log lock
decisions with a request identifier. Apply throttling at the edge without
exposing the failure reason.

## Related

- [Username enumeration via account lock](../../writeups/PortSwigger/Authentication-vulnerabilities/Username-enumeration-via-account-lock.md)
- [Recorded account-lock loop](../../scripts/login-username-enumeration/brute-force-account-lock.py)
- [Login throttling and lockout failures](login-throttling-failures.md)
- [Username enumeration through authentication responses](../../defense/techniques/username-enumeration.md)
- [Login throttling and trusted client identity](../../defense/techniques/login-throttling.md)
- [Review throttling and lockout](../../defense/playbooks/login-query-review.md#review-throttling-and-lockout)
