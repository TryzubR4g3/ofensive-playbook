# Ra2

<!-- brain:report -->
- **Platform** TryHackMe
- **Difficulty** Hard
- **Source status** Limited detail

## Report overview

The record covers the initial port scan. A fuller assessment of exposed services and shares depends on the later observations.

## Defensive takeaways

- Confirm the intended audience for network services and shares, then compare their permissions and reachability with that policy.
- Record the source and timestamp of observed evidence and mark unverified conclusions separately.

## Defensive references

- [Exposed service and share hardening](../../../../defensive/techniques/service-exposure-review.md)
- [Evidence handling and artifact review](../../../../defensive/techniques/evidence-handling.md)

<!-- /brain:report -->

---


**Platform:** TryHackMe  
**Difficulty:** Hard  
**Status:** Incomplete — only the initial full-port scan has been recorded.

## Reconnaissance
```bash
nmap -sS -p- $TARGET -oN silent
```

## Current Stopping Point

This writeup is not complete yet. Only the first TCP sweep has been captured; service enumeration, initial access, privilege escalation, flags, and reusable technique extraction are still pending.

## Related Notes

- [nmap](../../../tools/recon/nmap.md)
