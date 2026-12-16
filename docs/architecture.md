# Architecture

Status: living design document. Implemented pieces are marked **[implemented]**; everything else is
the plan for the remaining weeks and must not be described as finished.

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

### Gateway (FastAPI) — [implemented]

- REST resources under `/api/v1`; SSE for session events with replay.
- Owns authentication (project API keys hashed at rest), RBAC, quotas, policy rules, approvals, and
  the audit log.
- Serves the minimal browser console at `/console/`, `/api/v1/auth/me` identity, and admin-only
  read APIs for evaluation reports in `reports/`.
- Stores metadata and derived events; host workspace files live outside the gateway database, and
  sandbox mode keeps the session workspace inside its container.
- Settings come from `AGENTGOV_*` environment variables (`agentgov/config.py`).

### Runtime adapter — [implemented]

- Wraps the OpenHands SDK (`Agent`, `Conversation`, tools, workspaces), with a worker-thread event
  pump and lazy SDK imports.
- One session maps to one `Conversation` plus a workspace and a budget.
- Emits normalized events (message, tool call, tool result, approval request, error) to the event
  store and SSE subscribers.
- Isolates the rest of the code from SDK API changes; pin the SDK version in `pyproject.toml`/`uv.lock`.
- Local conversations use SDK persistence and can survive a gateway restart; optional
  `DockerWorkspace` sessions run the Agent Server in a per-session container through
  `RemoteConversation`.

### Policy engine and approval gateway — [implemented week 3, with limits]

- Rules are evaluated **before** a tool executes, in the gateway, using structured tool-call data —
  never by trusting the model to follow a prompt.
- Implemented rule inputs: tool name, shell-command regex, path prefix, and file operation.
  Network-host conditions and per-project default-deny policies are not implemented yet.
- Outcomes: `allow`, `require_approval`, `deny`. Precedence is priority, exact tool over `*`, more
  conditions, stricter effect, then rule id; no match falls back to allow.
- Pending tool batches pause through the SDK confirmation path. `deny` rejects the batch;
  `require_approval` creates a batch-level approval request; decisions are atomic and decided
  requests return 409.
- Policy denials and approval requests/decisions are session events. The durable audit log covers
  project/key/policy/quota/approval actions; it does not yet log every event or auth failure.
- Not yet implemented: per-action approvals and re-evaluating policy when an already-approved
  batch resumes.

### Workspace and sandbox — [Docker path implemented week 3, with limits]

- Default local mode executes tools on the host in the session workspace.
- Optional sandbox mode uses `DockerWorkspace` from `openhands-workspace`: one ephemeral Agent
  Server container per session, with the tool user `openhands` (uid 10001) and no host workspace
  mount by default. Policy and approval decisions remain in the gateway.
- Sandbox state is container-local and not restart-persistent; containers are cleaned up on graceful
  gateway shutdown.
- Not yet implemented: per-container CPU/memory/time limits, network deny-by-default or per-project
  allowlists, and secret injection/isolation beyond the SDK agent configuration.

### Evaluation runner — [dataset/scorers/runner/report/CLI implemented weeks 4–5, with limits]

- Implemented: versioned JSON datasets, unique IDs, setup files, relative-path validation, and
  deterministic scorers for file existence/content/JSON/regex, Python script output, command exit
  codes, and final-message content.
- Implemented: hidden `scoring_files` written after the agent finishes, canonical visible-test
  restoration, failure categories/taxonomy, and a 40-task Week 5 set (20 code tasks with pytest
  checks and 20 seeded review tasks) with committed baseline/repeat reports.
- Implemented: local-SDK task executor, fresh per-task workspaces, bounded concurrency, agent
  timeout/error classification, usage capture, Markdown + JSON reports (dataset hash, model, git
  commit/dirty state, Wilson 95% CI, per-task durations/tokens/cost), and the `agentgov-eval` CLI.
- Planned: retries/repeated-run variance, repository-scale tasks, rubric-based LLM judge with human
  spot checks, DB persistence of eval runs, CI regression gates, and evaluation in the Docker
  sandbox. Evaluation currently runs the agent on the host.

### Web console — [minimal implementation week 5]

- Static HTML/CSS/JS at `/console/`: connect with an admin or project API key, select a project and
  session, view the event timeline (2.5s polling), send/stop messages, approve or reject pending
  batches, and open an admin-only Eval diff tab.
- Eval diff lists JSON reports from `reports/` through `/api/v1/eval-reports` and compares
  per-task status changes between two selected reports; it warns when dataset hashes differ.
- Not implemented: SSE timeline, project/key/policy management, eval-run database persistence,
  rich filtering/pagination, or automated browser tests. The console was exercised in a real
  browser flow against the local gateway.

### Observability (planned week 6)

- Structured logs, OpenTelemetry spans for sessions/tool calls/LLM calls, Prometheus metrics.
- Optional Langfuse export; the platform must remain fully functional without it.

## Core data model (Week 5 state)

| Table | Purpose |
|---|---|
| `projects` | Workspace boundary for keys, sessions, policies, approvals, quotas **[implemented]** |
| `api_keys` | Hashed credentials with roles **[implemented]** |
| `sessions` | Session status, workspace reference, token/cost counters **[implemented]** |
| `session_events` | Ordered normalized events for replay and UI **[implemented]** |
| `policy_rules` | Declarative per-project rules **[implemented]** |
| `approvals` | Pending/decided batch approval requests **[implemented]** |
| `audit_logs` | Append-only record of key/policy/quota/approval/admin actions **[implemented]** |
| Evaluation reports | Markdown + JSON files in `reports/`, served read-only to admin (no DB tables yet) |
| `eval_datasets` / `eval_tasks` | Versioned tasks and scorers — planned |
| `eval_runs` / `eval_results` | Run metadata, per-task results, metrics, comparison reports — planned |

## Approval flow (current behavior)

1. The model emits a tool batch; with policy enforcement enabled the runtime pauses via the SDK
   confirmation path and evaluates the pending actions in the gateway.
2. `deny` rejects the batch and sends the rejection back to the agent; `allow` implicitly confirms;
   `require_approval` creates a batch-level approval request and leaves the session waiting.
3. A `member` or `owner` approves or rejects through the API. The approval decision is atomic, and a
   second decision returns 409.
4. On approval the pending batch is executed; on rejection the SDK records the rejection and the
   agent resumes. Approvals bind to the batch, not to an individual action.
5. Local sessions use SDK persistence and can continue after a gateway restart; sandbox sessions
   are container-local and cannot be resumed after a gateway restart.

## Trust boundaries

- **Client ↔ gateway:** API keys, project scoping, RBAC. The gateway is the only component with database credentials.
- **Gateway ↔ model provider:** prompts and selected context leave the deployment; no secrets or raw audit data.
- **Model ↔ tools:** model output (and tool output) is untrusted input; policy is never derived from model text.
- **Gateway ↔ sandbox:** optional Docker sandbox isolates tool execution in an Agent Server
  container; the gateway never executes agent-generated code in its own process. The sandbox relies
  on Docker Desktop/WSL2 and is not yet a hardened boundary.

## Key decisions

- [ADR 0002](adr/0002-base-on-openhands-sdk.md): build on the OpenHands Software Agent SDK.
- [ADR 0003](adr/0003-api-stack-and-persistence.md): FastAPI + SQLAlchemy async + PostgreSQL, SQLite for local/test.
- [ADR 0004](adr/0004-governance-outside-the-model.md): enforce governance outside the model.
