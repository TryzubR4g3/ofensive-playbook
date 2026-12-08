# Username enumeration via account lock

<!-- brain:report -->
- **Platform** PortSwigger Web Security Academy
- **Source status** Limited detail

## Report overview

The lab introduction describes a logic flaw in account locking that exposes account existence. The available record ends at the lab introduction.

## Defensive takeaways

- Use equivalent public failure responses for unknown, active, and locked accounts.
- Record lockout events in restricted authentication logs. Verify that counters belong to the intended account.

## Defensive references

- [Username enumeration through authentication responses](../../../defense/techniques/username-enumeration.md)
- [Login throttling and trusted client identity](../../../defense/techniques/login-throttling.md)
- [Review throttling and lockout](../../../defense/playbooks/login-query-review.md#review-throttling-and-lockout)

<!-- /brain:report -->

## Lab introduction

> This lab is vulnerable to username enumeration. It uses account locking, but this contains a logic flaw. To solve the lab, enumerate a valid username, brute-force this user's password, then access their account page.

Account locking is an enumeration oracle when the locked state is observable. An unknown account never reaches the lock, an existing account can be pushed into it with repeated failures, and the response that announces the lock tells the attacker which case applied.

## Related notes

- [Attack analysis of login throttling failures](../../../techniques/creds/login-throttling-failures.md)
