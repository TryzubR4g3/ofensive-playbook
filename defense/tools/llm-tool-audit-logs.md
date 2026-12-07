# LLM tool audit log review

<!-- tags: LLM, tool calling, telemetry, audit logs, correlation, authorization, evidence -->

Review gateway, tool dispatcher, and downstream service events together to determine whether a requested action was authorized, attempted, and committed.

## Review workflow

1. In the approved log viewer, filter by the application request ID or trace ID. Narrow the time range to the recorded interaction.
2. Match the tool name, operation, resource identifier, caller identity, authorization decision, and service result. Check persisted state when the service result only records acceptance or a generic success status.
3. Record the event identifiers, timestamps, and expected policy outcome. Redact secrets and personal data from shared evidence. Capture prompt or tool arguments only when they are necessary for the investigation and permitted by the logging policy.

## References

- [Evidence handling and artifact review](../techniques/evidence-handling.md)
- [LLM tool permissions and excessive agency](../techniques/llm-tool-authorization.md)
- [LLM tool and content security review](../playbooks/llm-integration-review.md)
