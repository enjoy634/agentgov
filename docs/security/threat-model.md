# Threat model (draft)

Status: draft for weeks 1–8. This is a working document, not a security certification.
It will be revised when the policy engine and sandbox integration land (week 3).

## Assets

1. Source code and files inside agent workspaces.
2. Model provider and tool credentials.
3. The host and cluster running the gateway, database, and sandboxes.
4. Audit logs, evaluation datasets, and result reports.
5. Availability and budget of the platform (tokens, concurrency, compute).

## Actors and entry points

- External API clients holding (or guessing) API keys.
- LLM output, including prompt-injected instructions from repository files, issues, web pages, and tool results.
- Malicious or compromised tools, MCP servers, and dependencies.
- Operators/approvers using the console (mistakes and approval fatigue).

## Threats and mitigations

| Threat | Example | Mitigation (planned unless marked implemented) |
|---|---|---|
| Prompt injection drives tool misuse | A repo README tells the agent to exfiltrate secrets | Policy is enforced on structured tool calls outside the model; suspicious calls require approval or are denied; tool outputs are treated as untrusted data |
| Approval bypass | Model retries with slightly different arguments after denial | Deny decisions are final for that request; approvals bind to the exact call arguments; downstream re-check before execution |
| Sandbox escape | Agent exploits container or mounted host paths | Ephemeral containers, non-root, no host mounts, dropped capabilities, resource limits; never run agent code in the gateway process |
| Secret leakage | Keys appear in prompts, logs, events, or workspace | Runtime injection, redaction in logs/events, no secrets in workspace files, scoped short-lived credentials |
| Audit tampering | Operator deletes evidence of a denied action | Append-only audit table, restricted write path, export/signing planned |
| Cross-project access | Tenant A reads tenant B's session or dataset | Project-scoped queries; API key scoping and RBAC **[planned week 3]**; tests for 403/404 behavior |
| Resource exhaustion | Long-running or runaway sessions burn budget | Per-session and per-project token/time/concurrency quotas; timeouts and cancellation |
| Evaluation cheating | Agent edits tests or scoring code | Evaluation runs in a clean environment; scorer/tests are outside the agent's write scope; results reviewed |
| Supply chain | Compromised MCP server or dependency | Pinned versions and lockfile, dependency review, least-privilege tool config |
| Data exposure via telemetry | Prompts or code sent to third-party observability | Payload capture off by default; opt-in scrubbed export; self-hostable telemetry |

## Authentication and authorization (week 3 target)

- API keys are stored hashed (e.g., Argon2id) and shown once.
- Roles: `owner`, `member`, `viewer`; approver capability is a permission, not a role name.
- All project resources are scoped by project; IDs are not authorization.
- Admin and policy changes are audited.

## Out of scope for the first 8 weeks

- Multi-region and hard multi-tenant isolation guarantees.
- Compliance certifications (SOC 2, ISO 27001).
- Malicious model providers.

## Reporting

Please do not open public issues for vulnerabilities; see [SECURITY.md](../../SECURITY.md).
