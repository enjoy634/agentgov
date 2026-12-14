# 4. Enforce governance outside the model

- Status: Accepted
- Date: 2026-12-14

## Context

The platform must let teams constrain what coding agents may do. Model instructions ("never touch
production") can be ignored, paraphrased, or overridden by prompt injection from repository content
or tool output. Approval flows must also survive retries and restarts.

## Decision

Governance is enforced in the gateway/runtime on structured tool-call data before execution:

- A deterministic policy engine evaluates tool name, arguments, paths, and network hosts.
- Outcomes are `allow`, `require_approval`, or `deny`; denials are final for that request.
- Approvals bind to the exact tool call (including arguments) and are single-use and idempotent.
- All decisions and transitions are audit-logged; the model never decides whether a rule applies.

## Consequences

- Policy decisions are testable without an LLM, and adversarial cases become unit tests.
- Approval introduces latency and human load; the evaluation must report approval counts and overhead.
- Shell commands are open-ended; the initial engine will combine argument patterns with sandbox
  restrictions and document its limits rather than claiming complete command parsing.
