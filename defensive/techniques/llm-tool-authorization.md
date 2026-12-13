# LLM tool permissions and excessive agency

<!-- tags: LLM, excessive agency, tool authorization, least privilege, service identity, approval, OWASP LLM06 -->

An assistant's tool access crosses a trust boundary whenever the application reads data or acts on a downstream service. The service must apply its authorization policy to the authenticated user, the requested action, and the affected resource.

## Signals

- A user-facing workflow can invoke a general-purpose database, system, or administrative interface.
- The tool uses a shared service identity with broader access than the workflow requires.
- A sensitive action succeeded without a matching authorization decision or required approval in the service logs.

## Mitigation

Expose narrowly scoped operations with typed parameters and use a least-privilege service identity. Enforce role, resource ownership, and tenant boundaries at the downstream service. Bind any required confirmation to the authenticated user, operation, and resource, and recheck authorization at execution time. Derive authorization from trusted identity metadata and service policy.

## References

- [OWASP excessive agency](https://genai.owasp.org/llmrisk/llm062025-excessive-agency/)
- [API function-level authorization](api-function-authorization.md)
- [LLM tool and content security review](../playbooks/llm-integration-review.md)
