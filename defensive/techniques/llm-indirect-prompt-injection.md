# Indirect prompt injection and external content

<!-- tags: LLM, indirect prompt injection, retrieved content, product reviews, provenance, OWASP LLM01 -->

Reviews, documents, and other retrieved content enter an assistant as untrusted data. A sensitive action requires independent authorization based on the authenticated caller and the application's policy.

## Signals

- A retrieval-only interaction produces an unexpected request to change state or disclose data.
- Tool calls occur after content is fetched, and logs lack a matching trusted user action or approval.
- The application forwards external content without retaining its source or trust classification.

## Mitigation

Keep provenance with retrieved items and limit read-only workflows to read-only tools. Require explicit confirmation in a trusted interface for sensitive actions and enforce permissions at the service. In tests, verify expected read-only behavior and unchanged downstream state using synthetic content and accounts.

## References

- [OWASP prompt injection guidance](https://genai.owasp.org/llmrisk/llm01-prompt-injection/)
- [LLM tool permissions and excessive agency](llm-tool-authorization.md)
- [LLM tool and content security review](../playbooks/llm-integration-review.md)
