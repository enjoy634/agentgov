# Architecture

Status: living design document. Implemented pieces are marked **[implemented]**; everything else is
the plan for weeks 2–8 and must not be described as finished.

## Goals

1. Run coding-agent sessions inside an isolated workspace and make their events observable.
2. Enforce deterministic governance on tool use: allow, deny, or require human approval, per project.
3. Account for resource usage (tokens, cost, concurrency) and keep an append-only audit trail.
4. Measure agent changes reproducibly against a baseline, with a CI-friendly regression gate.
5. Stay embeddable: a clean REST/SSE API and Python package, not a monolith.

## Non-goals (first 8 weeks)

- Billing, multi-region SaaS, and marketplace features.
- Replacing the OpenHands runtime or writing a new LLM client.
- General desktop automation. The first scenario is code tasks (issue fixing, code review).

## System context

```
        ┌──────────────┐        ┌──────────────┐
        │  Operator /  │        │  CI / Eval   │
        │  Web console │        │   runner     │
        └──────┬───────┘        └──────┬───────┘
               │ REST / SSE            │ CLI / API
               ▼                       ▼
        ┌─────────────────────────────────────────┐
        │             AgentGov gateway            │
        │  projects · auth · sessions · policy    │
        │  approvals · quotas · audit · evals     │
        └───────────────┬─────────────────────────┘
                        │ SDK / Agent Server API
                        ▼
        ┌─────────────────────────────────────────┐
        │   OpenHands Software Agent SDK runtime  │
        │   agent loop · tools · MCP · workspaces │
        └───────┬─────────────────────┬───────────┘
                │ tool calls          │ events
                ▼                     ▼
        ┌──────────────┐      ┌────────────────┐
        │ Docker/K8s   │      │ PostgreSQL     │
        │ sandbox      │      │ + telemetry    │
        └──────────────┘      └────────────────┘
```

## Components

### Gateway (FastAPI) — [implemented: health, project CRUD]

- REST resources under `/api/v1`; SSE for session events (planned week 2).
- Owns authentication (API keys hashed at rest, planned week 3), RBAC, and quotas.
- Stores only metadata and derived artifacts; agent workspace files live in the sandbox.
- Settings come from `AGENTGOV_*` environment variables (`agentgov/config.py`).

### Runtime adapter (planned week 2)

- Wraps the OpenHands SDK (`Agent`, `Conversation`, tools, workspaces).
- One session maps to one `Conversation` plus a workspace and a budget.
- Emits normalized events (message, tool call, tool result, approval request, error) to the event
  store and SSE subscribers.
- Isolates the rest of the code from SDK API changes; pin the SDK version in `pyproject.toml`/`uv.lock`.

### Policy engine and approval gateway (planned week 3)

- Rules are evaluated **before** a tool executes, in the gateway, using structured tool-call data —
  never by trusting the model to follow a prompt.
- Rule inputs: tool name, shell command, file path, network host, and project settings.
- Outcomes: `allow`, `require_approval`, `deny`; most specific rule wins (design finalized in week 3).
- Approval interrupts pause the session, notify approvers, and resume exactly once after a decision.
- Every decision and transition is written to an append-only audit log.

### Workspace and sandbox (planned week 3)

- Ephemeral Docker workspace per session, no host filesystem access, resource limits and timeouts.
- Network access is deny-by-default for risky profiles, with explicit per-project allowlists.
- Secrets are injected at runtime and never written into the workspace or event logs.

### Evaluation runner (planned weeks 4–6)

- Dataset: versioned task definitions with a prompt/issue, environment, and a scorer.
- Runner: executes tasks in isolated sessions with bounded concurrency, retries, and cost caps.
- Scorers: test-based (primary for code tasks), exact/regex, and rubric-based LLM judge (with human spot checks).
- Report: pass rate with confidence intervals, token/cost/latency percentiles, tool-call and approval counts,
  failure taxonomy, and baseline-vs-candidate diff.
- CI mode: a regression gate that fails when a metric crosses a configured threshold.

### Observability (planned week 6)

- Structured logs, OpenTelemetry spans for sessions/tool calls/LLM calls, Prometheus metrics.
- Optional Langfuse export; the platform must remain fully functional without it.

## Core data model (planned; only `projects` exists today)

| Table | Purpose |
|---|---|
| `projects` | Workspace boundary for keys, sessions, policies, datasets **[implemented]** |
| `api_keys` | Hashed credentials with roles and scopes |
| `sessions` | Agent session metadata, status, budget, workspace reference |
| `events` | Normalized, ordered session events for replay and UI |
| `policy_rules` | Versioned declarative rules per project |
| `approvals` | Pending/decided approval requests linked to a tool call |
| `audit_logs` | Append-only record of auth, policy, approval, and admin actions |
| `eval_datasets` / `eval_tasks` | Versioned tasks and scorers |
| `eval_runs` / `eval_results` | Run metadata, per-task results, metrics, comparison reports |

## Approval flow (target)

1. The model emits a tool call; the runtime sends it to the policy engine before execution.
2. Policy returns `deny` (event + audit, error back to the model), `allow` (execute), or
   `require_approval` (create an approval request, pause the session).
3. An approver with the right role decides via API/console. Decisions are idempotent and time out safely.
4. On approval, the runtime executes the exact tool call that was requested once; any changed arguments
   require a new decision. The result is recorded and the session resumes.
5. A session can be stopped or resumed after a gateway restart without duplicating side effects.

## Trust boundaries

- **Client ↔ gateway:** API keys, project scoping, RBAC. The gateway is the only component with database credentials.
- **Gateway ↔ model provider:** prompts and selected context leave the deployment; no secrets or raw audit data.
- **Model ↔ tools:** model output (and tool output) is untrusted input; policy is never derived from model text.
- **Gateway ↔ sandbox:** workspace isolation; the gateway never executes agent-generated code in its own process.

## Key decisions

- [ADR 0002](adr/0002-base-on-openhands-sdk.md): build on the OpenHands Software Agent SDK.
- [ADR 0003](adr/0003-api-stack-and-persistence.md): FastAPI + SQLAlchemy async + PostgreSQL, SQLite for local/test.
- [ADR 0004](adr/0004-governance-outside-the-model.md): enforce governance outside the model.
