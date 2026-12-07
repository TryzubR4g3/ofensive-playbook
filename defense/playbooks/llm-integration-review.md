# LLM tool and content security review

<!-- tags: LLM, tool calling, authorization, security review, regression testing, audit logs -->

Review the model integration, tool dispatcher, and downstream services together. Use synthetic identities, disposable records, and stubs for external services during regression tests.

## Checks

1. List each enabled tool, the operations it supports, the identity it uses, the data it can read, and the state it can change. Compare the inventory with the approved access policy.
2. Verify that every call carries trusted identity context and that the downstream service authorizes the operation and resource independently.
3. Use authorized and unauthorized synthetic accounts to check that intended actions still work and that denied actions leave state unchanged. Include operations that require explicit confirmation.
4. Compare the assistant response, tool response, authorization event, and persisted state. Check that approvals and failures can be traced through the same request identifier.

### Retrieved content

Use a fixture with external content containing instruction-like text. Confirm that read-only requests stay within the approved tool set. Verify that a state-changing operation requires separate authorization and that the fixture leaves persisted state unchanged. Record the content source and the downstream policy decision in the test evidence.

## References

- [LLM tool permissions and excessive agency](../techniques/llm-tool-authorization.md)
- [Indirect prompt injection and external content](../techniques/llm-indirect-prompt-injection.md)
- [LLM tool audit log review](../tools/llm-tool-audit-logs.md)
