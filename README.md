# AgentGov

[![CI](https://github.com/enjoy634/agentgov/actions/workflows/ci.yml/badge.svg)](https://github.com/enjoy634/agentgov/actions/workflows/ci.yml)
[![Release](https://img.shields.io/github/v/release/enjoy634/agentgov?include_prereleases&label=release)](https://github.com/enjoy634/agentgov/releases)
[![License: MIT](https://img.shields.io/badge/License-MIT-blue.svg)](LICENSE)

**Open-source execution governance and evaluation platform for coding agents.**

> AgentGov is an independent project. It is not affiliated with or endorsed by OpenHands, DeepSeek,
> or GitHub; those names are used only to identify the upstream SDK and services.

AgentGov sits on top of the [OpenHands Software Agent SDK](https://github.com/OpenHands/software-agent-sdk)
and adds the layer teams need before letting agents touch real repositories: project isolation,
deterministic policy-based tool control, human approval, quotas, audit logs, and reproducible
evaluation.

> **Status:** Week 8 complete, followed by a post-release hardening patch. AgentGov **v0.1.1
> (pre-release)** is published as a GitHub Release:
> [release page](https://github.com/enjoy634/agentgov/releases/tag/v0.1.1) ·
> [release notes](docs/releases/v0.1.1.md). It fixes concrete redaction and budget-accounting
> defects found in v0.1.0, but it is **not** production-hardened or legally cleared. See the
> [open legal/privacy review checklist](docs/legal-review-checklist.md) and the residual limits in
> the release notes. The platform, evaluation evidence, retrospective, and resume bullets are all
> in this repository.

## Why AgentGov

- Agents run shell commands, edit files, and reach the network. Controls that live only in a prompt
  are suggestions, not guarantees. AgentGov enforces them in the execution path and records what
  happened.
- "It worked in the demo" is not evidence. AgentGov ships an evaluation runner with baseline
  comparison so model, prompt, and policy changes are measured rather than guessed.
- It is built on a permissively licensed (MIT) Python agent runtime instead of a closed harness.

## What works today

- FastAPI service with `/healthz` and `/readyz` (database check).
- `POST /api/v1/projects` and `GET /api/v1/projects` persisted with SQLAlchemy async ORM.
- Alembic migrations for `projects`, `sessions`, `session_events`, `api_keys`, `policy_rules`,
  `approvals`, and `audit_logs`, plus project quota and session usage columns.
- Session API under `/api/v1/projects/{project_id}/sessions`: create/list/get, send message, stop,
  event history (`/events`), and an SSE stream (`/stream`) with `Last-Event-ID` replay.
- Project-scoped API keys with `viewer` / `member` / `owner` roles; keys are hashed at rest and the
  raw value is shown once. An admin key bootstraps projects and project keys.
- Policy rule CRUD (owner-managed, viewer-readable) and a deterministic evaluator returning
  `allow` / `deny` / `require_approval` for tool, shell-command regex, path-prefix, and
  file-operation conditions. Rules are enforced in the runtime before tool execution: denied
  batches are rejected, allowed batches continue automatically, and approval batches pause.
- Batch-level approval flow under `/api/v1/projects/{project_id}/approvals`: list/get/approve/reject.
  Approval requests and decisions are persisted and emitted as session events; a real SDK smoke
  test verified deny handling and an approve → resume → finish round trip. (Approval granularity is
  one pending batch, matching the SDK's confirmation API.)
- Project quotas: owner-configurable `max_sessions`, `max_concurrent_sessions`, `max_tokens`, and
  `max_cost_usd` (`GET`/`PATCH` `/api/v1/projects/{project_id}/quota`). Session creation, message
  start, and approval/rejection admission are serialized by a gateway-process admission lock; a
  session is marked `running` before the lock is released, and approvals re-check quotas.
  Session/project usage adds explicit runtime deltas instead of taking a per-session maximum.
  The runtime receives remaining token/cost headroom: SDK `max_budget_per_run` is set for cost,
  and token budget is checked after each policy cycle. These are guardrails, not a project-wide
  hard financial guarantee under multi-worker or concurrent runs; see
  [v0.1.1 limits](docs/releases/v0.1.1.md).
- Append-only audit log (`audit_logs`): project creation, API-key create/revoke, policy-rule
  create/update/delete, quota updates, and approval decisions are recorded and readable by owners
  via `GET /api/v1/projects/{project_id}/audit-logs`.
- Optional Docker sandbox: with `AGENTGOV_SANDBOX_ENABLED=true`, each session gets an ephemeral
  OpenHands Agent Server container managed through `openhands-workspace` (`DockerWorkspace`).
  Policy and approval decisions stay in the gateway; tool execution happens inside the container.
  A real sandboxed smoke verified deny/approval behavior and container-side output. Sandbox sessions
  are container-local and are not restart-persistent.
- Evaluation harness: versioned JSON datasets, deterministic file/script/command scorers, a
  bounded-concurrency runner, Markdown and JSON reports, and the `agentgov-eval` CLI (`validate` and
  `run`). Reports record the dataset hash, model, git commit/dirty state, pass rate with a Wilson
  95% interval, per-task results, and token/cost totals. The committed 10-task sample smoke run passed
  10/10 in one run at $0.006982 with `deepseek/deepseek-flash`; these are small harness-validation
  tasks, not a benchmark.
- Week 5 benchmark + baseline: `evals/week5_real_tasks.json` contains 20 small Python code tasks
  (visible tests plus hidden pytest checks in `scoring_files`) and 20 seeded code-review tasks.
  Committed real runs with `deepseek/deepseek-flash`: baseline **39/40** at $0.068347 and a stability
  repeat **40/40** at $0.066976 (1 run each; the repeat is not an optimization candidate). The
  single baseline failure was `csv-line-parser` and is classified in the report's failure taxonomy.
- Minimal web console at `/console/`: connect with an admin or project API key, create/select
  sessions, watch the live timeline, approve/reject pending batches, and (for admins) fetch paired
  evaluation reports and compare per-task status changes. A real browser flow was exercised against
  a local gateway with DeepSeek and verified through approval to `finished` plus the eval diff view.
- Observability: Prometheus metrics at `/metrics` (HTTP, session/event counts, tool calls,
  approvals, policy denials, token/cost deltas; unknown HTTP method labels normalize to `OTHER`).
  Set `AGENTGOV_METRICS_TOKEN` to require a bearer token; the endpoint remains open by default for
  local development. Optional OpenTelemetry spans cover session runs, tool calls, approval waits,
  policy denials, and real LLM calls, plus optional JSON logs. Traces default to a local JSONL file
  when enabled, or export via OTLP/HTTP to a configured endpoint (including optional Langfuse OTLP
  ingestion).
- Week 6 measured ablations on the same 40-task set: a fresh baseline, a two-attempt retry run, an
  `max_events=10` compaction run, and an allow-all governance run, with reports and a trace sample.
  The single-run results are noisy and mostly negative: retry recovered no failed task, aggressive
  compaction raised cost and caused two timeouts, and end-to-end governance overhead was below run
  noise. The deterministic policy-engine microbenchmark measured ~8 µs per decision.
- Hardening: on startup, sessions left active by a previous gateway process are reconciled
  fail-closed (marked `error`, pending approvals rejected, SDK state quarantined); only a fresh
  operator turn continues. Pattern/known-value secret redaction covers runtime events, approval
  actions, audit details, and logs; v0.1.1 also closes a JSON exception-traceback bypass and masks
  mapping keys. This is still not DLP. A real uvicorn subprocess kill/restart E2E test recovered
  both injected sessions with fresh turns (2/2); adversarial policy and redaction tests are in the
  suite.
- Runtime adapter over the OpenHands SDK (local worker threads, ordered event/status delivery) plus a
  deterministic fake backend for tests (`AGENTGOV_RUNTIME_BACKEND=fake`).
- Docker Compose (PostgreSQL + API) and GitHub Actions CI.
- `scripts/check_sdk.py` to verify the OpenHands SDK is importable and exposes the tools we build on.

**Release and evidence:** [v0.1.1 release notes](docs/releases/v0.1.1.md) ·
[final evaluation report](reports/final-evaluation.md) ·
[design retrospective](docs/blog/design-evaluation-retrospective.md) ·
[resume bullets](docs/resume-bullets.md) ·
[Week 8 summary](docs/week8-summary.md) ·
[legal/privacy review checklist](docs/legal-review-checklist.md) ·
[third-party inventory](docs/legal-review-inventory.md). The fresh-clone verification on
2026-12-17 was against the v0.1.0 code and ran 80 tests in 97.9 s cumulative (clone 56.6 s; test
phase 18.72 s); v0.1.1 adds 9 regression tests and passes 89 locally. The v0.1.0 release notes are
historical and include an erratum. Post-v0.1.0 follow-ups are tracked in
[docs/roadmap.md](docs/roadmap.md).

## Architecture (target)

```
               Web console (minimal)            REST / SSE clients
                          │                              │
                          └──────────────┬───────────────┘
                                    FastAPI gateway
                     ┌───────────────────┼────────────────────┐
                     │                   │                    │
               Project / session   Policy engine       Evaluation runner
                     │                   │                    │
                     └─────────► OpenHands SDK ◄───────────────┘
                                     │
                       Tools · MCP · Docker workspace
                                     │
        PostgreSQL (metadata, audit, eval results) · OpenTelemetry / Prometheus
```

Trust boundaries and threat assumptions are documented in
[docs/security/threat-model.md](docs/security/threat-model.md).

## Quick start

Requirements: Python 3.12+ (3.13 recommended) and [uv](https://docs.astral.sh/uv/).

```bash
uv sync
uv run alembic upgrade head
uv run uvicorn agentgov.main:app --reload
```

The gateway installs without the agent runtime. Enable the OpenHands SDK extra when you need it:

```bash
uv sync --extra agent
```

Real SDK sessions need that extra plus model credentials in `.env`; a fake backend is available for
UI/API development without a model call:

```bash
uv run --extra agent uvicorn agentgov.main:app --reload
AGENTGOV_RUNTIME_BACKEND=fake uv run uvicorn agentgov.main:app --reload
```

Before starting, set an admin key for project management and project-key bootstrap (generate one
with `python -c "import secrets; print(secrets.token_urlsafe(32))"` and keep it in `.env`):

```bash
export AGENTGOV_ADMIN_API_KEY=...   # never commit this value
```

Then open <http://localhost:8000/docs> or try:

```bash
curl -X POST http://localhost:8000/api/v1/projects \
  -H "Authorization: Bearer $AGENTGOV_ADMIN_API_KEY" \
  -H "Content-Type: application/json" \
  -d '{"name":"Demo","slug":"demo"}'
curl http://localhost:8000/api/v1/projects \
  -H "Authorization: Bearer $AGENTGOV_ADMIN_API_KEY"

# Create a project API key; the raw key is shown once in the response.
curl -X POST http://localhost:8000/api/v1/projects/<PROJECT_ID>/api-keys \
  -H "Authorization: Bearer $AGENTGOV_ADMIN_API_KEY" \
  -H "Content-Type: application/json" \
  -d '{"name":"local-dev","role":"owner"}'
```

Project and session endpoints accept `Authorization: Bearer <project-key>` (or the `X-API-Key`
header). Roles: `viewer` can read, `member` can create sessions and send messages/stop runs, and
`owner` can also manage project keys. The admin key can access every project.

By default the service uses a local SQLite database (`agentgov.db`), which is convenient for
development and tests. Set `AGENTGOV_DATABASE_URL` to a PostgreSQL URL for production, and run
`alembic upgrade head` instead of relying on table auto-creation.

### Docker Compose

```bash
docker compose up --build
```

Compose starts PostgreSQL, waits for it to be healthy, runs migrations, then starts the API on
<http://localhost:8000>. Not verified in the Week 1 environment because Docker was unavailable
there; please report issues.

### Verify the SDK

```bash
uv sync --extra agent
uv run --extra agent python scripts/check_sdk.py
```

To run a tiny real agent, put model credentials in a local `.env` (git-ignored; see
`.env.example`) and load it with uv:

```bash
uv run --env-file .env --extra agent python examples/hello_agent.py
```

`LLM_MODEL`, `LLM_API_KEY`, and optionally `LLM_BASE_URL` are required; for DeepSeek use
`LLM_MODEL=deepseek/deepseek-flash`, `LLM_BASE_URL=https://api.deepseek.com`. The example writes
`FACTS.txt` and an event trace (`trace.jsonl`) to `.hello-work/`, which is git-ignored.

### Docker sandbox (optional)

Install the agent extra (it includes `openhands-workspace` and `openhands-agent-server`, pinned to
the same 1.69.x line as the SDK), start Docker Desktop/Engine so `docker` is on `PATH`, then set:

```bash
AGENTGOV_SANDBOX_ENABLED=true
AGENTGOV_SANDBOX_IMAGE=ghcr.io/openhands/agent-server:1.69.0-python
```

Each sandboxed session starts a container running the Agent Server and keeps it for the session;
containers are cleaned up when the gateway shuts down. The image tag must match the installed SDK
minor version. If GHCR is slow or blocked from your network, pull the same tag from a trusted
registry mirror, `docker tag` it to the `ghcr.io/openhands/agent-server:1.69.0-python` reference,
and start the gateway. Sandbox state is container-local: do not expect restart persistence or host
workspace files in sandbox mode.

### Evaluation

The dataset format and scorer/report contract are documented in [evals/README.md](evals/README.md).
`evals/sample_tasks.json` contains ten small harness-validation tasks with deterministic scorers.

```bash
uv run agentgov-eval validate evals/sample_tasks.json
uv run --extra agent agentgov-eval run evals/sample_tasks.json \
  --output reports/sample-eval.md \
  --run-dir .eval-runs/sample \
  --max-concurrency 2
```

The JSON report path defaults to the Markdown path with a `.json` suffix. The real 10-task run is
committed at [reports/week4-sample-eval.md](reports/week4-sample-eval.md) with its JSON sibling;
run workspaces/SDK state live under `.eval-runs/` and are git-ignored. Evaluation in this skeleton
uses the local SDK runtime, not the Docker sandbox, so file scorers inspect the host workspace;
dataset and scorer files are trusted code. See [docs/week4-summary.md](docs/week4-summary.md) for
evidence and limits.

The Week 5 task set is `evals/week5_real_tasks.json` (20 code tasks + 20 review tasks; details in
[evals/README.md](evals/README.md)). Its committed baseline and stability repeat are
[reports/week5-baseline.md](reports/week5-baseline.md) and
[reports/week5-baseline-repeat.md](reports/week5-baseline-repeat.md); the former records 39/40
with one `task_failed` in the failure taxonomy, while the repeat records 40/40. These results are
for synthetic mini-tasks, not an external benchmark. See [docs/week5-summary.md](docs/week5-summary.md).

Evaluation ablations are flags on the same runner: `--max-attempts N` retries non-passing tasks and
accumulates attempts/tokens/cost, `--compaction-max-events N` enables the SDK LLM-summarizing
condenser, and `--policy-file PATH` applies allow/deny governance rules (`require_approval` is not
supported in a non-interactive eval). Each run records those options in its metadata and JSON
report. `evals/policies/allow_all.json` is the minimal allow-all policy used for overhead runs.

Week 6 measured the same 40-task set under these options; see
[docs/week6-summary.md](docs/week6-summary.md), the [fresh baseline](reports/week6-baseline.md),
[retry](reports/week6-retry.md), [compaction](reports/week6-compaction.md), and
[governance](reports/week6-governance.md) reports. The [policy microbenchmark](reports/week6-policy-benchmark.json)
and [sample trace](reports/week6-trace-example.jsonl) are also committed. Results are one run per
configuration; differences between control runs show large run-to-run variance, so do not read
single-run deltas as causal gains.

Dataset SHA-256 is computed after stripping a UTF-8 BOM and normalizing CRLF/CR to LF, so checkout
line-ending settings do not change dataset identity. The Week 5 reports' SHA fields were rehashed
under this rule with no metric changes; see the errata in [docs/week5-summary.md](docs/week5-summary.md).

### Web console (minimal)

Start the gateway with the agent extra (for real sessions) and open <http://localhost:8000/console/>:

```bash
uv run --extra agent uvicorn agentgov.main:app --reload
```

Connect with the admin key (needed to list projects and use the eval diff tab) or a project API
key. The console polls session events every 2.5 seconds, shows pending approvals with approve/reject
buttons, and displays eval diffs between JSON reports in `reports/`. It is a minimal operator UI:
it does not create projects or keys, edit policy rules, stream SSE, or persist eval runs in the
database. Admin-only eval diff reads files from `AGENTGOV_REPORTS_ROOT` (default `./reports`).

### Observability

Enable tracing and scrape Prometheus metrics from the same gateway:

```bash
export AGENTGOV_TRACING_ENABLED=true
uv run --extra agent uvicorn agentgov.main:app
curl http://localhost:8000/metrics
```

With no OTLP endpoint configured, spans are appended as JSONL to `AGENTGOV_TRACE_FILE` (default
`./data/traces.jsonl`). Set `OTEL_EXPORTER_OTLP_TRACES_ENDPOINT` or
`OTEL_EXPORTER_OTLP_ENDPOINT` to export to any OTLP/HTTP collector. Optional Langfuse export uses
`LANGFUSE_HOST`, `LANGFUSE_PUBLIC_KEY`, and `LANGFUSE_SECRET_KEY`; it targets Langfuse's
`/api/public/otel/v1/traces` endpoint with Basic auth. Langfuse is optional and the platform works
without it; the Langfuse configuration path was tested at the config level, not against a live
Langfuse project. Set `AGENTGOV_LOG_FORMAT=json` for structured logs. Span labels do not include
prompts or secrets; see [docs/architecture.md](docs/architecture.md) for limits.
A real approval-gated trace sample is committed as
[reports/week6-trace-example.jsonl](reports/week6-trace-example.jsonl).

## Development

```bash
uv run ruff check .
uv run ruff format --check .
uv run mypy src
uv run pytest
uv run pre-commit install
```

`make check` runs lint, type check, and tests together.

## Repository layout

```
src/agentgov/        FastAPI app, settings, ORM models, API routes
src/agentgov/evaluation/  Eval datasets, scorers, runner, reports, CLI
web/                 Minimal browser console (HTML/CSS/JS)
migrations/          Alembic migration environment and revisions
tests/               Unit, integration, and subprocess E2E tests against isolated SQLite storage
scripts/             SDK verification spike, tracked-file secret scanner
evals/               Sample datasets and dataset-format documentation
reports/             Committed evaluation reports
docs/                Architecture, roadmap, ADRs, threat model
```

## Security, privacy, and compliance

- Never commit credentials. `.env` is git-ignored, and pre-commit/CI run
  `scripts/check_secrets.py` to block common token patterns and tracked secret files.
- **Restart and redaction:** sessions left active by a killed gateway are reconciled fail-closed on
  startup (error, stale approvals rejected, SDK state quarantined) rather than replayed. Runtime
  events, approval action snapshots, audit details, and logs pass through pattern and known-secret
  redaction; JSON exceptions no longer bypass it and mapping keys are masked. This is not DLP:
  workspace files, session titles, and obfuscated/encoded secrets may still contain sensitive
  data. See [docs/week7-summary.md](docs/week7-summary.md), the
  [threat model](docs/security/threat-model.md), and the [v0.1.1 notes](docs/releases/v0.1.1.md).
- **Quotas are guardrails, not a provider hard limit.** The admission lock is process-local; each
  concurrent run can receive remaining headroom; token budgets are checked at policy-cycle
  boundaries; and a timed-out Python worker may outlive the timeout. Set provider-side spending
  limits as the final backstop and do not treat reported cost of a timed-out run as complete.
- **Metrics exposure:** `/metrics` contains operational metadata (not prompts or API keys). Use
  `AGENTGOV_METRICS_TOKEN` and network restrictions when it should not be publicly readable.
- Running an agent sends prompts and workspace context to the configured model provider. Traces
  (`.hello-work/trace.jsonl`) and the local database may contain code and model output; treat them
  as sensitive and keep them git-ignored.
- **Sandbox status:** by default sessions and the hello-agent demo run tools on the host. Set
  `AGENTGOV_SANDBOX_ENABLED=true` to run each session's agent server in a Docker container; see the
  sandbox section above. Sandbox mode is container-ephemeral, does not mount the host workspace by
  default, and has no per-container CPU/memory limits or network allowlist yet. It is containment,
  not a hardened security boundary.
- See [docs/compliance.md](docs/compliance.md) for data flows, license obligations, and
  provider terms. This documentation is not legal advice.

## Privacy and security notes for users

- **Keep keys out of the repository.** Put model credentials only in a local `.env` (git-ignored)
  or the OS credential store, restrict file permissions, and never paste keys into prompts, issues,
  or commits. If a key was ever exposed, revoke and rotate it at the provider immediately.
- **Run only trusted tasks unless you have reviewed the sandbox configuration.** The default local
  runtime executes tools with your OS-user privileges and can read local files and environment
  variables, including `.env`. Docker sandbox mode reduces host exposure but has not been hardened
  or independently audited; do not use production credentials, customer data, or untrusted
  repositories yet.
- **Treat traces and databases as sensitive.** `.hello-work/trace.jsonl` and local databases may
  contain code, file paths, prompts, and model output. They are git-ignored; review before sharing
  and delete them when no longer needed.
- **Know where data goes.** Prompts, workspace context, and tool observations are sent to the model
  provider you configure (for example DeepSeek). Check that provider's privacy and retention policy
  before sending code or personal data. AgentGov itself has no telemetry.
- **Protect your public identity.** Prefer a pseudonymous GitHub account, commit with the GitHub
  noreply email, and enable "Keep my email addresses private" plus "Block command line pushes that
  expose my email". Never commit personal documents, private datasets, or secrets to a public repo.
- **Evaluate responsibly.** Use public, properly licensed, or synthetic tasks; record dataset
  provenance and licenses; do not include customer or personal data in public benchmarks.
- **Report vulnerabilities privately.** Follow [SECURITY.md](SECURITY.md) instead of opening a
  public issue for a security problem.

## Documentation

- [Architecture](docs/architecture.md)
- [Roadmap](docs/roadmap.md)
- [Week 1 SDK notes](docs/notes-week1-sdk.md)
- [Week 2 summary](docs/week2-summary.md)
- [Week 8 summary](docs/week8-summary.md)
- [Release notes v0.1.0](docs/releases/v0.1.0.md)
- [Release notes v0.1.1 (security and budget hardening)](docs/releases/v0.1.1.md)
- [Final evaluation report](reports/final-evaluation.md)
- [Design and evaluation retrospective](docs/blog/design-evaluation-retrospective.md)
- [Resume bullets](docs/resume-bullets.md)
- [Legal, licensing, and privacy review checklist (open items)](docs/legal-review-checklist.md)
- [Third-party runtime inventory (metadata-based manual-review aid)](docs/legal-review-inventory.md)
- [Threat model](docs/security/threat-model.md)
- [Compliance, privacy and data handling](docs/compliance.md)
- Architecture decisions: [0001](docs/adr/0001-record-architecture-decisions.md),
  [0002](docs/adr/0002-base-on-openhands-sdk.md),
  [0003](docs/adr/0003-api-stack-and-persistence.md),
  [0004](docs/adr/0004-governance-outside-the-model.md)

## License

[MIT](LICENSE) · [Third-party notices](THIRD_PARTY_NOTICES.md)
