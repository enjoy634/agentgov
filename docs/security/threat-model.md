# Threat model (draft)

Status: draft revised after Week 7. This is a working document, not a security certification.
Weeks 3–5 implemented policy enforcement, approvals, RBAC, quotas, audit logs, an optional Docker
sandbox, an evaluation harness with committed baselines, and a minimal admin/project-key console;
see [Week 3 summary](../week3-summary.md) and [Week 5 summary](../week5-summary.md) for evidence and
limits. Week 6 adds opt-in OpenTelemetry tracing and Prometheus metrics; Week 7 adds fail-closed
restart reconciliation, pattern/literal secret redaction for stored data and logs, and process-kill
E2E tests. The telemetry and restart rows below reflect their current defaults and limits.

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
| Prompt injection drives tool misuse | A repo README tells the agent to exfiltrate secrets | **Implemented:** policy is enforced on structured tool calls outside the model for tool, command regex, path prefix, and file operation; calls may require approval or be denied; tool outputs are untrusted. Network-host conditions and default-deny policies are not implemented. |
| Approval bypass | Model retries with slightly different arguments after denial; a stale approval is replayed after a crash | **Implemented in part:** deny rejects the pending batch; approvals bind to the exact pending batch and single decisions return 409; startup reconciliation rejects pending approvals and marks orphaned sessions `error` after a restart. Per-action approvals and re-evaluating policy when an already-approved batch resumes are not implemented. |
| Sandbox escape | Agent exploits container or mounted host paths | **Implemented in part:** optional DockerWorkspace per-session Agent Server, non-root tool user (uid 10001), and no host workspace mount by default. No per-container CPU/memory limits or network policy yet; default local mode still runs tools on the host. |
| Secret leakage | Keys appear in prompts, logs, events, or workspace | **Implemented in part:** project API keys are stored as SHA-256 hashes and shown once; runtime event payloads, approval action snapshots, audit details, and logs are passed through pattern + known-secret redaction; LLM span errors store only the exception type. Redaction is not DLP: workspace files, session titles, encoded/obfuscated secrets, and uncovered provider formats are not scrubbed; raw LLM credentials remain part of the Agent Server configuration. |
| Crash/restart replay | A killed gateway replays an orphaned in-flight conversation or executes a pending approval that was never re-validated | **Implemented:** startup reconciliation marks sessions left `running`/`waiting_for_confirmation` as `error`, rejects pending approvals with an audit record, emits an explanatory `runtime_error`, and quarantines SDK state. Interrupted work is not replayed; the operator starts a fresh turn. Sandbox containers from a hard-killed gateway may remain orphaned and require external cleanup. |
| Audit tampering | Operator deletes evidence of a denied action | **Implemented in part:** append-only `audit_logs` table with a service-level write path and owner-only read API; no update/delete API. Database-level immutability, export, signing, and logging of every policy denial/auth failure are not implemented. |
| Cross-project access | Tenant A reads tenant B's session or dataset | **Implemented:** project-scoped queries, project API-key roles, admin-key separation, and 403 tests. |
| Resource exhaustion | Long-running or runaway sessions burn budget | **Implemented in part:** project quotas for total sessions, concurrent active sessions, tokens, and cost; token/cost quota checks happen before each run. In-run hard caps and timeouts are not implemented yet. |
| Evaluation cheating | Agent edits tests or scoring code | **Implemented in part:** hidden tests and canonical visible tests are written from `scoring_files` after the agent finishes, and pytest runs with `--noconftest`. Evaluation still runs the agent on the host with no sandbox isolation, so this is mitigation rather than a guarantee; synthetic mini-tasks and manual review remain part of the control. |
| Supply chain | Compromised MCP server or dependency | Pinned versions and lockfile, dependency review, least-privilege tool config |
| Data exposure via telemetry | Prompts or code sent to third-party observability | **Implemented in part:** tracing is off by default, uses a local JSONL sink unless an OTLP/Langfuse endpoint is explicitly configured, and AgentGov's span attributes omit prompts, tool output, and exception text. `/metrics` is unauthenticated (bind/restrict network access) and contains no prompts or secrets. Redaction is applied to stored events, audit details, and logs, not to the prompt that is intentionally sent to the configured model provider; external trace-backend data handling and the SDK's own optional tracing remain out of scope. |

## Authentication and authorization (Week 3 state)

- Project API keys are high-entropy tokens stored as SHA-256 hashes and shown once; the admin key
  bootstraps projects and project keys.
- Roles: `owner`, `member`, `viewer`. Approving a pending batch currently requires `member` or
  `owner`; a separate approver permission is not implemented yet.
- All project resources are scoped by project; IDs are not authorization.
- Project creation, API-key create/revoke, policy-rule create/update/delete, quota updates, and
  approval decisions are audited. Every policy denial and auth failure is not yet in the audit log.

## Out of scope for the first 8 weeks

- Multi-region and hard multi-tenant isolation guarantees.
- Compliance certifications (SOC 2, ISO 27001).
- Malicious model providers.

## Reporting

Please do not open public issues for vulnerabilities; see [SECURITY.md](../../SECURITY.md).
